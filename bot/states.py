from aiogram.fsm.state import State, StatesGroup

class Form(StatesGroup):
    wait_consent = State()
    wait_fio = State()
    wait_voice_name = State()
    wait_child_age = State()
    wait_child_ach = State()
    wait_photo = State()