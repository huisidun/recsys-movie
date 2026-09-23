# FastAPI сервис для получения рекомендаций

from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import joblib
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from pathlib import Path
from rapidfuzz import process, fuzz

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
MODEL_PATH = BASE_DIR / "models" / "svd_movielens_model.pkl"

print(f"Ищем модель по пути: {MODEL_PATH}")
try:
    model = joblib.load(MODEL_PATH)
    print("модель успешно загружена")
except FileNotFoundError:
    print("ОШИБКА: Файл модели не найден")
    print(f"убедись, что файл лежит здесь: {MODEL_PATH}")
    print("если нет, запусти: python src/models/train_svd.py")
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
    recommendations: List[MovieRecommendation]

class RatingItem(BaseModel):
    item_id: int
    rating: float

class NewUserRequest(BaseModel):
    age: int
    country: str
    name: Optional[str] = None  
    ratings: List[RatingItem]

class NewUserResponse(BaseModel):
    user_id: int
    message: str


@app.get("/check_username")
def check_username(username: str):
    """Проверяет, занято ли имя пользователя без создания профиля."""
    normalized_username = username.strip()
    if not normalized_username:
        return {"available": True}

    query = text("""
        SELECT 1 FROM users
        WHERE LOWER(TRIM(username)) = LOWER(TRIM(:username))
        LIMIT 1
    """)
    username_exists = not pd.read_sql(
        query,
        engine,
        params={"username": normalized_username},
    ).empty
    return {"available": not username_exists}


class SearchResponse(BaseModel):
    query: str
    results: List[dict]

class RateMovieRequest(BaseModel):
    user_id: int
    item_id: int
    rating: float

class WatchlistRequest(BaseModel):
    user_id: int
    item_id: int
    action: str  

class UserProfileResponse(BaseModel):
    user_id: int
    rated_movies: List[dict]
    watchlist: List[dict]


class UserStatsResponse(BaseModel):
    user_id: int
    rated_count: int
    watchlist_count: int
    average_rating: float
    favorite_genre: Optional[str] = None


@app.get("/")
def read_root():
    """проверка, что сервер работает"""
    return {"status": "ok", "message": "RecSys API is running!"}


class RecommendationRequest(BaseModel):
    user_id: int
    top_k: int = 10
    genre: Optional[str] = None  

@app.post("/recommend", response_model=RecommendationResponse)
def get_recommendations(request: RecommendationRequest):
    """Принимает user_id и возвращает топ-K фильмов, опционально фильтрует по жанру."""
    if model is None:
        raise HTTPException(status_code=500, detail="Модель не загружена")

    user_check = pd.read_sql(f"SELECT 1 FROM users WHERE user_id = {request.user_id}", engine)
    if user_check.empty:
        raise HTTPException(status_code=404, detail=f"Пользователь {request.user_id} не найден в базе")
    
    genre_mapping = {
        "Драма": "Drama",
        "Комедия": "Comedy",
        "Боевик": "Action",
        "Фантастика": "Sci-Fi",
        "Ужасы": "Horror",
        "Триллер": "Thriller",
        "Романтика": "Romance"
    }
    
    if request.genre:
        english_genre = genre_mapping.get(request.genre, request.genre)
        query = text("SELECT item_id, title FROM items WHERE genres LIKE :genre_pattern")
        all_items = pd.read_sql(query, engine, params={"genre_pattern": f"%{english_genre}%"})
    else:
        all_items = pd.read_sql("SELECT item_id, title FROM items", engine)
    
    if all_items.empty:
        raise HTTPException(status_code=404, detail=f"Фильмы с жанром '{request.genre}' не найдены")
    
    predictions = []
    for _, row in all_items.iterrows():
        try:
            pred = model.predict(uid=request.user_id, iid=row['item_id'])
            predictions.append({
                "item_id": row['item_id'],
                "title": row['title'],
                "predicted_rating": pred.est
            })
        except Exception as e:
            continue
        
    if not predictions:
        raise HTTPException(status_code=500, detail="Не удалось получить предсказания для фильмов")
        
    pred_df = pd.DataFrame(predictions)
    top_movies = pred_df.sort_values(by="predicted_rating", ascending=False).head(request.top_k)
    
    recommendations = [
        MovieRecommendation(
            item_id=int(row["item_id"]),
            title=str(row["title"]),
            predicted_rating=round(float(row["predicted_rating"]), 2)
        )
        for _, row in top_movies.iterrows()
    ]
    
    return RecommendationResponse(
        user_id=request.user_id,
        recommendations=recommendations
    )
    
    
