# database.py
# Работа с базой данных SQLite

import aiosqlite
import os

DB_NAME = "movies.db"


async def init_db():
    """Создание базы данных и таблиц при первом запуске"""
    async with aiosqlite.connect(DB_NAME) as db:
        # Таблица категорий
        await db.execute("""
                         CREATE TABLE IF NOT EXISTS categories
                         (
                             id
                             INTEGER
                             PRIMARY
                             KEY
                             AUTOINCREMENT,
                             name
                             TEXT
                             NOT
                             NULL
                             UNIQUE
                         )
                         """)

        # Таблица фильмов
        await db.execute("""
                         CREATE TABLE IF NOT EXISTS movies
                         (
                             id
                             INTEGER
                             PRIMARY
                             KEY
                             AUTOINCREMENT,
                             title
                             TEXT
                             NOT
                             NULL,
                             category_id
                             INTEGER
                             NOT
                             NULL,
                             link
                             TEXT
                             NOT
                             NULL,
                             photo_id
                             TEXT,
                             FOREIGN
                             KEY
                         (
                             category_id
                         ) REFERENCES categories
                         (
                             id
                         ) ON DELETE CASCADE
                             )
                         """)

        # Таблица администраторов
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()


# === АДМИНИСТРАТОРЫ ===

async def add_admin(user_id: int, username: str = None):
    """Добавить администратора"""
    try:
        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute(
                "INSERT INTO admins (user_id, username) VALUES (?, ?)",
                (user_id, username)
            )
            await db.commit()
        return True
    except aiosqlite.IntegrityError:
        return False  # Админ уже существует


async def remove_admin(user_id: int):
    """Удалить администратора"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        await db.commit()


async def get_all_admins():
    """Получить всех администраторов"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT user_id, username FROM admins ORDER BY added_at")
        return await cursor.fetchall()


async def is_admin(user_id: int) -> bool:
    """Проверить, является ли пользователь администратором"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
        return await cursor.fetchone() is not None


# === КАТЕГОРИИ ===

async def add_category(name: str):
    """Добавить новую категорию"""
    try:
        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            await db.commit()
        return True
    except aiosqlite.IntegrityError:
        return False  # Категория уже существует


async def get_all_categories():
    """Получить все категории"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT id, name FROM categories ORDER BY name")
        return await cursor.fetchall()


async def delete_category(category_id: int):
    """Удалить категорию и все её фильмы"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        await db.commit()


async def get_category_name(category_id: int):
    """Получить название категории по ID"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT name FROM categories WHERE id = ?", (category_id,))
        result = await cursor.fetchone()
        return result[0] if result else None


# === ФИЛЬМЫ ===

async def add_movie(title: str, category_id: int, link: str, photo_id: str = None):
    """Добавить новый фильм"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO movies (title, category_id, link, photo_id) VALUES (?, ?, ?, ?)",
            (title, category_id, link, photo_id)
        )
        await db.commit()


async def get_movies_by_category(category_id: int):
    """Получить все фильмы в категории"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT id, title, link, photo_id FROM movies WHERE category_id = ? ORDER BY title",
            (category_id,)
        )
        return await cursor.fetchall()


async def get_movie(movie_id: int):
    """Получить информацию о фильме"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT id, title, link, photo_id, category_id FROM movies WHERE id = ?",
            (movie_id,)
        )
        return await cursor.fetchone()


async def delete_movie(movie_id: int):
    """Удалить фильм"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        await db.commit()


async def update_movie(movie_id: int, title: str = None, link: str = None, photo_id: str = None):
    """Редактировать фильм"""
    async with aiosqlite.connect(DB_NAME) as db:
        if title:
            await db.execute("UPDATE movies SET title = ? WHERE id = ?", (title, movie_id))
        if link:
            await db.execute("UPDATE movies SET link = ? WHERE id = ?", (link, movie_id))
        if photo_id:
            await db.execute("UPDATE movies SET photo_id = ? WHERE id = ?", (photo_id, movie_id))
        await db.commit()