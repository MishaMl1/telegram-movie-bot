# keyboards.py
# Клавиатуры (кнопки) для бота

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


# === КЛАВИАТУРЫ ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ===

def main_menu_kb():
    """Главное меню после /start"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="🎬 Смотреть фильмы", callback_data="show_categories"))
    return kb.as_markup()


def categories_kb(categories: list):
    """Список категорий"""
    kb = InlineKeyboardBuilder()
    for cat_id, cat_name in categories:
        kb.add(InlineKeyboardButton(text=cat_name, callback_data=f"category_{cat_id}"))
    kb.adjust(2)  # По 2 кнопки в ряд
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return kb.as_markup()


def movies_kb(movies: list, category_id: int):
    """Список фильмов в категории"""
    kb = InlineKeyboardBuilder()
    for movie_id, title, link, photo_id in movies:
        kb.add(InlineKeyboardButton(text=f"🎥 {title}", callback_data=f"movie_{movie_id}"))
    kb.adjust(1)  # По 1 кнопке в ряд
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="show_categories"))
    return kb.as_markup()


def movie_detail_kb(movie_id: int, category_id: int, link: str):
    """Кнопки под карточкой фильма"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="▶️ Смотреть", url=link))
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data=f"category_{category_id}"))
    return kb.as_markup()


# === КЛАВИАТУРЫ ДЛЯ АДМИНА ===

def admin_menu_kb(is_owner: bool = False):
    """Админ-панель"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="📁 Категории", callback_data="admin_categories"))
    kb.add(InlineKeyboardButton(text="🎬 Фильмы", callback_data="admin_movies"))
    if is_owner:
        kb.add(InlineKeyboardButton(text="👥 Администраторы", callback_data="admin_admins"))
    kb.adjust(2)
    return kb.as_markup()


def admin_admins_kb(admins: list, owner_id: int):
    """Управление администраторами"""
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Добавить админа", callback_data="add_admin"))
    for user_id, username in admins:
        display = f"@{username}" if username else f"ID: {user_id}"
        kb.row(
            InlineKeyboardButton(text=display, callback_data=f"admin_info_{user_id}"),
            InlineKeyboardButton(text="❌", callback_data=f"del_admin_{user_id}")
        )
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel"))
    return kb.as_markup()


def admin_categories_kb(categories: list):
    """Управление категориями"""
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Добавить категорию", callback_data="add_category"))
    for cat_id, cat_name in categories:
        kb.row(
            InlineKeyboardButton(text=cat_name, callback_data=f"admin_cat_{cat_id}"),
            InlineKeyboardButton(text="❌", callback_data=f"del_category_{cat_id}")
        )
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel"))
    return kb.as_markup()


def admin_movies_select_category_kb(categories: list):
    """Выбор категории для управления фильмами"""
    kb = InlineKeyboardBuilder()
    for cat_id, cat_name in categories:
        kb.add(InlineKeyboardButton(text=cat_name, callback_data=f"admin_movies_cat_{cat_id}"))
    kb.adjust(2)
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel"))
    return kb.as_markup()


def admin_movies_kb(movies: list, category_id: int):
    """Управление фильмами в категории"""
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Добавить фильм", callback_data=f"add_movie_{category_id}"))
    for movie_id, title, link, photo_id in movies:
        kb.row(
            InlineKeyboardButton(text=title, callback_data=f"admin_movie_{movie_id}"),
            InlineKeyboardButton(text="✏️", callback_data=f"edit_movie_{movie_id}"),
            InlineKeyboardButton(text="❌", callback_data=f"del_movie_{movie_id}")
        )
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_movies"))
    return kb.as_markup()


def cancel_kb():
    """Кнопка отмены"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))
    return kb.as_markup()


def confirm_delete_kb(item_type: str, item_id: int):
    """Подтверждение удаления"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_del_{item_type}_{item_id}"))
    kb.add(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))
    return kb.as_markup()


def edit_movie_kb(movie_id: int):
    """Меню редактирования фильма"""
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="📝 Название", callback_data=f"edit_title_{movie_id}"))
    kb.add(InlineKeyboardButton(text="🔗 Ссылка", callback_data=f"edit_link_{movie_id}"))
    kb.add(InlineKeyboardButton(text="🖼 Фото", callback_data=f"edit_photo_{movie_id}"))
    kb.adjust(3)
    kb.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin_movies"))
    return kb.as_markup()