@app.post("/create_user", response_model=NewUserResponse)
def create_new_user(request: NewUserRequest):
    """
    создаёт нового пользователя в БД на основе анкеты и оценок
    возвращает user_id для получения рекомендаций
    """
    if model is None:
        raise HTTPException(status_code=500, detail="модель не загружена")
    
    try:
        max_id_query = "SELECT COALESCE(MAX(user_id), 0) as max_id FROM users"
        max_id_result = pd.read_sql(max_id_query, engine)
        new_user_id = int(max_id_result.iloc[0]['max_id']) + 1
        
        username = request.name.strip() if request.name else f"user_{new_user_id}"
        if request.name and not username:
            raise HTTPException(status_code=400, detail="Имя не может быть пустым")

        duplicate_query = text("""
            SELECT 1 FROM users
            WHERE LOWER(TRIM(username)) = LOWER(TRIM(:username))
            LIMIT 1
        """)
        if not pd.read_sql(duplicate_query, engine, params={"username": username}).empty:
            raise HTTPException(
                status_code=409,
                detail="Пользователь с таким именем уже существует",
            )

        insert_user_query = text("""
            INSERT INTO users (user_id, username, age, gender, country)
            VALUES (:user_id, :username, :age, 'M', :country)
        """)
        with engine.connect() as conn:
            conn.execute(insert_user_query, {
                "user_id": new_user_id,
                "username": username,
                "age": request.age,
                "country": request.country,
            })
            conn.commit()
        
        for rating_data in request.ratings:
            insert_rating_query = f"""
                INSERT INTO interactions (user_id, item_id, rating)
                VALUES ({new_user_id}, {rating_data.item_id}, {rating_data.rating})
                ON CONFLICT (user_id, item_id) DO UPDATE SET rating = {rating_data.rating}
            """
            with engine.connect() as conn:
                conn.execute(text(insert_rating_query))
                conn.commit()
        
        return NewUserResponse(
            user_id=new_user_id,
            message=f"пользователь {new_user_id} успешно создан!"
        )
        
    except HTTPException:
        raise
    except IntegrityError as e:
        sqlstate = getattr(e.orig, "pgcode", None) or getattr(e.orig, "sqlstate", None)
        constraint_name = getattr(getattr(e.orig, "diag", None), "constraint_name", None)
        if sqlstate == "23505" and constraint_name == "uq_users_username_ci":
            raise HTTPException(
                status_code=409,
                detail="Пользователь с таким именем уже существует",
            ) from e
        raise HTTPException(status_code=500, detail=f"ошибка создания пользователя: {str(e)}") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ошибка создания пользователя: {str(e)}")


@app.get("/random_movies")
def get_random_movies(count: int = 50):  
    """
    возвращает случайные популярные фильмы для быстрой оценки новым пользователем
    """
    try:
        query = f"""
            SELECT item_id, title, poster_url 
            FROM items 
            WHERE item_id IN (
                SELECT item_id FROM interactions 
                GROUP BY item_id 
                ORDER BY COUNT(*) DESC 
                LIMIT 500
            )
            ORDER BY RANDOM()
            LIMIT {count}
        """
        movies_df = pd.read_sql(query, engine)
        
        movies = []
        for _, row in movies_df.iterrows():
            movies.append({
                "item_id": int(row['item_id']),
                "title": str(row['title']),
                "poster_url": str(row['poster_url']) if pd.notna(row['poster_url']) else None
            })
        
        return {"movies": movies}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ошибка получения фильмов: {str(e)}")
    

@app.get("/search_movies", response_model=SearchResponse)
def search_movies(query: str):
    """
    нечёткий поиск фильмов. находит фильмы, даже если есть опечатки
    """
    all_movies = pd.read_sql("SELECT item_id, title, poster_url FROM items", engine)
    
    movie_titles = {row['title']: row for _, row in all_movies.iterrows()}
    titles_list = list(movie_titles.keys())
    
    matches = process.extract(query, titles_list, scorer=fuzz.WRatio, limit=5)
    
    results = []
    for title, score, _ in matches:
        if score > 50: 
            movie = movie_titles[title]
            results.append({
                "item_id": int(movie['item_id']),
                "title": movie['title'],
                "poster_url": movie['poster_url'],
                "match_score": round(score, 2)
            })
            
    return {"query": query, "results": results}

