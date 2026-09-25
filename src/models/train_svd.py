# Скрипт для обучения и сохранения модели SVD.

import os
import pandas as pd
import joblib
from sqlalchemy import create_engine
from surprise import Dataset, Reader, SVD

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}

os.makedirs("models", exist_ok=True)

def train_and_save():
    print("подключаемся к базе данных..")
    db_url = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
    engine = create_engine(db_url)
    
    query = "SELECT user_id, item_id, rating FROM interactions"
    df = pd.read_sql(query, engine)
    
    print(f"загружено {len(df)} взаимодействий. готовим данные для Surprise...")
    reader = Reader(rating_scale=(0.5, 5.0))
    data = Dataset.load_from_df(df[['user_id', 'item_id', 'rating']], reader)
    trainset = data.build_full_trainset()
    
    print("Обучаем модель SVD (это может занять пару секунд)...")
    model = SVD(n_factors=50, n_epochs=20, lr_all=0.005, reg_all=0.02, random_state=42)
    model.fit(trainset)
    
    model_path = "models/svd_movielens_model.pkl"
    print(f"сохраняем модель в {model_path}..")
    joblib.dump(model, model_path)
    
    print("модель обучена и сохранена.")

if __name__ == "__main__":
    train_and_save()