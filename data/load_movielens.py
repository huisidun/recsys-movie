# загрузка датасета MovieLens 100K в PostgreSQL

import os
import urllib.request
import zipfile
import pandas as pd
from sqlalchemy import create_engine

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}

DATASET_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
ZIP_PATH = "ml-latest-small.zip"
DATA_DIR = "ml-latest-small"

def download_and_extract():
    if not os.path.exists(DATA_DIR):
        print("скачиваю MovieLens 100K...")
        urllib.request.urlretrieve(DATASET_URL, ZIP_PATH)
        with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
            zip_ref.extractall(".")
        print("распаковка завершена.")
    else:
        print("датасет уже скачан.")

def load_data():
    print("чтение CSV файлов...")
    movies_df = pd.read_csv(os.path.join(DATA_DIR, "movies.csv"))
    ratings_df = pd.read_csv(os.path.join(DATA_DIR, "ratings.csv"))
    
    ratings_df = ratings_df[ratings_df['rating'].between(0.5, 5.0)]
    
    print(f"загружено фильмов: {len(movies_df)}, оценок: {len(ratings_df)}")

    db_url = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
    engine = create_engine(db_url)
    
    print("загрузка фильмов...")
    movies_df = movies_df.rename(columns={'movieId': 'item_id', 'title': 'title', 'genres': 'genres'})
    movies_df[['item_id', 'title', 'genres']].to_sql('items', engine, if_exists='append', index=False, method='multi')
    print(f"загружено {len(movies_df)} фильмов")

    print("загрузка пользователей...")
    import random
    user_ids = ratings_df['userId'].unique()
    countries = ["RU", "US", "DE", "FR", "UK", "JP", "CA", "AU"]
    genders = ["M", "F"]
    
    users_data = []
    for uid in user_ids:
        age = random.randint(18, 65)
        gender = random.choice(genders)
        country = random.choice(countries)
        users_data.append({
            'user_id': int(uid),
            'username': f"user_{int(uid)}",
            'age': age,
            'gender': gender,
            'country': country
        })
    
    users_df = pd.DataFrame(users_data)
    users_df.to_sql('users', engine, if_exists='append', index=False, method='multi')
    print(f"загружено {len(users_df)} пользователей")

    print("загрузка оценок...")
    ratings_df = ratings_df.rename(columns={'userId': 'user_id', 'movieId': 'item_id', 'rating': 'rating'})
    ratings_df[['user_id', 'item_id', 'rating']].to_sql('interactions', engine, if_exists='append', index=False, method='multi')
    print(f"загружено {len(ratings_df)} оценок")

    print("\nреди, реальные данные успешно загружены в БД")

if __name__ == "__main__":
    download_and_extract()
    load_data()
    