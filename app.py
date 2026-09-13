# Streamlit приложение для демонстрации рекомендательной системы

import streamlit as st
import requests
import pandas as pd
from sqlalchemy import create_engine

st.set_page_config(
    page_title="🎬 Movie Recommender",
    page_icon="🎬",
    layout="wide"
)

st.title("Персональные рекомендации фильмов")
st.markdown("""
Это демонстрационная версия рекомендательной системы. 
Система анализирует ваши предпочтения и предлагает фильмы, которые могут вам понравиться.
""")

@st.cache_resource
def get_db_engine():
    """Создаём подключение к PostgreSQL. Кэшируем, чтобы не создавать каждый раз."""
    return create_engine("postgresql://postgres:postgres@localhost:5433/recsys")

@st.cache_data
def get_users_list():
    """Загружаем список пользователей из базы для выпадающего списка."""
    try:
        engine = get_db_engine()
        query = "SELECT user_id, username, age, country FROM users ORDER BY user_id"
        users_df = pd.read_sql(query, engine)
        return users_df
    except Exception as e:
        st.error(f"Не удалось загрузить пользователей: {e}")
        return pd.DataFrame()

def get_recommendations(user_id, top_k=10):
    """
    Отправляем запрос к FastAPI сервису и получаем рекомендации.
    
    Args:
        user_id: ID пользователя
        top_k: сколько фильмов рекомендовать
    
    Returns:
        Список рекомендаций или None если ошибка
    """
    api_url = "http://127.0.0.1:8000/recommend"
    
    payload = {
        "user_id": user_id,
        "top_k": top_k
    }
    
    try:
        response = requests.post(api_url, json=payload, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Ошибка API: {response.status_code}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("Не удалось подключиться к серверу. Убедитесь, что FastAPI запущен:")
        st.code("uvicorn src.api.main:app --reload")
        return None
    except Exception as e:
        st.error(f"Произошла ошибка: {e}")
        return None

st.sidebar.header("Настройки")

users_df = get_users_list()

if not users_df.empty:
    user_options = {}
    for _, row in users_df.iterrows():
        label = f"Пользователь {row['user_id']} ({row['age']} лет, {row['country']})"
        user_options[label] = row['user_id']
    
    selected_label = st.sidebar.selectbox(
        "Выберите пользователя:",
        options=list(user_options.keys()),
        index=0  
    )
    
    selected_user_id = user_options[selected_label]
    
    top_k = st.sidebar.slider(
        "Количество рекомендаций:",
        min_value=3,
        max_value=20,
        value=10
    )
    
    if st.sidebar.button("Получить рекомендации", type="primary"):
        with st.spinner("Анализируем ваши предпочтения..."):
            recommendations = get_recommendations(selected_user_id, top_k)
        
        if recommendations and 'recommendations' in recommendations:
            st.success(f"Найдено {len(recommendations['recommendations'])} рекомендаций!")
            
            for i, movie in enumerate(recommendations['recommendations']):
                col1, col2, col3 = st.columns([1, 3, 1])
                
                with col1:
                    st.image(
                        "https://via.placeholder.com/150x225/4CAF50/FFFFFF?text=Movie",
                        use_column_width=True
                    )
                
                with col2:
                    st.subheader(f"{i+1}. {movie['title']}")
                    st.markdown(f"**Предсказанная оценка:** ⭐ {movie['predicted_rating']}/5.0")
                    st.markdown(f"**ID фильма:** {movie['item_id']}")
                
                with col3:
                    st.metric(
                        label="Рейтинг",
                        value=f"{movie['predicted_rating']}",
                        delta=None
                    )
                
                if i < len(recommendations['recommendations']) - 1:
                    st.divider()
        else:
            st.warning("Не удалось получить рекомендации. Попробуйте ещё раз.")
    
    st.sidebar.markdown("---")
    st.sidebar.info(f"**Текущий пользователь:** {selected_label}")
    
else:
    st.error("База данных пуста или недоступна. Запустите генератор данных.")

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <small>Рекомендательная система на основе SVD</small>
</div>
""", unsafe_allow_html=True)