@app.post("/rate_movie")
def rate_movie(request: RateMovieRequest):
    """сохраняет или обновляет оценку пользователя"""
    try:
        query = """
            INSERT INTO interactions (user_id, item_id, rating)
            VALUES (:user_id, :item_id, :rating)
            ON CONFLICT (user_id, item_id) DO UPDATE SET rating = :rating
        """
        with engine.connect() as conn:
            conn.execute(text(query), {
                "user_id": request.user_id, 
                "item_id": request.item_id, 
                "rating": request.rating
            })
            conn.commit()
        return {"status": "success", "message": "Оценка сохранена"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/watchlist")
def update_watchlist(request: WatchlistRequest):
    """добавляет или удаляет фильм из списка 'Хочу посмотреть'"""
    try:
        if request.action == "add":
            query = """
                INSERT INTO watchlist (user_id, item_id)
                VALUES (:user_id, :item_id)
                ON CONFLICT (user_id, item_id) DO NOTHING
            """
        elif request.action == "remove":
            query = "DELETE FROM watchlist WHERE user_id = :user_id AND item_id = :item_id"
        else:
            raise HTTPException(status_code=400, detail="Неверное действие. Используй 'add' или 'remove'")
            
        with engine.connect() as conn:
            conn.execute(text(query), {"user_id": request.user_id, "item_id": request.item_id})
            conn.commit()
        return {"status": "success", "action": request.action}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/user_profile", response_model=UserProfileResponse)
def get_user_profile(user_id: int):
    """Возвращает историю оценок и список 'Хочу посмотреть' для пользователя."""
    try:
        rated_query = """
            SELECT i.item_id, i.title, i.poster_url, i.genres, r.rating
            FROM interactions r
            JOIN items i ON r.item_id = i.item_id
            WHERE r.user_id = :user_id
            ORDER BY r.watched_at DESC
        """
        rated_df = pd.read_sql(text(rated_query), engine, params={"user_id": user_id})
        rated_movies = rated_df.to_dict(orient='records')
        for m in rated_movies:
            m['item_id'] = int(m['item_id'])

        watchlist_query = """
            SELECT i.item_id, i.title, i.poster_url 
            FROM watchlist w
            JOIN items i ON w.item_id = i.item_id
            WHERE w.user_id = :user_id
            ORDER BY w.added_at DESC
        """
        watchlist_df = pd.read_sql(text(watchlist_query), engine, params={"user_id": user_id})
        watchlist = watchlist_df.to_dict(orient='records')
        for m in watchlist:
            m['item_id'] = int(m['item_id'])

        return {
            "user_id": user_id,
            "rated_movies": rated_movies,
            "watchlist": watchlist
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/user_stats", response_model=UserStatsResponse)
def get_user_stats(user_id: int):
    """Возвращает компактную статистику пользователя для кабинета."""
    try:
        rated_query = text("""
            SELECT COUNT(*) AS rated_count,
                   COALESCE(AVG(rating), 0) AS average_rating
            FROM interactions
            WHERE user_id = :user_id
        """)
        rated_row = pd.read_sql(rated_query, engine, params={"user_id": user_id}).iloc[0]

        watchlist_query = text("""
            SELECT COUNT(*) AS watchlist_count
            FROM watchlist
            WHERE user_id = :user_id
        """)
        watchlist_count = int(
            pd.read_sql(watchlist_query, engine, params={"user_id": user_id})
            .iloc[0]["watchlist_count"]
        )

        genre_query = text("""
            SELECT unnest(string_to_array(REPLACE(i.genres, '|', ','), ',')) AS genre,
                   COUNT(*) AS genre_count
            FROM interactions r
            JOIN items i ON i.item_id = r.item_id
            WHERE r.user_id = :user_id
            GROUP BY genre
            ORDER BY genre_count DESC
            LIMIT 1
        """)
        genre_df = pd.read_sql(genre_query, engine, params={"user_id": user_id})

        return UserStatsResponse(
            user_id=user_id,
            rated_count=int(rated_row["rated_count"]),
            watchlist_count=watchlist_count,
            average_rating=round(float(rated_row["average_rating"]), 2),
            favorite_genre=(
                str(genre_df.iloc[0]["genre"]).strip()
                if not genre_df.empty
                else None
            ),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))