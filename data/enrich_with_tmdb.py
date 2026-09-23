# обогащения данных о фильмах через TMDB API
# TMDB API: https://www.themoviedb.org/documentation/api

import os
import time
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_BASE_URL = "https://api.themoviedb.org/3"
IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"
LINKS_PATH = Path(__file__).resolve().parent.parent / "ml-latest-small" / "links.csv"

if not TMDB_API_KEY:
    raise ValueError(
        "TMDB_API_KEY не установлен! "
        "Создай файл .env в корне проекта и добавь туда свой ключ."
    )

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5433)),
    "dbname": os.getenv("DB_NAME", "recsys"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

def get_movie_by_tmdb_id(tmdb_id, max_retries=3):
    """Получает фильм по точному TMDB ID из links.csv."""
    if pd.isna(tmdb_id):
        return None

    movie_url = f"{TMDB_BASE_URL}/movie/{int(tmdb_id)}"
    params = {
        "api_key": TMDB_API_KEY,
        "language": "ru-RU",
    }

    for attempt in range(max_retries):
        try:
            response = requests.get(movie_url, params=params, timeout=15)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"  Попытка {attempt + 1}/{max_retries} не удалась: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    return None


def search_movie_on_tmdb(title, year=None, max_retries=3):
    """
    Ищет фильм на TMDB по названию и (опционально) году
    Возвращает poster_path и overview, если фильм найден
    """
    clean_title = title.split('(')[0].strip()
    
    search_url = f"{TMDB_BASE_URL}/search/movie"
    params = {
        'api_key': TMDB_API_KEY,
        'query': clean_title,
        'language': 'ru-RU'
    }
    
    if year:
        params['year'] = year
    
    for attempt in range(max_retries):
        try:
            response = requests.get(search_url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            if data['results']:
                movie = data['results'][0]
                poster_path = movie.get('poster_path')
                overview = movie.get('overview', '')
                
                poster_url = f"{IMAGE_BASE_URL}{poster_path}" if poster_path else None
                
                return poster_url, overview
            
            return None, None
            
        except requests.exceptions.RequestException as e:
            print(f"  Попытка {attempt + 1}/{max_retries} не удалась: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt) 
            else:
                print(f"  Все попытки исчерпаны, пропускаем фильм")
                return None, None

def enrich_movies():
    """
    Проходит по всем фильмам в БД, ищет их на TMDB и обновляет poster_url и overview
    Пропускает фильмы, которые уже были обогащены
    """
    print("подключение к базе данных..")
    db_url = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
    engine = create_engine(db_url)
    
    print("загрузка фильмов без постеров из БД..")
    query = "SELECT item_id, title FROM items WHERE poster_url IS NULL"
    movies_df = pd.read_sql(query, engine)
    if LINKS_PATH.exists():
        links_df = pd.read_csv(LINKS_PATH, usecols=["movieId", "tmdbId"])
        links_df = links_df.rename(columns={"movieId": "item_id", "tmdbId": "tmdb_id"})
        movies_df = movies_df.merge(links_df, on="item_id", how="left")
    else:
        movies_df["tmdb_id"] = None
    
    total_to_process = len(movies_df)
    print(f"найдено {total_to_process} фильмов для обогащения")
    
    if total_to_process == 0:
        print("все фильмы уже обогащены")
        return
    
    print("начинаем поиск на TMDB...")
    
    updated_count = 0
    not_found_count = 0
    error_count = 0
    
    for idx, row in movies_df.iterrows():
        item_id = row['item_id']
        title = row['title']
        
        if (idx + 1) % 50 == 0:
            print(f"прогресс: {idx + 1}/{total_to_process} (обновлено: {updated_count}, не найдено: {not_found_count}, ошибок: {error_count})")
        
        tmdb_movie = get_movie_by_tmdb_id(row["tmdb_id"])
        if tmdb_movie:
            poster_path = tmdb_movie.get("poster_path")
            poster_url = f"{IMAGE_BASE_URL}{poster_path}" if poster_path else None
            overview = tmdb_movie.get("overview", "")
        else:
            poster_url, overview = search_movie_on_tmdb(title)
        
        if poster_url or overview:
            update_query = """
                UPDATE items 
                SET poster_url = :poster_url, overview = :overview 
                WHERE item_id = :item_id
            """
            with engine.connect() as conn:
                conn.execute(
                    text(update_query),
                    {"poster_url": poster_url, "overview": overview, "item_id": item_id}
                )
                conn.commit()
            updated_count += 1
        else:
            not_found_count += 1
        
        time.sleep(0.1)
    
    print(f"\nобогащение завершено!")
    print(f"обновлено: {updated_count} фильмов")
    print(f"не найдено: {not_found_count} фильмов")
    print(f"ошибок: {error_count}")

if __name__ == "__main__":
    enrich_movies()