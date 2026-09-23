import streamlit as st
import requests
import pandas as pd
import re
import os
from pathlib import Path
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

st.markdown("""
<style>
/* базовые цвета */
:root {
    --bg-primary: #e8eef5;
    --bg-secondary: #d4dde8;
    --bg-card: #f0f4f8;
    --text-primary: #2c3e50;
    --text-secondary: #5a6c7d;
    --accent: #5b7c99;
    --accent-hover: #4a6580;
    --border: #c5d0dc;
}

/* светлая тема */
.stApp {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
}

.stSidebar {
    background-color: var(--bg-secondary) !important;
    border-right: 1px solid var(--border);
}

h1, h2, h3 {
    color: var(--text-primary) !important;
    font-weight: 600 !important;
}

/* кнопки */
.stButton>button {
    background-color: var(--accent) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.5rem 1rem !important;
    font-weight: 500 !important;
    transition: all 0.3s ease !important;
}

.stButton>button:hover {
    background-color: var(--accent-hover) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 12px rgba(91, 124, 153, 0.3) !important;
}

/* кнопка подробнее */
.stButton>button[kind="secondary"] {
    background-color: transparent !important;
    color: var(--accent) !important;
    border: 1px solid var(--accent) !important;
    box-shadow: none !important;
}

.stButton>button[kind="secondary"]:hover {
    background-color: var(--accent) !important;
    color: white !important;
}

/* поля ввода */
.stTextInput>div>div>input, .stSelectbox>div>div>select, .stNumberInput>div>div>input {
    background-color: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
}

/* карточки фильмов */
.movie-card {
    background-color: var(--bg-card) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    margin: 0.5rem 0 !important;
    border: 1px solid var(--border) !important;
    transition: all 0.3s ease !important;
}

.movie-card:hover {
    transform: translateY(-4px) !important;
    box-shadow: 0 8px 24px rgba(91, 124, 153, 0.2) !important;
    border-color: var(--accent) !important;
}

[data-testid="stImage"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    margin: 0 !important;
}

[data-testid="stImage"] > div {
    background: transparent !important;
    padding: 0 !important;
    border: none !important;
    min-height: 0 !important;
}

[data-testid="stImage"] img {
    background: transparent !important;
    display: block !important;
    margin: 0 !important;
}

/* убираем блоки вокруг колонок */
[data-testid="column"] {
    background: transparent !important;
}

/* анимация на афише */
[data-testid="stImage"] img {
    transition: transform 0.3s ease, box-shadow 0.3s ease !important;
    border-radius: 8px !important;
}

[data-testid="stImage"] img:hover {
    transform: scale(1.05) !important;
    box-shadow: 0 8px 24px rgba(91, 124, 153, 0.3) !important;
}

[data-testid="stImage"] {
    max-width: 120px !important;
}

[data-testid="stDialog"] [data-testid="stImage"] {
    max-width: 180px !important;
}

/* Компактное центрированное окно подробностей */
[data-testid="stDialog"],
div[role="dialog"] {
    width: min(640px, 92vw) !important;
    max-width: 640px !important;
    max-height: 82vh !important;
    margin: auto !important;
    background: transparent !important;
    border: none !important;
}

[data-testid="stDialog"] > div,
div[role="dialog"] > div {
    width: 100% !important;
    max-width: 640px !important;
    max-height: 82vh !important;
    box-sizing: border-box !important;
    background-color: #ffffff !important;
    color: var(--text-primary) !important;
    border-radius: 12px !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
}

[data-testid="stDialog"] [data-testid="stVerticalBlock"],
div[role="dialog"] [data-testid="stVerticalBlock"] {
    max-width: 640px !important;
    margin: 0 auto !important;
    background-color: #ffffff !important;
}

div[data-testid="stSlider"] > div > div > div > div {
    background-color: #5b7c99 !important;
}

div[data-testid="stSlider"] > div > div > div > div:hover {
    background-color: #5b7c99 !important;
}

/* метрики */
[data-testid="stMetric"] {
    background-color: var(--bg-card) !important;
    padding: 1rem !important; 
    border-radius: 8px !important;
    border: 1px solid var(--border) !important;
}

/* адаптивность */
@media (max-width: 768px) {
    .stApp {
        padding: 0.5rem !important;
    }
    
    [data-testid="column"] {
        padding: 0.25rem !important;
    }

    [data-testid="stHorizontalBlock"] {
        flex-direction: column !important;
    }
    
    h1 { font-size: 1.5rem !important; }
    h2 { font-size: 1.25rem !important; }
    h3 { font-size: 1.1rem !important; }

    .stButton > button,
    .stDownloadButton > button {
        min-height: 44px !important;
    }

    [data-testid="stDialog"] > div,
    div[role="dialog"] > div {
        width: 100vw !important;
        max-width: 100vw !important;
        height: 100vh !important;
        max-height: 100vh !important;
        margin: 0 !important;
        border-radius: 0 !important;
        overflow-y: auto !important;
    }

    [data-testid="stImage"] {
        max-width: 80px !important;
    }

    [data-testid="stDialog"] [data-testid="stImage"] {
        max-width: 150px !important;
    }
}

/* темная тема */
@media (prefers-color-scheme: dark) {
    :root {
        --bg-primary: #1a2332;
        --bg-secondary: #243447;
        --bg-card: #2d3e52;
        --text-primary: #e8eef5;
        --text-secondary: #b0bec5;
        --accent: #7a9bb5;
        --accent-hover: #9bb8d0;
        --border: #3d5266;
    }
    
    .stApp {
        background-color: var(--bg-primary) !important;
        color: var(--text-primary) !important;
    }
    
    .stSidebar {
        background-color: var(--bg-secondary) !important;
    }

    [data-testid="stDialog"] > div,
    div[role="dialog"] > div,
    [data-testid="stDialog"] [data-testid="stVerticalBlock"],
    div[role="dialog"] [data-testid="stVerticalBlock"] {
        background-color: var(--bg-card) !important;
    }
    
    h1, h2, h3 {
        color: var(--text-primary) !important;
    }
    
    .movie-card {
        background-color: var(--bg-card) !important;
        border-color: var(--border) !important;
    }
}
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_db_engine():
    return create_engine("postgresql://postgres:postgres@localhost:5433/recsys")

@st.cache_data(ttl=30)
def get_users_list():
    engine = get_db_engine()
    return pd.read_sql("SELECT user_id, username, age, country FROM users ORDER BY user_id", engine)


@st.cache_data(ttl=10, show_spinner=False)
def check_username_availability(username):
    """Возвращает True, если имя свободно, False, если уже занято."""
    response = requests.get(
        "http://127.0.0.1:8000/check_username",
        params={"username": username},
        timeout=5,
    )
    response.raise_for_status()
    return bool(response.json().get("available", False))


TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"
TMDB_API_KEY = os.getenv("TMDB_API_KEY")
LINKS_PATH = Path(__file__).resolve().parent / "ml-latest-small" / "links.csv"


@st.cache_data
def get_tmdb_id_map():
    """Загружает стабильное соответствие MovieLens movieId и TMDB movie ID."""
    if not LINKS_PATH.exists():
        return {}

    links_df = pd.read_csv(LINKS_PATH, usecols=["movieId", "tmdbId"])
    links_df = links_df.dropna(subset=["movieId", "tmdbId"])
    return {
        int(row["movieId"]): int(row["tmdbId"])
        for _, row in links_df.iterrows()
    }


@st.cache_data(ttl=3600, show_spinner=False)
def get_tmdb_movie(tmdb_id):
    """Получает локализованные данные фильма и credits напрямую по TMDB ID."""
    if not TMDB_API_KEY or not tmdb_id:
        return None

    try:
        response = requests.get(
            f"{TMDB_BASE_URL}/movie/{int(tmdb_id)}",
            params={
                "api_key": TMDB_API_KEY,
                "language": "ru-RU",
                "append_to_response": "credits",
            },
            timeout=10,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def get_tmdb_fallback(movie_id):
    """Возвращает данные TMDB для фильма MovieLens, если они доступны."""
    tmdb_id = get_tmdb_id_map().get(int(movie_id))
    return get_tmdb_movie(tmdb_id)


def get_poster_url(movie_id, poster_url=None):
    """Возвращает рабочий URL постера из БД или TMDB."""
    if poster_url is not None and not pd.isna(poster_url):
        normalized_url = str(poster_url).strip()
        if normalized_url:
            return normalized_url

    tmdb_movie = get_tmdb_fallback(movie_id)
    poster_path = tmdb_movie.get("poster_path") if tmdb_movie else None
    return f"{TMDB_IMAGE_BASE_URL}{poster_path}" if poster_path else ""


@st.cache_data(ttl=60)
def get_recommendations(user_id, top_k=10, genre=None):
    api_url = "http://127.0.0.1:8000/recommend"
    payload = {"user_id": user_id, "top_k": top_k}
    if genre:
        payload["genre"] = genre
    
    try:
        response = requests.post(api_url, json=payload, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Ошибка API: {response.status_code} - {response.text}")
            return None
    except requests.RequestException as e:
        st.error(f"Ошибка подключения: {e}")
        return None

def _display_value(value):
    """Возвращает непустое значение для отображения в карточке фильма."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    if pd.isna(value):
        return ""
    return str(value)


@st.dialog("Подробнее о фильме", width="small")
def show_movie_dialog(movie_id, user_id, predicted_rating=None):
    show_movie_details(movie_id, user_id, predicted_rating)


def show_movie_details(movie_id, user_id, predicted_rating=None):
    """Показывает детальную информацию о фильме."""
    try:
        engine = get_db_engine()
        movie_df = pd.read_sql(
            text("SELECT * FROM items WHERE item_id = :movie_id"),
            engine,
            params={"movie_id": int(movie_id)},
        )
        
        if movie_df.empty:
            st.error("Фильм не найден")
            return
        
        movie = movie_df.iloc[0].to_dict()
        tmdb_movie = get_tmdb_fallback(movie_id)
        if tmdb_movie:
            credits = tmdb_movie.get("credits", {})
            crew = credits.get("crew", [])
            cast = credits.get("cast", [])
            director_names = [
                person.get("name")
                for person in crew
                if person.get("job") == "Director" and person.get("name")
            ]
            cast_names = [
                f"{person.get('name')} — {person.get('character') or 'роль не указана'}"
                for person in cast[:10]
                if person.get("name")
            ]
            tmdb_genres = [
                genre.get("name")
                for genre in tmdb_movie.get("genres", [])
                if genre.get("name")
            ]
            movie.update({
                "title": (
                    tmdb_movie.get("title")
                    or tmdb_movie.get("original_title")
                    or movie.get("title")
                ),
                "poster_url": (
                    f"{TMDB_IMAGE_BASE_URL}{tmdb_movie['poster_path']}"
                    if tmdb_movie.get("poster_path")
                    else movie.get("poster_url")
                ),
                "overview": tmdb_movie.get("overview") or movie.get("overview"),
                "genres": ", ".join(tmdb_genres) or movie.get("genres"),
                "release_date": tmdb_movie.get("release_date") or movie.get("release_date"),
                "director": ", ".join(dict.fromkeys(director_names))
                or movie.get("director"),
                "actors": ", ".join(cast_names) or movie.get("actors"),
                "vote_average": tmdb_movie.get("vote_average") or movie.get("vote_average"),
            })

        title = _display_value(movie.get("title")) or "Без названия"
        poster_url = _display_value(movie.get("poster_url"))
        genres = _display_value(movie.get("genres")).replace("|", ", ")
        overview = _display_value(movie.get("overview"))

        year = ""
        for key in ("release_year", "year", "release_date", "published_year"):
            if movie.get(key) is not None and not pd.isna(movie.get(key)):
                year = str(movie[key])[:4]
                break
        if not year:
            year_match = re.search(r"\((\d{4})\)|\b(19\d{2}|20\d{2})\b", title)
            if year_match:
                year = next(group for group in year_match.groups() if group)

        director = next(
            (_display_value(movie.get(key)) for key in ("director", "directors") if _display_value(movie.get(key))),
            "",
        )
        actors = next(
            (_display_value(movie.get(key)) for key in ("actors", "cast", "actor") if _display_value(movie.get(key))),
            "",
        )
        stored_rating = next(
            (_display_value(movie.get(key)) for key in ("rating", "vote_average", "avg_rating") if _display_value(movie.get(key))),
            "",
        )
        
        col1, col2 = st.columns([1, 2])
        with col1:
            if poster_url:
                st.image(poster_url, width=180)
            else:
                st.image("https://via.placeholder.com/180x270/5b7c99/ffffff?text=No+Poster", width=180)
        
        with col2:
            st.markdown(f"### {title}")
            if year:
                st.markdown(f"**Год выпуска:** {year}")
            
            if genres:
                st.markdown(f"**Жанры:** {genres}")
            if director:
                st.markdown(f"**Режиссёр:** {director}")
            if actors:
                st.markdown("**Актёры:**")
                st.markdown("\n".join(f"- {actor}" for actor in actors.split(", ")))
            if predicted_rating is not None:
                st.markdown(f"**Рейтинг системы:** {float(predicted_rating):.1f}/5.0")
            elif stored_rating:
                st.markdown(f"**Рейтинг:** {stored_rating}")
            
            if overview:
                st.markdown("**Описание:**")
                st.write(overview)
            else:
                st.info("Описание недоступно")
        
        rating = st.slider("Ваша оценка", 0.5, 5.0, 4.0, step=0.5, key=f"details_rate_{movie_id}")
        col_rate, col_watchlist, col_close = st.columns(3)
        with col_rate:
            if st.button("Оценить", key=f"details_save_rate_{movie_id}", type="primary", use_container_width=True):
                req = {"user_id": user_id, "item_id": movie_id, "rating": rating}
                resp = requests.post("http://127.0.0.1:8000/rate_movie", json=req, timeout=10)
                if resp.status_code == 200:
                    st.success("Оценка сохранена!")
                else:
                    st.error("Ошибка сохранения")
        
        with col_watchlist:
            if st.button("В хочу посмотреть", key=f"details_wl_{movie_id}", use_container_width=True):
                req = {"user_id": user_id, "item_id": movie_id, "action": "add"}
                resp = requests.post("http://127.0.0.1:8000/watchlist", json=req, timeout=10)
                if resp.status_code == 200:
                    st.success("Добавлено!")
                else:
                    st.error("Ошибка добавления")
        
        with col_close:
            if st.button("Закрыть", key=f"details_close_{movie_id}", use_container_width=True):
                st.session_state.selected_movie_id = None
                st.rerun()

    except Exception as e:
        st.error(f"Ошибка загрузки информации: {e}")


def render_recommendations(user_id):
    st.subheader("Получить рекомендации")
    col_rec1, col_rec2 = st.columns(2)
    with col_rec1:
        top_k = st.slider("Количество рекомендаций:", 3, 20, 10, key="rec_top_k")
    with col_rec2:
        genre = st.selectbox(
            "Жанр (необязательно):",
            [None, "Драма", "Комедия", "Боевик", "Фантастика", "Ужасы", "Триллер", "Романтика"],
            key="rec_genre",
        )

    if st.button("Получить рекомендации", type="primary", key="btn_get_rec"):
        with st.spinner("Генерируем рекомендации..."):
            st.session_state.recommendations = get_recommendations(user_id, top_k, genre)

    recommendations = st.session_state.recommendations
    if not recommendations or "recommendations" not in recommendations:
        if recommendations is not None:
            st.warning("Не удалось получить рекомендации.")
        return

    st.success(f"Найдено {len(recommendations['recommendations'])} рекомендаций!")
    engine = get_db_engine()
    for i, movie in enumerate(recommendations["recommendations"]):
        movie_df = pd.read_sql(
            text("SELECT poster_url, overview, genres FROM items WHERE item_id = :item_id"),
            engine,
            params={"item_id": int(movie["item_id"])},
        )
        row = movie_df.iloc[0] if not movie_df.empty else {}
        poster_url = get_poster_url(
            movie["item_id"],
            row.get("poster_url") if not movie_df.empty else None,
        )
        overview = row.get("overview") if not movie_df.empty else ""
        genres = row.get("genres") if not movie_df.empty else ""
        col1, col2, col3 = st.columns([1, 3, 1])
        with col1:
            st.image(poster_url or "https://via.placeholder.com/120x180/5b7c99/ffffff?text=No+Poster", width=120)
        with col2:
            st.markdown(f"### {i + 1}. {movie['title']}")
            if genres:
                st.caption(f"Жанр: {str(genres).replace('|', ', ')}")
            st.markdown(f"**Оценка:** {movie['predicted_rating']}/5.0")
            if overview:
                st.caption(str(overview)[:100] + ("..." if len(str(overview)) > 100 else ""))
            if st.button("Подробнее", key=f"btn_details_{movie['item_id']}", type="secondary"):
                st.session_state.selected_movie_id = int(movie["item_id"])
                st.session_state.selected_movie_rating = movie.get("predicted_rating")
                st.rerun()
        with col3:
            st.metric("Рейтинг", f"{movie['predicted_rating']}")
        if i < len(recommendations["recommendations"]) - 1:
            st.divider()


def render_search(user_id):
    st.subheader("Поиск фильмов")
    search_query = st.text_input(
        "Введите название фильма (поиск работает даже с опечатками):",
        value=st.session_state.search_query,
        key="movie_search",
    )
    st.session_state.search_query = search_query
    if not search_query or len(search_query) <= 2:
        return
    try:
        response = requests.get(
            "http://127.0.0.1:8000/search_movies",
            params={"query": search_query},
            timeout=10,
        )
        response.raise_for_status()
        results = response.json()["results"]
        if not results:
            st.info("Ничего не найдено. Попробуйте другое название.")
            return
        st.markdown(f"Найдено совпадений: {len(results)}")
        for movie in results:
            col1, col2, col3 = st.columns([1, 3, 2])
            with col1:
                st.image(
                    get_poster_url(movie["item_id"], movie.get("poster_url"))
                    or "https://via.placeholder.com/100x150/5b7c99/ffffff?text=No+Poster",
                    width=100,
                )
            with col2:
                st.markdown(f"**{movie['title']}**")
                st.caption(f"Совпадение: {movie['match_score']}%")
                if st.button("Подробнее", key=f"search_details_{movie['item_id']}"):
                    st.session_state.selected_movie_id = int(movie["item_id"])
                    st.session_state.selected_movie_rating = None
                    st.rerun()
            with col3:
                rating = st.slider("Оценка", 0.5, 5.0, 4.0, step=0.5, key=f"rate_{movie['item_id']}")
                if st.button("Сохранить оценку", key=f"btn_rate_{movie['item_id']}"):
                    response = requests.post(
                        "http://127.0.0.1:8000/rate_movie",
                        json={"user_id": user_id, "item_id": movie["item_id"], "rating": rating},
                        timeout=10,
                    )
                    response.raise_for_status()
                    st.success("Оценка сохранена!")
            st.divider()
    except requests.RequestException as exc:
        st.error(f"Ошибка поиска: {exc}")


def render_rated_movies(rated_movies):
    st.subheader("Мои оценки")
    if not rated_movies:
        st.info("Вы ещё ничего не оценили.")
        return
    for movie in rated_movies:
        st.markdown(f"**{movie['title']}** — {movie['rating']}")


def render_watchlist(user_id, watchlist):
    st.subheader("Хочу посмотреть")
    if not watchlist:
        st.info("Список пуст.")
        return
    csv_data = pd.DataFrame(watchlist).to_csv(index=False).encode("utf-8")
    st.download_button(
        "Скачать список",
        data=csv_data,
        file_name=f"watchlist_user_{user_id}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    for movie in watchlist:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write(movie["title"])
        with col2:
            if st.button("Удалить", key=f"rm_wl_{movie['item_id']}"):
                response = requests.post(
                    "http://127.0.0.1:8000/watchlist",
                    json={"user_id": user_id, "item_id": movie["item_id"], "action": "remove"},
                    timeout=10,
                )
                response.raise_for_status()
                st.rerun()


@st.cache_data(ttl=60)
def get_popular_movies(limit=10):
    engine = get_db_engine()
    query = text("""
        SELECT i.item_id, i.title, i.poster_url,
               COUNT(r.interaction_id) AS rating_count,
               AVG(r.rating) AS average_rating,
               COUNT(r.interaction_id) * AVG(r.rating) AS popularity_score
        FROM items i
        JOIN interactions r ON r.item_id = i.item_id
        GROUP BY i.item_id, i.title, i.poster_url
        HAVING AVG(r.rating) > 3.5
        ORDER BY popularity_score DESC, rating_count DESC
        LIMIT :limit
    """)
    return pd.read_sql(query, engine, params={"limit": limit})


def render_popular_movies():
    st.title("Популярные фильмы")
    st.caption("Топ-10 по количеству оценок и среднему рейтингу.")
    movies = get_popular_movies()
    if movies.empty:
        st.info("Популярные фильмы пока недоступны.")
        return
    for _, movie in movies.iterrows():
        col1, col2 = st.columns([1, 5])
        poster_url = get_poster_url(movie["item_id"], movie["poster_url"])
        with col1:
            st.image(poster_url or "https://via.placeholder.com/120x180/5b7c99/ffffff?text=No+Poster", width=120)
        with col2:
            st.subheader(str(movie["title"]))
            st.caption(f"Оценок: {int(movie['rating_count'])} · Средний рейтинг: {float(movie['average_rating']):.1f}/5")
        st.divider()


if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'selected_user_id' not in st.session_state:
    st.session_state.selected_user_id = None
if 'last_user_id' not in st.session_state:
    st.session_state.last_user_id = None
if 'profile_authenticated' not in st.session_state:
    st.session_state.profile_authenticated = False
if 'search_query' not in st.session_state:
    st.session_state.search_query = ""
# ВАЖНО: переименовали переменную, чтобы не конфликтовала с функцией
if 'selected_movie_id' not in st.session_state:
    st.session_state.selected_movie_id = None
if 'selected_movie_rating' not in st.session_state:
    st.session_state.selected_movie_rating = None
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = None

st.sidebar.title("Movie Recommender")
st.sidebar.markdown("---")
if st.sidebar.button("Главная"):
    st.session_state.page = 'home'
    st.session_state.search_query = ""
    st.session_state.selected_movie_id = None
    st.rerun()

if st.sidebar.button("Личный кабинет"):
    st.session_state.page = 'profile'
    st.session_state.profile_authenticated = False
    st.session_state.selected_movie_id = None
    st.rerun()

if st.sidebar.button("Новый пользователь"):
    st.session_state.page = 'new_user'
    st.session_state.profile_authenticated = False
    st.session_state.search_query = ""
    st.session_state.selected_movie_id = None
    st.rerun()

if st.sidebar.button("Популярные фильмы"):
    st.session_state.page = "popular"
    st.session_state.selected_movie_id = None
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.caption("Рекомендательная система фильмов ")

if st.session_state.page == 'home':
    st.title("Персональные рекомендации фильмов")
    st.markdown("""
    Этот сервис помогает вам находить фильмы, которые могут вам понравиться, 
    на основе ваших предпочтений и оценок.
    
    **Как это работает:**
    
    Система анализирует ваши оценки фильмов и сравнивает их с оценками других пользователей. 
    На основе этого анализа она предсказывает, какие фильмы вам могут понравиться, 
    даже если вы ещё не слышали о них.
    
    **Для чего это можно использовать:**
    
    - Найти интересные фильмы для просмотра
    - Открыть для себя новые жанры и режиссёров
    - Составить список фильмов, которые хочется посмотреть
    - Получить персональные рекомендации на основе ваших вкусов
    
    Начните с регистрации нового пользователя или войдите в существующий аккаунт 
    через личный кабинет, чтобы получить персональные рекомендации.
    """)

elif st.session_state.page == "popular":
    render_popular_movies()


elif st.session_state.page == 'profile':
    st.title("Личный кабинет")
    
    users_df = get_users_list()
    if users_df.empty:
        st.error("База данных пуста.")
        st.stop()
    
    user_options = {}
    for _, row in users_df.iterrows():
        label = f"{row['username']} ({row['age']} лет, {row['country']})"
        user_options[label] = row['user_id']

    if not st.session_state.profile_authenticated:
        st.info("Выберите свой профиль или создайте новый, чтобы открыть личный кабинет.")
        user_labels = list(user_options.keys())
        preferred_user_id = st.session_state.get("last_user_id")
        default_index = (
            list(user_options.values()).index(preferred_user_id)
            if preferred_user_id in user_options.values()
            else None
        )
        selected_label = st.selectbox(
            "Выберите себя:",
            options=user_labels,
            index=default_index,
            placeholder="Начните вводить имя для поиска",
            key="profile_user_choice",
            help="Введите имя или его часть для поиска.",
        )
        login_col, create_col = st.columns(2)
        with login_col:
            if st.button("Войти в профиль", type="primary", use_container_width=True):
                if selected_label is None:
                    st.warning("Сначала выберите пользователя.")
                else:
                    selected_user_id = user_options[selected_label]
                    st.session_state.selected_user_id = selected_user_id
                    st.session_state.last_user_id = selected_user_id
                    st.session_state.profile_authenticated = True
                    st.rerun()
        with create_col:
            if st.button("Создать новый профиль", use_container_width=True):
                st.session_state.page = "new_user"
                st.session_state.selected_movie_id = None
                st.rerun()
        st.stop()

    last_user_id = st.session_state.get("last_user_id")
    if last_user_id in user_options.values():
        user_options = dict(sorted(
            user_options.items(),
            key=lambda item: item[1] != last_user_id,
        ))
    
    default_index = 0
    preferred_user_id = last_user_id or st.session_state.selected_user_id
    if preferred_user_id in user_options.values():
        default_index = list(user_options.values()).index(preferred_user_id)
    
    selected_label = st.selectbox(
        "Выберите пользователя:",
        options=list(user_options.keys()),
        index=default_index,
        key="user_select_main",
        help="Начните вводить имя для поиска",
    )
    selected_user_id = user_options[selected_label]
    st.session_state.selected_user_id = selected_user_id
    st.session_state.last_user_id = selected_user_id

    profile_data = {}
    try:
        profile_resp = requests.get(
            f"http://127.0.0.1:8000/user_profile?user_id={selected_user_id}",
            timeout=10,
        )
        if profile_resp.status_code == 200:
            profile_data = profile_resp.json()
    except requests.RequestException as exc:
        st.warning(f"Не удалось загрузить статистику пользователя: {exc}")
        profile_data = {}

    rated_movies = profile_data.get("rated_movies", [])
    
    watchlist = profile_data.get("watchlist", [])
    stats = {}
    try:
        stats_response = requests.get(
            "http://127.0.0.1:8000/user_stats",
            params={"user_id": selected_user_id},
            timeout=10,
        )
        if stats_response.status_code == 200:
            stats = stats_response.json()
    except requests.RequestException as exc:
        st.warning(f"Не удалось загрузить статистику: {exc}")

    stat_cols = st.columns(3)
    stat_cols[0].metric("Оценено фильмов", stats.get("rated_count", len(rated_movies)))
    stat_cols[1].metric("Средний рейтинг", f"{stats.get('average_rating', 0):.1f}/5")
    stat_cols[2].metric("Любимый жанр", stats.get("favorite_genre") or "—")
    st.markdown("---")

    tab_recommendations, tab_rated, tab_watchlist, tab_search = st.tabs(
        ["Рекомендации", f"Мои оценки ({len(rated_movies)})",
         f"Хочу посмотреть ({len(watchlist)})", "Поиск"]
    )
    with tab_recommendations:
        render_recommendations(selected_user_id)
    with tab_rated:
        render_rated_movies(rated_movies)
    with tab_watchlist:
        render_watchlist(selected_user_id, watchlist)
    with tab_search:
        render_search(selected_user_id)


elif st.session_state.page == 'new_user':
    st.title("Регистрация нового пользователя")
    
    st.subheader("Шаг 1: Расскажите о себе")
    col1, col2, col3 = st.columns(3)
    with col1:
        new_name = st.text_input("Как к вам обращаться?", value="", key="new_user_name")
        normalized_name = new_name.strip()
        name_is_taken = False
        name_check_failed = False
        if normalized_name:
            try:
                name_is_taken = not check_username_availability(normalized_name)
            except requests.RequestException:
                name_check_failed = True

        if name_is_taken:
            st.error("Это имя уже занято. Придумайте другой юзернейм.")
        elif name_check_failed:
            st.warning("Не удалось проверить имя. Попробуйте ещё раз.")
    with col2:
        new_age = st.number_input("Ваш возраст", min_value=10, max_value=100, value=25, key="new_user_age")
    with col3:
        new_country = st.selectbox("Ваша страна", ["RU", "US", "DE", "FR", "UK", "JP", "CA", "AU", "IT", "ES"], key="new_user_country")
    
    st.markdown("---")
    st.subheader("Шаг 2: Оцените фильмы")
    st.markdown("Мы покажем популярные фильмы. Оцените те, что видели, или пропустите незнакомые.")
    
    if 'onboarding_movies' not in st.session_state:
        st.session_state.onboarding_movies = []
    if 'current_movie_index' not in st.session_state:
        st.session_state.current_movie_index = 0
    if 'ratings' not in st.session_state:
        st.session_state.ratings = {}
    if 'skipped_count' not in st.session_state:
        st.session_state.skipped_count = 0
    if 'show_recommendations' not in st.session_state:
        st.session_state.show_recommendations = False
    
    def load_random_movies(count=50):
        try:
            response = requests.get(f"http://127.0.0.1:8000/random_movies?count={count}", timeout=10)
            if response.status_code == 200:
                return response.json()['movies']
        except Exception as e:
            st.error(f"Ошибка загрузки: {e}")
        return []
    
    if not st.session_state.onboarding_movies and not st.session_state.show_recommendations:
        if st.button("Начать онбординг", type="primary"):
            with st.spinner("Загружаем фильмы..."):
                st.session_state.onboarding_movies = load_random_movies(50)
            st.rerun()
    
    if st.session_state.onboarding_movies and not st.session_state.show_recommendations:
        idx = st.session_state.current_movie_index
        
        if idx < len(st.session_state.onboarding_movies):
            current_movie = st.session_state.onboarding_movies[idx]
            
            col_poster, col_info = st.columns([1, 3])
            with col_poster:
                st.image(
                    get_poster_url(current_movie["item_id"], current_movie.get("poster_url"))
                    or "https://via.placeholder.com/150x225/5b7c99/ffffff?text=No+Poster",
                    use_container_width=True,
                )
            
            with col_info:
                st.subheader(current_movie['title'])
                st.markdown(f"**Фильм {idx + 1}** | Оценено: {len(st.session_state.ratings)} | Пропущено: {st.session_state.skipped_count}")
                rating = st.slider("Ваша оценка:", min_value=0.5, max_value=5.0, value=3.5, step=0.5, key=f"slider_{current_movie['item_id']}")
            
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("Оценить", type="primary", use_container_width=True):
                    st.session_state.ratings[current_movie['item_id']] = rating
                    st.session_state.current_movie_index += 1
                    if len(st.session_state.ratings) >= 5:
                        st.session_state.show_recommendations = True
                    st.rerun()
            
            with col_btn2:
                if st.button("Не знаю этот фильм", use_container_width=True):
                    st.session_state.skipped_count += 1
                    st.session_state.current_movie_index += 1
                    st.rerun()
                
                if st.session_state.skipped_count >= 2 and len(st.session_state.ratings) > 0:
                    st.caption("Чем больше фильмов вы оцените, тем точнее будут рекомендации.")
                    if st.button("Пропустить и получить рекомендации", type="secondary", use_container_width=True):
                        st.session_state.show_recommendations = True
                        st.rerun()
        else:
            st.info("Вы просмотрели все предложенные фильмы!")
            st.session_state.show_recommendations = True
            st.rerun()
    
    if st.session_state.show_recommendations:
        st.markdown("---")
        st.subheader("Создаём ваш профиль!")
        
        if len(st.session_state.ratings) < 5:
            st.warning(f"Вы оценили только {len(st.session_state.ratings)} фильмов. Рекомендации могут быть менее точными.")
        else:
            st.success(f"Отлично! Вы оценили {len(st.session_state.ratings)} фильмов.")
        
        if st.button(
            "Создать профиль и получить рекомендации",
            type="primary",
            disabled=name_is_taken,
        ):
            with st.spinner("Создаём профиль..."):
                payload = {
                    "age": int(new_age),
                    "country": str(new_country),
                    "name": str(new_name) if new_name else None,
                    "ratings": [{"item_id": int(k), "rating": float(v)} for k, v in st.session_state.ratings.items()]
                }
                
                try:
                    response = requests.post("http://127.0.0.1:8000/create_user", json=payload, timeout=10)
                    if response.status_code == 200:
                        new_user_id = response.json()['user_id']
                        st.session_state.selected_user_id = new_user_id
                        st.session_state.last_user_id = new_user_id
                        st.session_state.profile_authenticated = True
                        st.session_state.page = "profile"
                        st.success(f"Профиль создан! Ваш ID: {new_user_id}")
                        
                        get_users_list.clear()
                        
                        with st.spinner("Генерируем рекомендации..."):
                            recommendations = get_recommendations(new_user_id, top_k=10)
                        
                        if recommendations and 'recommendations' in recommendations:
                            st.subheader("Ваши персональные рекомендации:")
                            engine = get_db_engine()
                            for i, movie in enumerate(recommendations['recommendations']):
                                poster_query = f"SELECT poster_url, overview FROM items WHERE item_id = {movie['item_id']}"
                                poster_df = pd.read_sql(poster_query, engine)
                                poster_url = get_poster_url(
                                    movie["item_id"],
                                    poster_df.iloc[0]["poster_url"] if not poster_df.empty else None,
                                )
                                overview = poster_df.iloc[0]['overview'] if not poster_df.empty and poster_df.iloc[0]['overview'] else ""
                                
                                col1, col2, col3 = st.columns([1, 3, 1])
                                with col1:
                                    st.image(
                                        poster_url or "https://via.placeholder.com/150x225/5b7c99/ffffff?text=No+Poster",
                                        use_container_width=True,
                                    )
                                with col2:
                                    st.subheader(f"{i+1}. {movie['title']}")
                                    st.markdown(f"**Оценка:** {movie['predicted_rating']}/5.0")
                                    if overview:
                                        st.caption(overview[:150])
                                with col3:
                                    st.metric("Рейтинг", f"{movie['predicted_rating']}")
                                
                                if i < len(recommendations['recommendations']) - 1:
                                    st.divider()
                        else:
                            st.warning("Не удалось получить рекомендации.")
                    elif response.status_code == 409:
                        st.error("Пользователь с таким именем уже существует. Выберите другое имя.")
                    else:
                        st.error(f"Ошибка создания профиля: {response.status_code} - {response.text}")
                except Exception as e:
                    st.error(f"Ошибка: {e}")
            
            st.markdown("---")
            if st.button("Начать онбординг заново"):
                st.session_state.onboarding_movies = []
                st.session_state.current_movie_index = 0
                st.session_state.ratings = {}
                st.session_state.skipped_count = 0
                st.session_state.show_recommendations = False
                st.rerun()

if st.session_state.selected_movie_id is not None and st.session_state.selected_user_id is not None:
    show_movie_dialog(
        st.session_state.selected_movie_id,
        st.session_state.selected_user_id,
        st.session_state.selected_movie_rating,
    )