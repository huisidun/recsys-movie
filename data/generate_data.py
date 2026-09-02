"""
генератор синтетических данных

чтобы быстро отладить пайплайн без скачивания огромных датасетов,
контролировать распределения 
в дальнейшем заменить на реальный датасет
"""

import random
from datetime import datetime, timedelta
import psycopg2
from psycopg2 import IntegrityError

NUM_USERS = 1000
NUM_ITEMS = 200
NUM_INTERACTIONS = 15_000

GENRES = ["Action", "Drama", "Comedy", "Sci-Fi", "Horror", "Romance", "Thriller"]
COUNTRIES = ["RU", "US", "DE", "FR", "UK", "JP"]

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def generate_users(conn):
    cur = conn.cursor()
    for i in range(1, NUM_USERS + 1):
        cur.execute(
            "INSERT INTO users (username, age, gender, country) VALUES (%s, %s, %s, %s)",
            (f"user_{i}", random.randint(18, 65), random.choice(["M", "F"]), random.choice(COUNTRIES))
        )
    conn.commit()
    print(f"[ok] created {NUM_USERS} users")

def generate_items(conn):
    cur = conn.cursor()
    for i in range(1, NUM_ITEMS + 1):
        n_genres = random.randint(1, 3)
        genres = "|".join(random.sample(GENRES, n_genres))
        cur.execute(
            "INSERT INTO items (title, genres, release_year, duration_min) VALUES (%s, %s, %s, %s)",
            (f"Movie {i}", genres, random.randint(1970, 2024), random.randint(80, 180))
        )
    conn.commit()
    print(f"[ok] created {NUM_ITEMS} items")

def generate_interactions(conn):
    cur = conn.cursor()
    base_time = datetime(2024, 1, 1)
    inserted = 0
    duplicates = 0
    attempts = 0

    while inserted < NUM_INTERACTIONS and attempts < NUM_INTERACTIONS * 2:
        attempts += 1
        
        user_id = int(random.paretovariate(1.5) * 50) % NUM_USERS + 1
        item_id = random.randint(1, NUM_ITEMS)
        rating = round(max(0.5, min(5.0, random.gauss(3.5, 1.0))), 1)
        watched_at = base_time + timedelta(days=random.randint(0, 365), hours=random.randint(0, 23))

        try:
            cur.execute(
                "INSERT INTO interactions (user_id, item_id, rating, watched_at) VALUES (%s, %s, %s, %s)",
                (user_id, item_id, rating, watched_at)
            )
            inserted += 1
        except IntegrityError:
            conn.rollback()
            duplicates += 1
            continue

    conn.commit()
    print(f"[ok] created {inserted} interactions ({duplicates} duplicates skipped)")

def main():
    print("Connecting to DB...")
    conn = get_connection()
    
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] > 0:
        print("[warn] Tables are not empty. Skipping generation.")
        print("[hint] To reset, run: docker-compose down -v")
        conn.close()
        return

    generate_users(conn)
    generate_items(conn)
    generate_interactions(conn)
    conn.close()
    print("\n[done] Data generation complete!")

if __name__ == "__main__":
    main()