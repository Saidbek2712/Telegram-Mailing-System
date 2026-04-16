from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

USERS_PER_PAGE = 20

def get_users_page_keyboard(users: list[dict], page: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    start_idx = page * USERS_PER_PAGE
    end_idx = start_idx + USERS_PER_PAGE
    page_users = users[start_idx:end_idx]
    
    for u in page_users:
        name = u.get('full_name') or u.get('username') or f"User {u['user_id']}"
        if u.get('has_schedule'):
            name += " ✅"
        builder.button(text=name, callback_data=f"user_select_{u['user_id']}")
        
    builder.adjust(1)
    
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"user_page_{page-1}"))
    if end_idx < len(users):
        nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"user_page_{page+1}"))
        
    if nav_buttons:
        builder.row(*nav_buttons)
        
    return builder.as_markup()

def get_user_profile_keyboard(user_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Назад к списку", callback_data="back_users")
    builder.button(text="✏️ Редактировать", callback_data=f"edit_schedule_{user_id}")
    builder.adjust(1, 1)
    return builder.as_markup()
