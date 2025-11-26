from aiogram.fsm.state import State, StatesGroup


class ProfileStates(StatesGroup):
    """
    FSM состояния для создания профиля пользователя
    """
    waiting_for_position = State()  # Ожидание ввода желаемой должности
    waiting_for_city = State()  # Ожидание ввода города
    waiting_for_min_salary = State()  # Ожидание ввода минимальной зарплаты
    waiting_for_remote_work = State()  # Ожидание выбора удалённости работы
    waiting_for_vacancy_freshness = State()  # Ожидание ввода "свежести" вакансий
    waiting_for_employment_type = State()  # Ожидание выбора типа занятости
    waiting_for_experience = State()  # Ожидание ввода опыта работы
    waiting_for_company_preferences = State()  # Ожидание выбора предпочтений компании
    waiting_for_company_size = State()  # Ожидание выбора размера компании
    waiting_for_skills = State()  # Ожидание ввода навыков
    waiting_for_level = State()  # Ожидание ввода уровня (junior, middle, senior)
    waiting_for_education = State()  # Ожидание ввода образования