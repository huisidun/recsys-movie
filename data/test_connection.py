"""
проверка, что PostgreSQL запущен и доступен,
все таблицы существуют и параметры подключения верны
"""

import psycopg2

DB_CONFIG = {
    "host": "localhost",
    "port": 5433, 
    "dbname": "recsys",
    "user": "postgres",
    "password": "postgres",
}

def check_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = [row[0] for row in cur.fetchall()]
        
        print("[OK] Connected to database successfully")
        print(f"[INFO] Found {len(tables)} tables:")
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            print(f"  - {table}: {count} rows")
        
        expected = {"users", "items", "interactions"}
        if expected.issubset(set(tables)):
            print("[OK] All expected tables exist")
        else:
            missing = expected - set(tables)
            print(f"[ERROR] Missing tables: {missing}")
        
        conn.close()
        return True
        
    except psycopg2.Error as e:
        print(f"[ERROR] Connection failed: {e}")
        return False


if __name__ == "__main__":
    check_connection()