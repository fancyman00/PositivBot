from aiogram.fsm.state import StatesGroup, State

class AdminStates(StatesGroup):
    ADD_COMPANY_KEY = State()
    DELETE_COMPANY_KEY = State()
    SEND_MESSAGE = State()
    ADD_LOGO_START = State()
    ADD_LOGO_NAME = State()
    ADD_DOC_START = State()
    ADD_DOC_NAME = State()
    ADD_PROXY = State()
    SET_PRIVACY_URL = State()
    REMOVE_PROXY = State()