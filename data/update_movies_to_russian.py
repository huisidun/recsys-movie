# обновление названий фильмов на русские через TMDB API

import os
import time
import re
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_BASE_URL = "https://api.themoviedb.org/3"

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}

def get_russian_title(original_title, year=None):
    """получение русского названия фильма с TMDB"""
    search_url = f"{TMDB_BASE_URL}/search/movie"
    params = {
        'api_key': TMDB_API_KEY,
        'query': original_title.split('(')[0].strip(),
        'language': 'ru-RU'
    }
    
    if year:
        params['year'] = year
    
    try:
        response = requests.get(search_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data['results']:
            return data['results'][0].get('title')
        return None
    except Exception as e:
        return None

def update_movies():
    print("подключение к базе данных..")
    db_url = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
    engine = create_engine(db_url)
    
    print("загрузка списка фильмов...")
    movies_df = pd.read_sql("SELECT item_id, title FROM items", engine)
    
    # фильтр, чтобы обновлять только фильмы, у которых нет русских букв в названии
    movies_to_translate = movies_df[~movies_df['title'].str.contains(r'[а-яА-ЯёЁ]', na=False)].copy()
    
    print(f"найдено {len(movies_to_translate)} фильмов на английском для перевода")
    print("начало обновления")
    
    updated = 0
    not_found = 0
    
    for idx, row in movies_to_translate.iterrows():
        if (idx + 1) % 100 == 0:
            print(f"прогресс: {idx + 1}/{len(movies_to_translate)} (обновлено: {updated})")
        
        item_id = row['item_id']
        original_title = row['title']
        
        # извлечение года из названия, если он есть
        year = None
        match = re.search(r'\((\d{4})\)', original_title)
        if match:
            year = int(match.group(1))
        
        russian_title = get_russian_title(original_title, year)
        
        if russian_title and russian_title != original_title:
            update_query = "UPDATE items SET title = :title WHERE item_id = :item_id"
            with engine.connect() as conn:
                conn.execute(text(update_query), {"title": russian_title, "item_id": item_id})
                conn.commit()
            updated += 1
        else:
            not_found += 1
        
        time.sleep(0.1)  # задержка, чтобы не превысить лимит TMDB
    
    print(f"\nобновление завершено")
    print(f"обновлено: {updated} фильмов")
    print(f"не найдено/уже на русском: {not_found} фильмов")

if __name__ == "__main__":
    if not TMDB_API_KEY or TMDB_API_KEY == "your_tmdb_api_key_here":
        print("ошибка: не установлен TMDB_API_KEY в .env файле")
        exit(1)
    
    update_movies()