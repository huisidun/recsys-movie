CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    age INTEGER,
    gender CHAR(1),
    country VARCHAR(10),
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- фильмы 
CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    genres VARCHAR(255),
    release_year INTEGER,
    duration_min INTEGER,
    poster_url TEXT,  -- ссылка на постер из TMDB
    overview TEXT,    --  описание фильма из TMDB
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- оценки, просмотры
CREATE TABLE IF NOT EXISTS interactions (
    interaction_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    rating FLOAT NOT NULL CHECK (rating >= 0.5 AND rating <= 5.0),
    watched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, item_id),  -- Один пользователь может оценить фильм только один раз
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE
);

   -- таблица для списка "хочу посмотреть"
   CREATE TABLE IF NOT EXISTS watchlist (
       user_id INTEGER NOT NULL,
       item_id INTEGER NOT NULL,
       added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       PRIMARY KEY (user_id, item_id),
       FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
       FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE
   );

CREATE INDEX IF NOT EXISTS idx_interactions_user_id ON interactions(user_id);
CREATE INDEX IF NOT EXISTS idx_interactions_item_id ON interactions(item_id);
CREATE INDEX IF NOT EXISTS idx_items_genres ON items(genres);
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_ci
    ON users (LOWER(TRIM(username)));