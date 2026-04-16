from aiogram.fsm.state import State, StatesGroup

class AdminSetup(StatesGroup):
    waiting_for_name = State()
    waiting_for_password = State()

class AdminAuth(StatesGroup):
    waiting_for_password = State()

class EditUserSchedule(StatesGroup):
    waiting_for_time = State()
    waiting_for_message = State()
