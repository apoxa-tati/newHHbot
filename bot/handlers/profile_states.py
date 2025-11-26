from aiogram.fsm.state import State, StatesGroup


class ProfileStates(StatesGroup):
    """
    FSM состояния для создания профиля пользователя
    """
    waiting_for_position = State()  # Ожидание ввода желаемой должности
    waiting_for_experience = State()  # Ожидание ввода опыта работы
    waiting_for_skills = State()  # Ожидание ввода навыков
    waiting_for_level = State()  # Ожидание ввода уровня (junior, middle, senior)
    waiting_for_education = State()  # Ожидание ввода образования