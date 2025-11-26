from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, BigInteger, Numeric
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func


Base = declarative_base()


class User(Base):
    """
    Модель пользователя
    """
    __tablename__ = "users"

    # Первичный ключ
    id = Column(Integer, primary_key=True, index=True)
    # ID пользователя в Telegram
    tg_user_id = Column(BigInteger, unique=True, index=True, nullable=False)
    # Имя пользователя в Telegram
    username = Column(String, nullable=True)
    # Имя пользователя
    first_name = Column(String, nullable=True)
    # Фамилия пользователя
    last_name = Column(String, nullable=True)
    # Код языка
    language_code = Column(String, nullable=True)
    # Город пользователя
    city = Column(String, nullable=True)
    # ID зоны HH.ru для этого города
    hh_area_id = Column(Integer, nullable=True)
    # Активен ли пользователь
    is_active = Column(Integer, default=1)  # Используем Integer вместо Boolean для совместимости
    # Дата создания
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Дата обновления
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    # Предпочтения - словарь JSON для дополнительных настроек
    preferences = Column(JSON, nullable=True)
    # Должность, которую ищет пользователь
    desired_position = Column(String, nullable=True)
    # Опыт работы (в годах)
    experience_years = Column(Integer, nullable=True)
    # Навыки
    skills = Column(JSON, nullable=True)  # Список навыков
    # Уровень (junior, middle, senior и т.д.)
    level = Column(String, nullable=True)
    # Образование
    education = Column(String, nullable=True)
    # Профиль заполнен
    profile_complete = Column(Integer, default=0)  # Используем Integer вместо Boolean для совместимости
    # Настройки поиска - JSON поле для хранения всех настроек
    search_settings = Column(JSON, nullable=True)
    # Настройки LLM для генерации документов
    llm_settings = Column(JSON, nullable=True)
    # Подписка на ежедневную рассылку
    daily_subscription = Column(Integer, default=1)  # Используем Integer вместо Boolean для совместимости
    # Путь к загруженному резюме пользователя
    resume_path = Column(String, nullable=True)
    # Имя файла резюме
    resume_filename = Column(String, nullable=True)
    # MIME-тип резюме
    resume_mime_type = Column(String, nullable=True)
    # Размер файла резюме
    resume_file_size = Column(Integer, nullable=True)
    # Минимальная зарплата
    min_salary = Column(Integer, nullable=True)
    # Удаленность работы (станции метро, если применимо)
    remote_work = Column(Integer, default=0)  # Используем Integer вместо Boolean для совместимости
    # Только прямые работодатели
    direct_employers_only = Column(Integer, default=0)  # Используем Integer вместо Boolean для совместимости
    # Размер компании (1 - маленькая, 2 - средняя, 3 - крупная)
    company_size = Column(Integer, nullable=True)
    # Только ТОП-компании
    top_companies_only = Column(Integer, default=0)  # Используем Integer вместо Boolean для совместимости
    # Тип занятости (1 - полная, 2 - частичная, 3 - удаленная)
    employment_type = Column(Integer, nullable=True)
    # Свежесть вакансий (в днях)
    vacancy_freshness_days = Column(Integer, default=3)  # По умолчанию последние 3 дня
    # Станции метро (если применимо)
    metro_stations = Column(JSON, nullable=True)  # Список станций метро


class SearchQuery(Base):
    """
    Модель поискового запроса
    """
    __tablename__ = "search_queries"

    # Первичный ключ
    id = Column(Integer, primary_key=True, index=True)
    # Связь с пользователем
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # Текст запроса
    query_text = Column(String, nullable=False)
    # Параметры поиска - словарь JSON
    search_params = Column(JSON, nullable=True)
    # Дата создания
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Количество результатов
    results_count = Column(Integer, nullable=True)


class Vacancy(Base):
    """
    Модель вакансии
    """
    __tablename__ = "vacancies"

    # Первичный ключ
    id = Column(Integer, primary_key=True, index=True)
    # ID вакансии на HH.ru
    hh_vacancy_id = Column(String, unique=True, index=True, nullable=False)
    # Название должности
    title = Column(String, nullable=False)
    # Компания
    company = Column(String, nullable=True)
    # Город
    city = Column(String, nullable=True)
    # Зарплата от
    salary_from = Column(Numeric, nullable=True)
    # Зарплата до
    salary_to = Column(Numeric, nullable=True)
    # URL вакансии
    url = Column(String, nullable=True)
    # Полные данные JSON от HH API
    raw_data = Column(JSON, nullable=True)
    # Дата создания
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UserSearchResult(Base):
    """
    Модель результата поиска пользователя
    """
    __tablename__ = "user_search_results"

    # Первичный ключ
    id = Column(Integer, primary_key=True, index=True)
    # ID пользователя
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # ID поискового запроса
    search_query_id = Column(Integer, ForeignKey("search_queries.id"), nullable=False)
    # ID вакансии
    vacancy_id = Column(Integer, ForeignKey("vacancies.id"), nullable=False)
    # Позиция в выдаче (для сортировки/пагинации)
    position = Column(Integer, nullable=False)
    # Нажал ли пользователь
    clicked = Column(Integer, default=0)  # Используем Integer вместо Boolean для совместимости
    # Дата создания
    created_at = Column(DateTime(timezone=True), server_default=func.now())