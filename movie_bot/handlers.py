# handlers.py
# Обработчики команд и callback-кнопок

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import ADMIN_ID
import database as db
import keyboards as kb

router = Router()


# === СОСТОЯНИЯ (для пошагового ввода данных) ===

class AddCategory(StatesGroup):
    name = State()


class AddMovie(StatesGroup):
    title = State()
    link = State()
    photo = State()


class EditMovie(StatesGroup):
    title = State()
    link = State()
    photo = State()


class AddAdmin(StatesGroup):
    user_id = State()


# === ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===

async def is_admin(user_id: int) -> bool:
    """Проверка, является ли пользователь админом"""
    if user_id == ADMIN_ID:
        return True
    return await db.is_admin(user_id)


def is_owner(user_id: int) -> bool:
    """Проверка, является ли пользователь главным админом"""
    return user_id == ADMIN_ID


# === КОМАНДЫ ДЛЯ ВСЕХ ПОЛЬЗОВАТЕЛЕЙ ===

WELCOME_TEXT = """🎬 <b>Добро пожаловать в KINOWORLD!</b>
<blockquote><i>Твоя личная кинотека с лучшими фильмами со всего мира!</i> 🌍✨</blockquote>

<blockquote>🎭 <b>Что здесь есть:</b></blockquote>
<blockquote>• Удобные категории для быстрого поиска</blockquote>
<blockquote>• Актуальные новинки и проверенная классика</blockquote>
<blockquote>• Прямые ссылки для комфортного просмотра</blockquote>

<blockquote>🎯 <b>Как пользоваться:</b></blockquote>
<blockquote>1️⃣ Выбери категорию из списка ниже</blockquote>
<blockquote>2️⃣ Найди фильм, который хочешь посмотреть</blockquote>
<blockquote>3️⃣ Переходи по ссылке и наслаждайся просмотром!</blockquote>
<blockquote>📌 Бот обновляется ежедневно — каждый день новые фильмы и актуальные ссылки.</blockquote>

<blockquote>👇 <b>Выбери категорию и погрузись в мир кино!</b></blockquote>"""


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    categories = await db.get_all_categories()
    if categories:
        await message.answer(WELCOME_TEXT, reply_markup=kb.categories_kb(categories))
    else:
        await message.answer(WELCOME_TEXT, reply_markup=kb.main_menu_kb())


@router.message(Command("myid"))
async def cmd_myid(message: Message):
    """Команда для получения своего ID"""
    await message.answer(
        f"🆔 Твой ID: <code>{message.from_user.id}</code>\n\n"
        "Скопируй и отправь админу для получения доступа.",
        parse_mode="HTML"
    )


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery):
    categories = await db.get_all_categories()
    if categories:
        await callback.message.edit_text(WELCOME_TEXT, reply_markup=kb.categories_kb(categories))
    else:
        await callback.message.edit_text(WELCOME_TEXT, reply_markup=kb.main_menu_kb())


@router.callback_query(F.data == "show_categories")
async def show_categories(callback: CallbackQuery):
    categories = await db.get_all_categories()
    if not categories:
        await callback.answer("Пока нет категорий", show_alert=True)
        return

    text = "📁 Выбери категорию:"
    markup = kb.categories_kb(categories)

    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=markup)
    else:
        await callback.message.edit_text(text, reply_markup=markup)


@router.callback_query(F.data.startswith("category_"))
async def show_movies(callback: CallbackQuery):
    category_id = int(callback.data.split("_")[1])
    category_name = await db.get_category_name(category_id)
    movies = await db.get_movies_by_category(category_id)

    if not movies:
        await callback.answer("В этой категории пока нет фильмов", show_alert=True)
        return

    text = f"🎬 Фильмы в категории «{category_name}»:"
    markup = kb.movies_kb(movies, category_id)

    # Если сообщение с фото — удаляем и отправляем новое
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=markup)
    else:
        await callback.message.edit_text(text, reply_markup=markup)


