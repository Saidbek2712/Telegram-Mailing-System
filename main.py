import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import config
from database import db
from handlers import user, admin
from scheduler import tasks

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    if config.BOT_TOKEN == "PUT_YOUR_TOKEN_HERE":
        logger.error("Please set BOT_TOKEN in config.py or env")
        return
        
    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    sched = tasks.setup_scheduler()
    
    async def on_startup_wrapped(bot: Bot):
        await db.init_db(config.DB_PATH)
        sched.start()
        await tasks.load_pending_notifications(sched, bot)
        await tasks.load_daily_schedules(sched, bot)
        logger.info("Bot started and scheduler initialized.")
        
    async def on_shutdown_wrapped(bot: Bot):
        sched.shutdown()
        logger.info("Bot stopped.")
        
    dp.startup.register(on_startup_wrapped)
    dp.shutdown.register(on_shutdown_wrapped)
    
    # Routers inclusion
    dp.include_router(user.router)
    dp.include_router(admin.router)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, sched=sched)

if __name__ == "__main__":
    asyncio.run(main())
