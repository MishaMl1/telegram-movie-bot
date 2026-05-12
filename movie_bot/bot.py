#Главный файл бота
import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import Message
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN, ADMIN_ID, SPAM_LIMIT, SPAM_TIME
import database as db
from handlers import router
#Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
#===АНТИСПАМ===
class AntiSpam:
    def __init__(self, limit: int, period: int):
        self.limit = limit  # Максимум сообщений
        self.period = period  # За сколько секунд
        self.users = defaultdict(list)  # user_id: [timestamps]

    def is_spam(self, user_id: int) -> bool:
        if user_id == ADMIN_ID:
            return False  # Админ не ограничен

        now = datetime.now()
        cutoff = now - timedelta(seconds=self.period)

        # Удаляем старые записи
        self.users[user_id] = [t for t in self.users[user_id] if t > cutoff]
        # Проверяем лимит
        if len(self.users[user_id]) >= self.limit:
            return True

        # Добавляем новую запись
        self.users[user_id].append(now)
        return False

    def cleanup(self):
        """Очистка старых данных для предотвращения утечек памяти"""
        now = datetime.now()
        cutoff = now - timedelta(seconds=self.period * 2)
        users_to_remove = []

        for user_id, timestamps in self.users.items():
            if not timestamps or timestamps[-1] < cutoff:
                users_to_remove.append(user_id)

        for user_id in users_to_remove:
            del self.users[user_id]


anti_spam = AntiSpam(SPAM_LIMIT, SPAM_TIME)


# === MIDDLEWARE ДЛЯ АНТИСПАМА ===

async def anti_spam_middleware(handler, event: Message, data: dict):
    if hasattr(event, 'from_user') and event.from_user:
        if anti_spam.is_spam(event.from_user.id):
            # Игнорируем спамера
            return
    return await handler(event, data)


# === ПЕРИОДИЧЕСКАЯ ОЧИСТКА ПАМЯТИ ===

async def cleanup_task():
    """Периодическая очистка для предотвращения утечек памяти"""
    while True:
        await asyncio.sleep(3600)  # Каждый час
        anti_spam.cleanup()
        logger.info("Выполнена очистка памяти антиспама")


# === ЗАПУСК БОТА ===

async def main():
    # Инициализация базы данных
    await db.init_db()
    logger.info("База данных инициализирована")

    # Создание бота и диспетчера
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Подключаем антиспам middleware
    dp.message.middleware(anti_spam_middleware)

    # Подключаем роутер с обработчиками
    dp.include_router(router)

    # Запускаем задачу очистки памяти
    asyncio.create_task(cleanup_task())

    # Уведомляем админа о запуске
    try:
        await bot.send_message(ADMIN_ID, "🟢 Бот запущен!")
    except Exception:
        pass

    logger.info("Бот запущен")

    # Запуск polling
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())