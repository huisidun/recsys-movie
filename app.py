# Streamlit приложение для демонстрации рекомендательной системы

import streamlit as st
import requests
import pandas as pd
from sqlalchemy import create_engine

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

st.title("Персональные рекомендации фильмов")
st.markdown("Выберите пользователя и получите рекомендации")

@st.cache_resource
def get_db_engine():
    return create_engine("postgresql://postgres:postgres@localhost:5433/recsys")

@st.cache_data
def get_users_list():
    engine = get_db_engine()
    return pd.read_sql("SELECT user_id, username, age, country FROM users ORDER BY user_id", engine)

def get_recommendations(user_id, top_k=10):
    api_url = "http://127.0.0.1:8000/recommend"
    payload = {"user_id": user_id, "top_k": top_k}
    
    try:
        response = requests.post(api_url, json=payload, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Ошибка API: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Ошибка: {e}")
        return None

st.sidebar.header("Настройки")
users_df = get_users_list()

if not users_df.empty:
    user_options = {}
    for _, row in users_df.iterrows():
        label = f"Пользователь {row['user_id']} ({row['age']} лет, {row['country']})"
        user_options[label] = row['user_id']
    
    selected_label = st.sidebar.selectbox("Выберите пользователя:", options=list(user_options.keys()), index=0)
    selected_user_id = user_options[selected_label]
    
    top_k = st.sidebar.slider("Количество рекомендаций:", min_value=3, max_value=20, value=10)
    
    if st.sidebar.button("Получить рекомендации", type="primary"):
        with st.spinner("Загрузка..."):
            recommendations = get_recommendations(selected_user_id, top_k)
        
        if recommendations and 'recommendations' in recommendations:
            st.success(f"Найдено {len(recommendations['recommendations'])} рекомендаций!")
            
            engine = get_db_engine()
            
            for i, movie in enumerate(recommendations['recommendations']):
                poster_query = f"SELECT poster_url, overview FROM items WHERE item_id = {movie['item_id']}"
                poster_df = pd.read_sql(poster_query, engine)
                
                poster_url = None
                overview = ""
                
                if not poster_df.empty:
                    poster_url = poster_df.iloc[0]['poster_url']
                    overview = poster_df.iloc[0]['overview'] or ""
                
                col1, col2, col3 = st.columns([1, 3, 1])
                
                with col1:
                    if poster_url:
                        st.image(poster_url, width=150)
                    else:
                        st.image("https://via.placeholder.com/150x225/4CAF50/FFFFFF?text=No+Poster", width=150)
                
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
    
    st.sidebar.markdown("---")
    st.sidebar.info(f"**Текущий пользователь:** {selected_label}")
else:
    st.error("База данных пуста.")