@router.callback_query(F.data.startswith("movie_"))
async def show_movie_detail(callback: CallbackQuery):
    movie_id = int(callback.data.split("_")[1])
    movie = await db.get_movie(movie_id)

    if not movie:
        await callback.answer("Фильм не найден", show_alert=True)
        return

    movie_id, title, link, photo_id, category_id = movie

    # Если есть фото — отправляем фото с подписью
    if photo_id:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=photo_id,
            caption=f"🎬 <b>{title}</b>",
            reply_markup=kb.movie_detail_kb(movie_id, category_id, link),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            f"🎬 <b>{title}</b>",
            reply_markup=kb.movie_detail_kb(movie_id, category_id, link),
            parse_mode="HTML"
        )


# === АДМИН-ПАНЕЛЬ ===

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа")
        return
    await state.clear()
    await message.answer(
        "🔐 Админ-панель:",
        reply_markup=kb.admin_menu_kb(is_owner(message.from_user.id))
    )


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        "🔐 Админ-панель:",
        reply_markup=kb.admin_menu_kb(is_owner(callback.from_user.id))
    )


@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if await is_admin(callback.from_user.id):
        await callback.message.edit_text(
            "🔐 Админ-панель:",
            reply_markup=kb.admin_menu_kb(is_owner(callback.from_user.id))
        )
    else:
        categories = await db.get_all_categories()
        if categories:
            await callback.message.edit_text(WELCOME_TEXT, reply_markup=kb.categories_kb(categories))
        else:
            await callback.message.edit_text(WELCOME_TEXT, reply_markup=kb.main_menu_kb())


# === УПРАВЛЕНИЕ КАТЕГОРИЯМИ ===

