# FastAPI сервис для получения рекомендаций.

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import joblib
import pandas as pd
from sqlalchemy import create_engine
from pathlib import Path

app = FastAPI(
    title="RecSys Movie API",
    description="API для получения рекомендаций фильмов на основе SVD",
    version="1.0.0"
)

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}
db_url = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
engine = create_engine(db_url)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "svd_model.pkl"

print(f"Ищем модель по пути: {MODEL_PATH}")
try:
    model = joblib.load(MODEL_PATH)
    print("модель успешно загружена")
except FileNotFoundError:
    print(" ОШИБКА: Файл модели не найден!")
    print(f"Убедись, что файл лежит здесь: {MODEL_PATH}")
    print("Если нет, запусти: python src/models/train_svd.py")
    model = None


class RecommendationRequest(BaseModel):
    user_id: int
    top_k: int = 10 

class MovieRecommendation(BaseModel):
    item_id: int
    title: str
    predicted_rating: float

class RecommendationResponse(BaseModel):
    user_id: int
    recommendations: list[MovieRecommendation]

# эндпоинты 

@app.get("/")
def read_root():
    """проверка, что сервер работает."""
    return {"status": "ok", "message": "RecSys API is running!"}

@app.post("/recommend", response_model=RecommendationResponse)
def get_recommendations(request: RecommendationRequest):
    if model is None:
        raise HTTPException(status_code=500, detail="Модель не загружена")

    user_check = pd.read_sql(f"SELECT 1 FROM users WHERE user_id = {request.user_id}", engine)
    if user_check.empty:
        raise HTTPException(status_code=404, detail=f"Пользователь {request.user_id} не найден в базе")
    
    all_items = pd.read_sql("SELECT item_id, title FROM items", engine)
    
    predictions = []
    for _, row in all_items.iterrows():
        pred = model.predict(uid=request.user_id, iid=row['item_id'])
        predictions.append({
            "item_id": row['item_id'],
            "title": row['title'],
            "predicted_rating": pred.est
        })
        
    pred_df = pd.DataFrame(predictions)
    top_movies = pred_df.sort_values(by="predicted_rating", ascending=False).head(request.top_k)
    
    recommendations = [
        MovieRecommendation(
            item_id=row["item_id"],
            title=row["title"],
            predicted_rating=round(float(row["predicted_rating"]), 2)
        )
        for _, row in top_movies.iterrows()
    ]
    
    return RecommendationResponse(
        user_id=request.user_id,
        recommendations=recommendations
    )