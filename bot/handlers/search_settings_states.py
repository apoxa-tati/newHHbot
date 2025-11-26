from aiogram.fsm.state import State, StatesGroup


class SearchSettingsStates(StatesGroup):
    """
    FSM состояния для настройки фильтров поиска вакансий
    """
    waiting_for_position = State()  # Ожидание ввода должности
    waiting_for_city = State()  # Ожидание ввода города
    waiting_for_min_salary = State()  # Ожидание ввода минимальной зарплаты
    waiting_for_metro_stations = State()  # Ожидание ввода станций метро
    waiting_for_vacancy_freshness = State()  # Ожидание ввода "свежести" вакансий
    waiting_for_employment_type = State()  # Ожидание ввода типа занятости
    waiting_for_experience = State()  # Ожидание ввода опыта работы
    waiting_for_company_settings = State()  # Ожидание настройки компании
    waiting_for_llm_base_url = State()  # Ожидание ввода Base URL для LLM
    waiting_for_llm_api_key = State()  # Ожидание ввода API ключа для LLM
    waiting_for_llm_model = State()  # Ожидание ввода названия модели для LLM