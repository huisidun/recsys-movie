import streamlit as st
import requests
import pandas as pd
from sqlalchemy import create_engine

st.set_page_config(page_title="Movie Recommender", page_icon="", layout="wide")

st.markdown("""
<style>
@media (prefers-color-scheme: dark) {
    .stApp { background-color: #2b2b2b !important; color: #e0e0e0 !important; }
    .stSidebar { background-color: #333333 !important; }
    .stButton>button { background-color: #3a3a3a !important; color: #e0e0e0 !important; border: 1px solid #555 !important; }
    .stTextInput>div>div>input, .stSelectbox>div>div>select, .stNumberInput>div>div>input {
        background-color: #3a3a3a !important; color: #e0e0e0 !important; border: 1px solid #555 !important;
    }
    h1, h2, h3 { color: #f0f0f0 !important; }
}
@media (prefers-color-scheme: light) {
    .stApp { background-color: #f5f5f5 !important; color: #333333 !important; }
    .stSidebar { background-color: #e8e8e8 !important; }
    .stButton>button { background-color: #ffffff !important; color: #333333 !important; border: 1px solid #ccc !important; }
    h1, h2, h3 { color: #222222 !important; }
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
    except Exception as e:
        st.error(f"Ошибка подключения: {e}")
        return None

if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'selected_user_id' not in st.session_state:
    st.session_state.selected_user_id = None
if 'search_query' not in st.session_state:
    st.session_state.search_query = ""

st.sidebar.title("Movie Recommender")
st.sidebar.markdown("---")

if st.sidebar.button("Главная"):
    st.session_state.page = 'home'
    st.session_state.search_query = ""  
    st.rerun()

if st.sidebar.button("Личный кабинет"):
    st.session_state.page = 'profile'
    st.rerun()

if st.sidebar.button("Новый пользователь"):
    st.session_state.page = 'new_user'
    st.session_state.search_query = ""  
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.caption("Рекомендательная система фильмов v1.0")
st.sidebar.caption("Гридасова Ангелина")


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
    
    default_index = 0
    if st.session_state.selected_user_id and st.session_state.selected_user_id in user_options.values():
        default_index = list(user_options.values()).index(st.session_state.selected_user_id)
    
    selected_label = st.selectbox("Выберите пользователя:", options=list(user_options.keys()), index=default_index)
    selected_user_id = user_options[selected_label]
    st.session_state.selected_user_id = selected_user_id  
    
    st.markdown("---")
    st.subheader("Получить рекомендации")
    
    col_rec1, col_rec2 = st.columns(2)
    with col_rec1:
        top_k = st.slider("Количество рекомендаций:", min_value=3, max_value=20, value=10, key="rec_top_k")
    with col_rec2:
        genre = st.selectbox("Жанр (необязательно):", [None, "Драма", "Комедия", "Боевик", "Фантастика", "Ужасы", "Триллер", "Романтика"], key="rec_genre")
    
    if st.button("Получить рекомендации", type="primary", key="btn_get_rec"):
        with st.spinner("Генерируем рекомендации..."):
            recommendations = get_recommendations(selected_user_id, top_k, genre)
        
        if recommendations and 'recommendations' in recommendations:
            st.success(f"Найдено {len(recommendations['recommendations'])} рекомендаций!")
            engine = get_db_engine()
            
            for i, movie in enumerate(recommendations['recommendations']):
                poster_query = f"SELECT poster_url, overview FROM items WHERE item_id = {movie['item_id']}"
                poster_df = pd.read_sql(poster_query, engine)
                poster_url = poster_df.iloc[0]['poster_url'] if not poster_df.empty else None
                overview = poster_df.iloc[0]['overview'] if not poster_df.empty and poster_df.iloc[0]['overview'] else ""
                
                col1, col2, col3 = st.columns([1, 3, 1])
                with col1:
                    st.image(poster_url if poster_url else "https://via.placeholder.com/150x225/4CAF50/FFFFFF?text=No+Poster", width=150)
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
    
    st.markdown("---")
    
    st.subheader("Поиск фильмов")
    search_query = st.text_input(
        "Введите название фильма (поиск работает даже с опечатками):", 
        value=st.session_state.search_query,
        key="movie_search"
    )
    st.session_state.search_query = search_query 
    
    if search_query and len(search_query) > 2:
        with st.spinner("Ищем фильмы..."):
            try:
                search_response = requests.get(f"http://127.0.0.1:8000/search_movies?query={search_query}", timeout=10)
                if search_response.status_code == 200:
                    results = search_response.json()['results']
                    
                    if not results:
                        st.info("Ничего не найдено. Попробуйте другое название.")
                    else:
                        st.markdown(f"Найдено совпадений: {len(results)}")
                        
                        for movie in results:
                            col1, col2, col3 = st.columns([1, 3, 2])
                            with col1:
                                st.image(movie.get('poster_url') or "https://via.placeholder.com/100x150", width=80)
                            with col2:
                                st.write(f"**{movie['title']}**")
                                st.caption(f"Совпадение: {movie['match_score']}%")
                            with col3:
                                rating = st.slider("Оценка", 0.5, 5.0, 4.0, step=0.5, key=f"rate_{movie['item_id']}")
                                if st.button("Сохранить оценку", key=f"btn_rate_{movie['item_id']}"):
                                    req = {"user_id": selected_user_id, "item_id": movie['item_id'], "rating": rating}
                                    resp = requests.post("http://127.0.0.1:8000/rate_movie", json=req)
                                    if resp.status_code == 200:
                                        st.success("Оценка сохранена!")
                                        st.rerun()
                                    else:
                                        st.error("Ошибка сохранения")
                                
                                if st.button("В 'Хочу посмотреть'", key=f"btn_wl_{movie['item_id']}"):
                                    req = {"user_id": selected_user_id, "item_id": movie['item_id'], "action": "add"}
                                    resp = requests.post("http://127.0.0.1:8000/watchlist", json=req)
                                    if resp.status_code == 200:
                                        st.success("Добавлено в список!")
                                        st.rerun()
                                    else:
                                        st.error("Ошибка добавления")
                            st.divider()
            except Exception as e:
                st.error(f"Ошибка поиска: {e}")
    
    st.markdown("---")
    
    col_hist, col_wl = st.columns(2)
    
    with col_hist:
        st.subheader("Мои оценки")
        with st.spinner("Загрузка истории..."):
            profile_resp = requests.get(f"http://127.0.0.1:8000/user_profile?user_id={selected_user_id}")
            if profile_resp.status_code == 200:
                profile_data = profile_resp.json()
                
                if not profile_data['rated_movies']:
                    st.info("Вы ещё ничего не оценили.")
                else:
                    for movie in profile_data['rated_movies']:
                        st.markdown(f"**{movie['title']}** — {movie['rating']}")
            else:
                st.error("Не удалось загрузить профиль")
    
    with col_wl:
        st.subheader("Хочу посмотреть")
        if 'profile_data' in locals() and profile_data['watchlist']:
            for movie in profile_data['watchlist']:
                col_wl_1, col_wl_2 = st.columns([3, 1])
                with col_wl_1:
                    st.write(f"{movie['title']}")
                with col_wl_2:
                    if st.button("Удалить", key=f"rm_wl_{movie['item_id']}"):
                        req = {"user_id": selected_user_id, "item_id": movie['item_id'], "action": "remove"}
                        requests.post("http://127.0.0.1:8000/watchlist", json=req)
                        st.rerun()
        else:
            st.info("Список пуст.")

elif st.session_state.page == 'new_user':
    st.title("Регистрация нового пользователя")
    
    st.subheader("Расскажите о себе")
    col1, col2, col3 = st.columns(3)
    with col1:
        new_name = st.text_input("Как к вам обращаться?", value="", key="new_user_name")
    with col2:
        new_age = st.number_input("Ваш возраст", min_value=10, max_value=100, value=25, key="new_user_age")
    with col3:
        new_country = st.selectbox("Ваша страна", ["RU", "US", "DE", "FR", "UK", "JP", "CA", "AU", "IT", "ES"], key="new_user_country")
    
    st.markdown("---")
    st.subheader("Оцените фильмы")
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
                st.image(current_movie.get('poster_url') or "https://via.placeholder.com/150x225/4CAF50/FFFFFF?text=No+Poster", width=150)
            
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
        
        if st.button("Создать профиль и получить рекомендации", type="primary"):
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
                        st.session_state.selected_user_id = new_user_id  # Сохраняем нового пользователя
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
                                poster_url = poster_df.iloc[0]['poster_url'] if not poster_df.empty else None
                                overview = poster_df.iloc[0]['overview'] if not poster_df.empty and poster_df.iloc[0]['overview'] else ""
                                
                                col1, col2, col3 = st.columns([1, 3, 1])
                                with col1:
                                    st.image(poster_url if poster_url else "https://via.placeholder.com/150x225/4CAF50/FFFFFF?text=No+Poster", width=150)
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