from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database import models
from services import auth
from states.admin_states import AdminSetup, AdminAuth
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
router = Router()

def is_admin(user_id: int, admin_data: dict) -> bool:
    return bool(admin_data and admin_data.get('telegram_user_id') == user_id)

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    admin = await models.get_admin()
    if admin:
        if admin['telegram_user_id'] == message.from_user.id:
            await state.set_state(AdminAuth.waiting_for_password)
            await message.answer("Введите пароль администратора для авторизации:")
        else:
            await message.answer("Администратор уже создан.")
    else:
        await state.set_state(AdminSetup.waiting_for_name)
        await message.answer("Инициализация администратора.\nВведите имя администратора:")

@router.message(AdminSetup.waiting_for_name)
async def admin_setup_name(message: Message, state: FSMContext):
    await state.update_data(admin_name=message.text)
    await state.set_state(AdminSetup.waiting_for_password)
    await message.answer("Введите пароль для администратора:")

@router.message(AdminSetup.waiting_for_password)
async def admin_setup_pw(message: Message, state: FSMContext):
    data = await state.get_data()
    name = data['admin_name']
    password = message.text
    hashed_pw = auth.hash_password(password)
    
    success = await models.create_admin(message.from_user.id, name, hashed_pw)
    if success:
        await state.update_data(is_admin_auth=True)
        await message.answer("Администратор успешно создан и авторизован!\nДоступные команды: /users")
    else:
        await message.answer("Ошибка при создании администратора.")
    await state.set_state(None)

@router.message(AdminAuth.waiting_for_password)
async def admin_login_pw(message: Message, state: FSMContext):
    admin = await models.get_admin()
    if admin and auth.verify_password(message.text, admin['password_hash']):
        await state.update_data(is_admin_auth=True)
        await message.answer("Успешная авторизация.\nДоступные команды: /users")
        await state.set_state(None)
    else:
        await message.answer("Неверный пароль.")
        await state.set_state(None)

@router.message(Command("users"))
async def cmd_users(message: Message, state: FSMContext):
    admin = await models.get_admin()
    if not is_admin(message.from_user.id, admin):
        return
    data = await state.get_data()
    if not data.get("is_admin_auth"):
        await message.answer("Сначала авторизуйтесь. Введите /admin")
        return
    
    users = await models.get_all_users_with_schedule_status()
    if not users:
        await message.answer("Пользователей пока нет.")
        return
    from keyboards.admin_kb import get_users_page_keyboard
    kb = get_users_page_keyboard(users, 0)
    await message.answer("Список пользователей:", reply_markup=kb)

from keyboards.admin_kb import get_users_page_keyboard, get_user_profile_keyboard

@router.callback_query(F.data.startswith("user_page_"))
async def callback_users_page(callback: CallbackQuery, state: FSMContext):
    admin = await models.get_admin()
    if not is_admin(callback.from_user.id, admin):
        return await callback.answer("У вас нет прав.", show_alert=True)
    
    page = int(callback.data.split("_")[2])
    users = await models.get_all_users_with_schedule_status()
    kb = get_users_page_keyboard(users, page)
    await callback.message.edit_reply_markup(reply_markup=kb)

@router.callback_query(F.data.startswith("user_select_"))
async def callback_user_select(callback: CallbackQuery, state: FSMContext):
    admin = await models.get_admin()
    if not is_admin(callback.from_user.id, admin):
        return await callback.answer("У вас нет прав.", show_alert=True)
        
    target_user_id = int(callback.data.split("_")[2])
    user = await models.get_user(target_user_id)
    if not user:
        return await callback.answer("Пользователь не найден.", show_alert=True)
        
    text = (
        f"👤 <b>Профиль пользователя</b>\n"
        f"Имя: {user['full_name'] or 'Нет'}\n"
        f"Юзернейм: @{user['username'] if user['username'] else 'Нет'}\n"
        f"ID: {user['user_id']}\n"
        f"Дата регистрации: {user['created_at']}"
    )
    kb = get_user_profile_keyboard(target_user_id)
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data == "back_users")
async def callback_back_users(callback: CallbackQuery, state: FSMContext):
    admin = await models.get_admin()
    if not is_admin(callback.from_user.id, admin):
        return await callback.answer("У вас нет прав.", show_alert=True)
        
    users = await models.get_all_users_with_schedule_status()
    kb = get_users_page_keyboard(users, 0)
    await callback.message.edit_text("Список пользователей:", reply_markup=kb)

@router.callback_query(F.data.startswith("edit_schedule_"))
async def callback_edit_schedule(callback: CallbackQuery, state: FSMContext):
    admin = await models.get_admin()
    if not is_admin(callback.from_user.id, admin):
        return await callback.answer("У вас нет прав.", show_alert=True)
        
    target_user_id = int(callback.data.split("_")[2])
    await state.update_data(target_user_id=target_user_id)
    
    existing_schedule = await models.get_user_schedule(target_user_id)
    old_time_text = ""
    if existing_schedule:
        old_time_text = f"\n\nТекущее время: <b>{existing_schedule['send_time']}</b>"
        await state.update_data(old_message=existing_schedule['message'])
    
    from states.admin_states import EditUserSchedule
    await state.set_state(EditUserSchedule.waiting_for_time)
    await callback.message.answer(f"Во сколько каждый день отправлять сообщение?\nУкажите время в формате HH:MM (например, 14:30):{old_time_text}", parse_mode="HTML")
    await callback.answer()

from states.admin_states import EditUserSchedule

@router.message(EditUserSchedule.waiting_for_time)
async def schedule_daily_time(message: Message, state: FSMContext):
    time_str = message.text.strip()
    try:
        hh, mm = map(int, time_str.split(':'))
        if not (0 <= hh <= 23) or not (0 <= mm <= 59):
            raise ValueError()
        await state.update_data(schedule_time=time_str)
        await state.set_state(EditUserSchedule.waiting_for_message)
        
        data = await state.get_data()
        old_message_text = ""
        if 'old_message' in data:
            old_message_text = f"\n\nТекущее сообщение:\n<i>{data['old_message']}</i>"
            
        await message.answer(f"Отлично. Теперь введите текст сообщения для ежедневной рассылки:{old_message_text}", parse_mode="HTML")
    except ValueError:
        await message.answer("Неверный формат времени. Пожалуйста, введите HH:MM (например, 14:30)")

@router.message(EditUserSchedule.waiting_for_message)
async def schedule_daily_message(message: Message, state: FSMContext, sched):
    data = await state.get_data()
    target_user_id = data['target_user_id']
    time_str = data['schedule_time']
    msg_text = message.text

    await models.add_or_update_daily_schedule(target_user_id, msg_text, time_str)
    
    from scheduler.tasks import schedule_daily_notification
    hh, mm = map(int, time_str.split(':'))
    schedule_daily_notification(sched, message.bot, target_user_id, msg_text, hh, mm)
    
    await message.answer("✅ Ежедневная рассылка успешно настроена!")
    await state.set_state(None)


