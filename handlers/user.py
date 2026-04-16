from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from database import models
import logging

logger = logging.getLogger(__name__)

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name
    
    success = await models.create_user(user_id, username, full_name)
    if success:
        await message.answer("Добро пожаловать! Вы зарегистрированы в системе.")
        logger.info(f"New user registered: {user_id}")
    else:
        await message.answer("С возвращением!")