@router.callback_query(F.data == "admin_categories")
async def admin_categories(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    categories = await db.get_all_categories()
    await callback.message.edit_text(
        "📁 Управление категориями:",
        reply_markup=kb.admin_categories_kb(categories)
    )


@router.callback_query(F.data == "add_category")
async def add_category_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    await state.set_state(AddCategory.name)
    await callback.message.edit_text(
        "📝 Введите название новой категории:",
        reply_markup=kb.cancel_kb()
    )


@router.message(AddCategory.name)
async def add_category_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    name = message.text.strip()
    success = await db.add_category(name)

    if success:
        await message.answer(f"✅ Категория «{name}» добавлена!")
    else:
        await message.answer(f"❌ Категория «{name}» уже существует")

    await state.clear()
    categories = await db.get_all_categories()
    await message.answer("📁 Управление категориями:", reply_markup=kb.admin_categories_kb(categories))


@router.callback_query(F.data.startswith("del_category_"))
async def delete_category_confirm(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    category_id = int(callback.data.split("_")[2])
    category_name = await db.get_category_name(category_id)
    await callback.message.edit_text(
        f"❓ Удалить категорию «{category_name}» и все её фильмы?",
        reply_markup=kb.confirm_delete_kb("cat", category_id)
    )


@router.callback_query(F.data.startswith("confirm_del_cat_"))
async def delete_category_finish(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    category_id = int(callback.data.split("_")[3])
    await db.delete_category(category_id)
    await callback.answer("✅ Категория удалена")
    categories = await db.get_all_categories()
    await callback.message.edit_text(
        "📁 Управление категориями:",
        reply_markup=kb.admin_categories_kb(categories)
    )


# === УПРАВЛЕНИЕ ФИЛЬМАМИ ===

@router.callback_query(F.data == "admin_movies")
async def admin_movies(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    categories = await db.get_all_categories()
    if not categories:
        await callback.answer("Сначала создайте категорию", show_alert=True)
        return
    await callback.message.edit_text(
        "📁 Выберите категорию для управления фильмами:",
        reply_markup=kb.admin_movies_select_category_kb(categories)
    )


@router.callback_query(F.data.startswith("admin_movies_cat_"))
async def admin_movies_in_category(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    category_id = int(callback.data.split("_")[3])
    category_name = await db.get_category_name(category_id)
    movies = await db.get_movies_by_category(category_id)
    await callback.message.edit_text(
        f"🎬 Фильмы в категории «{category_name}»:",
        reply_markup=kb.admin_movies_kb(movies, category_id)
    )


# === ДОБАВЛЕНИЕ ФИЛЬМА ===

@router.callback_query(F.data.startswith("add_movie_"))
async def add_movie_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    category_id = int(callback.data.split("_")[2])
    await state.update_data(category_id=category_id)
    await state.set_state(AddMovie.title)
    await callback.message.edit_text(
        "📝 Введите название фильма:",
        reply_markup=kb.cancel_kb()
    )


@router.message(AddMovie.title)
async def add_movie_title(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(title=message.text.strip())
    await state.set_state(AddMovie.link)
    await message.answer("🔗 Отправьте ссылку на фильм:", reply_markup=kb.cancel_kb())


@router.message(AddMovie.link)
async def add_movie_link(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(link=message.text.strip())
    await state.set_state(AddMovie.photo)
    await message.answer(
        "🖼 Отправьте фото для фильма или напишите «пропустить»:",
        reply_markup=kb.cancel_kb()
    )


@router.message(AddMovie.photo, F.photo)
async def add_movie_photo(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    photo_id = message.photo[-1].file_id
    data = await state.get_data()
    await db.add_movie(data["title"], data["category_id"], data["link"], photo_id)
    await state.clear()
    await message.answer(f"✅ Фильм «{data['title']}» добавлен!")

    movies = await db.get_movies_by_category(data["category_id"])
    category_name = await db.get_category_name(data["category_id"])
    await message.answer(
        f"🎬 Фильмы в категории «{category_name}»:",
        reply_markup=kb.admin_movies_kb(movies, data["category_id"])
    )


@router.message(AddMovie.photo)
async def add_movie_skip_photo(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    await db.add_movie(data["title"], data["category_id"], data["link"])
    await state.clear()
    await message.answer(f"✅ Фильм «{data['title']}» добавлен!")

    movies = await db.get_movies_by_category(data["category_id"])
    category_name = await db.get_category_name(data["category_id"])
    await message.answer(
        f"🎬 Фильмы в категории «{category_name}»:",
        reply_markup=kb.admin_movies_kb(movies, data["category_id"])
    )


# === УДАЛЕНИЕ ФИЛЬМА ===

@router.callback_query(F.data.startswith("del_movie_"))
async def delete_movie_confirm(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[2])
    movie = await db.get_movie(movie_id)
    if movie:
        await callback.message.edit_text(
            f"❓ Удалить фильм «{movie[1]}»?",
            reply_markup=kb.confirm_delete_kb("movie", movie_id)
        )


@router.callback_query(F.data.startswith("confirm_del_movie_"))
async def delete_movie_finish(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[3])
    movie = await db.get_movie(movie_id)
    if movie:
        category_id = movie[4]
        await db.delete_movie(movie_id)
        await callback.answer("✅ Фильм удалён")
        movies = await db.get_movies_by_category(category_id)
        category_name = await db.get_category_name(category_id)
        await callback.message.edit_text(
            f"🎬 Фильмы в категории «{category_name}»:",
            reply_markup=kb.admin_movies_kb(movies, category_id)
        )


# === РЕДАКТИРОВАНИЕ ФИЛЬМА ===

@router.callback_query(F.data.startswith("edit_movie_"))
async def edit_movie_menu(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[2])
    movie = await db.get_movie(movie_id)
    if movie:
        await callback.message.edit_text(
            f"✏️ Редактирование фильма «{movie[1]}»\n\n"
            f"Что изменить?",
            reply_markup=kb.edit_movie_kb(movie_id)
        )


@router.callback_query(F.data.startswith("edit_title_"))
async def edit_title_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[2])
    await state.update_data(movie_id=movie_id)
    await state.set_state(EditMovie.title)
    await callback.message.edit_text("📝 Введите новое название:", reply_markup=kb.cancel_kb())


@router.message(EditMovie.title)
async def edit_title_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    await db.update_movie(data["movie_id"], title=message.text.strip())
    await state.clear()
    await message.answer("✅ Название обновлено!")
    await message.answer(
        "🔐 Админ-панель:",
        reply_markup=kb.admin_menu_kb(is_owner(message.from_user.id))
    )


@router.callback_query(F.data.startswith("edit_link_"))
async def edit_link_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[2])
    await state.update_data(movie_id=movie_id)
    await state.set_state(EditMovie.link)
    await callback.message.edit_text("🔗 Отправьте новую ссылку:", reply_markup=kb.cancel_kb())


@router.message(EditMovie.link)
async def edit_link_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    await db.update_movie(data["movie_id"], link=message.text.strip())
    await state.clear()
    await message.answer("✅ Ссылка обновлена!")
    await message.answer(
        "🔐 Админ-панель:",
        reply_markup=kb.admin_menu_kb(is_owner(message.from_user.id))
    )


@router.callback_query(F.data.startswith("edit_photo_"))
async def edit_photo_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔ У вас нет доступа", show_alert=True)
        return
    movie_id = int(callback.data.split("_")[2])
    await state.update_data(movie_id=movie_id)
    await state.set_state(EditMovie.photo)
    await callback.message.edit_text("🖼 Отправьте новое фото:", reply_markup=kb.cancel_kb())


@router.message(EditMovie.photo, F.photo)
async def edit_photo_finish(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    data = await state.get_data()
    photo_id = message.photo[-1].file_id
    await db.update_movie(data["movie_id"], photo_id=photo_id)
    await state.clear()
    await message.answer("✅ Фото обновлено!")
    await message.answer(
        "🔐 Админ-панель:",
        reply_markup=kb.admin_menu_kb(is_owner(message.from_user.id))
    )


# === УПРАВЛЕНИЕ АДМИНИСТРАТОРАМИ ===

@router.callback_query(F.data == "admin_admins")
async def admin_admins(callback: CallbackQuery):
    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Только главный админ может управлять администраторами", show_alert=True)
        return
    admins = await db.get_all_admins()
    await callback.message.edit_text(
        "👥 Управление администраторами:",
        reply_markup=kb.admin_admins_kb(admins, ADMIN_ID)
    )


@router.callback_query(F.data == "add_admin")
async def add_admin_start(callback: CallbackQuery, state: FSMContext):
    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Только главный админ может добавлять администраторов", show_alert=True)
        return
    await state.set_state(AddAdmin.user_id)
    await callback.message.edit_text(
        "👤 Введите ID пользователя, которого хотите сделать админом:\n\n"
        "💡 Пользователь может узнать свой ID командой /myid (@userinfobot)",
        reply_markup=kb.cancel_kb()
    )


@router.message(AddAdmin.user_id)
async def add_admin_finish(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return

    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ ID должен быть числом. Попробуйте ещё раз:")
        return

    if user_id == ADMIN_ID:
        await message.answer("❌ Вы уже главный администратор!")
        await state.clear()
        admins = await db.get_all_admins()
        await message.answer(
            "👥 Управление администраторами:",
            reply_markup=kb.admin_admins_kb(admins, ADMIN_ID)
        )
        return

    success = await db.add_admin(user_id)
    if success:
        await message.answer(f"✅ Пользователь {user_id} добавлен как администратор!")
    else:
        await message.answer(f"❌ Пользователь {user_id} уже является администратором")

    await state.clear()
    admins = await db.get_all_admins()
    await message.answer(
        "👥 Управление администраторами:",
        reply_markup=kb.admin_admins_kb(admins, ADMIN_ID)
    )


@router.callback_query(F.data.startswith("del_admin_"))
async def delete_admin_confirm(callback: CallbackQuery):
    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Только главный админ может удалять администраторов", show_alert=True)
        return
    user_id = int(callback.data.split("_")[2])
    await callback.message.edit_text(
        f"❓ Удалить администратора с ID {user_id}?",
        reply_markup=kb.confirm_delete_kb("admin", user_id)
    )


@router.callback_query(F.data.startswith("confirm_del_admin_"))
async def delete_admin_finish(callback: CallbackQuery):
    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Только главный админ может удалять администраторов", show_alert=True)
        return
    user_id = int(callback.data.split("_")[3])
    await db.remove_admin(user_id)
    await callback.answer("✅ Администратор удалён")
    admins = await db.get_all_admins()
    await callback.message.edit_text(
        "👥 Управление администраторами:",
        reply_markup=kb.admin_admins_kb(admins, ADMIN_ID)
    )