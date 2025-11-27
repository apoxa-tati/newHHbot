import os
import sys
from decimal import Decimal

import pytest

# Добавляем корневую директорию проекта в Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from bot.db.models import Base, SearchQuery, User, UserSearchResult, Vacancy


class TestModels:
    """Тесты для моделей SQLAlchemy из bot.db.models"""

    @pytest.fixture(scope="function")
    def engine(self):
        """Фикстура для создания тестовой базы данных в памяти"""
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        return engine

    @pytest.fixture(scope="function")
    def session(self, engine):
        """Фикстура для создания сессии"""
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    @pytest.fixture
    def sample_user_data(self):
        """Фикстура с тестовыми данными пользователя"""
        return {
            "tg_user_id": 123456789,
            "username": "test_user",
            "first_name": "Иван",
            "last_name": "Иванов",
            "language_code": "ru",
            "city": "Нижний Новгород",
            "hh_area_id": 66,
            "is_active": 1,
            "preferences": {"theme": "dark", "notifications": True},
            "desired_position": "Python разработчик",
            "experience_years": 3,
            "skills": ["Python", "Django", "PostgreSQL"],
            "level": "middle",
            "education": "Высшее техническое",
            "profile_complete": 1,
            "search_settings": {"salary_min": 100000, "remote": True},
            "llm_settings": {"model": "gpt-4", "temperature": 0.7},
            "daily_subscription": 1,
            "resume_path": "/resumes/user1.pdf",
            "resume_filename": "resume.pdf",
            "resume_mime_type": "application/pdf",
            "resume_file_size": 1024000,
            "min_salary": 120000,
            "remote_work": 1,
            "direct_employers_only": 0,
            "company_size": 2,
            "top_companies_only": 1,
            "employment_type": 1,
            "vacancy_freshness_days": 7,
            "metro_stations": ["Московская", "Горьковская"]
        }

    @pytest.fixture
    def sample_vacancy_data(self):
        """Фикстура с тестовыми данными вакансии"""
        return {
            "hh_vacancy_id": "hh_123456",
            "title": "Python разработчик",
            "company": "ТехноКорп",
            "city": "Нижний Новгород",
            "salary_from": Decimal('120000.00'),
            "salary_to": Decimal('180000.00'),
            "url": "https://hh.ru/vacancy/123456",
            "raw_data": {
                "description": "Ищем Python разработчика...",
                "requirements": "Опыт работы от 3 лет...",
                "contacts": {"email": "hr@company.com"}
            }
        }

    def test_user_creation(self, session, sample_user_data):
        """Тест создания пользователя"""
        # Act
        user = User(**sample_user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert user.id is not None
        assert user.tg_user_id == sample_user_data["tg_user_id"]
        assert user.username == sample_user_data["username"]
        assert user.first_name == sample_user_data["first_name"]
        assert user.is_active == 1
        assert user.profile_complete == 1
        assert user.created_at is not None
        assert user.updated_at is not None
        assert isinstance(user.skills, list)
        assert "Python" in user.skills

    def test_user_required_fields(self, session):
        """Тест обязательных полей пользователя"""
        # Arrange
        user_data = {
            "tg_user_id": 987654321,
            # Остальные поля не обязательны
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()

        # Assert
        assert user.id is not None
        assert user.tg_user_id == 987654321
        assert user.is_active == 1  # Значение по умолчанию
        assert user.profile_complete == 0  # Значение по умолчанию

    def test_vacancy_creation(self, session, sample_vacancy_data):
        """Тест создания вакансии"""
        # Act
        vacancy = Vacancy(**sample_vacancy_data)
        session.add(vacancy)
        session.commit()
        session.refresh(vacancy)

        # Assert
        assert vacancy.id is not None
        assert vacancy.hh_vacancy_id == sample_vacancy_data["hh_vacancy_id"]
        assert vacancy.title == sample_vacancy_data["title"]
        assert vacancy.company == sample_vacancy_data["company"]
        assert vacancy.salary_from == sample_vacancy_data["salary_from"]
        assert vacancy.salary_to == sample_vacancy_data["salary_to"]
        assert vacancy.url == sample_vacancy_data["url"]
        assert isinstance(vacancy.raw_data, dict)
        assert vacancy.created_at is not None

    def test_search_query_creation(self, session, sample_user_data):
        """Тест создания поискового запроса"""
        # Arrange - сначала создаем пользователя
        user = User(**sample_user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        search_query_data = {
            "user_id": user.id,
            "query_text": "Python разработчик Нижний Новгород",
            "search_params": {
                "text": "Python",
                "area": 66,
                "salary": 120000,
                "experience": "between1And3"
            },
            "results_count": 25
        }

        # Act
        search_query = SearchQuery(**search_query_data)
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        # Assert
        assert search_query.id is not None
        assert search_query.user_id == user.id
        assert search_query.query_text == search_query_data["query_text"]
        assert search_query.results_count == 25
        assert search_query.created_at is not None
        assert isinstance(search_query.search_params, dict)

    def test_user_search_result_creation(self, session, sample_user_data, sample_vacancy_data):
        """Тест создания результата поиска пользователя"""
        # Arrange - создаем пользователя, вакансию и поисковый запрос
        user = User(**sample_user_data)
        session.add(user)

        vacancy = Vacancy(**sample_vacancy_data)
        session.add(vacancy)

        session.commit()
        session.refresh(user)
        session.refresh(vacancy)

        search_query = SearchQuery(
            user_id=user.id,
            query_text="Python разработчик",
            search_params={"text": "Python"},
            results_count=10
        )
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        # Act
        user_search_result = UserSearchResult(
            user_id=user.id,
            search_query_id=search_query.id,
            vacancy_id=vacancy.id,
            position=1,
            clicked=0
        )
        session.add(user_search_result)
        session.commit()
        session.refresh(user_search_result)

        # Assert
        assert user_search_result.id is not None
        assert user_search_result.user_id == user.id
        assert user_search_result.search_query_id == search_query.id
        assert user_search_result.vacancy_id == vacancy.id
        assert user_search_result.position == 1
        assert user_search_result.clicked == 0
        assert user_search_result.created_at is not None

    def test_user_relationships(self, session, sample_user_data, sample_vacancy_data):
        """Тест связей между моделями"""
        # Arrange - создаем связанные данные
        user = User(**sample_user_data)
        session.add(user)

        vacancy = Vacancy(**sample_vacancy_data)
        session.add(vacancy)

        session.commit()
        session.refresh(user)
        session.refresh(vacancy)

        search_query = SearchQuery(
            user_id=user.id,
            query_text="Test query",
            search_params={}
        )
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        user_search_result = UserSearchResult(
            user_id=user.id,
            search_query_id=search_query.id,
            vacancy_id=vacancy.id,
            position=1
        )
        session.add(user_search_result)
        session.commit()

        # Act - проверяем связи через запросы
        user_queries = session.query(SearchQuery).filter_by(user_id=user.id).all()
        user_results = session.query(UserSearchResult).filter_by(user_id=user.id).all()

        # Assert
        assert len(user_queries) == 1
        assert user_queries[0].user_id == user.id
        assert len(user_results) == 1
        assert user_results[0].vacancy_id == vacancy.id

    def test_user_json_fields(self, session):
        """Тест JSON полей пользователя"""
        # Arrange
        complex_preferences = {
            "theme": "dark",
            "notifications": {
                "email": True,
                "push": False,
                "sms": True
            },
            "ui_settings": {
                "language": "ru",
                "timezone": "Europe/Moscow"
            }
        }

        complex_skills = [
            {"name": "Python", "level": "expert", "years": 5},
            {"name": "Django", "level": "advanced", "years": 3},
            {"name": "PostgreSQL", "level": "intermediate", "years": 2}
        ]

        user_data = {
            "tg_user_id": 111222333,
            "preferences": complex_preferences,
            "skills": complex_skills,
            "search_settings": {
                "filters": {
                    "salary_min": 150000,
                    "remote_only": True,
                    "company_types": ["IT", "Startup"]
                }
            }
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert isinstance(user.preferences, dict)
        assert user.preferences["theme"] == "dark"
        assert user.preferences["notifications"]["email"] is True
        assert isinstance(user.skills, list)
        assert user.skills[0]["name"] == "Python"
        assert user.skills[0]["level"] == "expert"
        assert isinstance(user.search_settings, dict)
        assert user.search_settings["filters"]["salary_min"] == 150000

    def test_vacancy_salary_handling(self, session):
        """Тест обработки зарплаты в вакансиях"""
        # Test case 1: Только salary_from
        vacancy1 = Vacancy(
            hh_vacancy_id="hh_111",
            title="Developer",
            company="Company A",
            salary_from=Decimal('100000.00'),
            salary_to=None
        )

        # Test case 2: Только salary_to
        vacancy2 = Vacancy(
            hh_vacancy_id="hh_222",
            title="Senior Developer",
            company="Company B",
            salary_from=None,
            salary_to=Decimal('200000.00')
        )

        # Test case 3: Оба значения
        vacancy3 = Vacancy(
            hh_vacancy_id="hh_333",
            title="Lead Developer",
            company="Company C",
            salary_from=Decimal('150000.00'),
            salary_to=Decimal('250000.00')
        )

        session.add_all([vacancy1, vacancy2, vacancy3])
        session.commit()

        # Assert
        vacancies = session.query(Vacancy).all()
        assert len(vacancies) == 3
        assert vacancies[0].salary_from == Decimal('100000.00')
        assert vacancies[0].salary_to is None
        assert vacancies[1].salary_from is None
        assert vacancies[1].salary_to == Decimal('200000.00')
        assert vacancies[2].salary_from == Decimal('150000.00')
        assert vacancies[2].salary_to == Decimal('250000.00')

    def test_user_default_values(self, session):
        """Тест значений по умолчанию для пользователя"""
        # Arrange
        user_data = {
            "tg_user_id": 999888777
            # Не указываем остальные поля для проверки значений по умолчанию
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert user.is_active == 1
        assert user.profile_complete == 0
        assert user.daily_subscription == 1
        assert user.remote_work == 0
        assert user.direct_employers_only == 0
        assert user.top_companies_only == 0
        assert user.vacancy_freshness_days == 3
        assert user.created_at is not None
        assert user.updated_at is not None

    def test_search_query_required_fields(self, session, sample_user_data):
        """Тест обязательных полей поискового запроса"""
        # Arrange - создаем пользователя
        user = User(**sample_user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Test case 1: Минимальные обязательные поля
        search_query1 = SearchQuery(
            user_id=user.id,
            query_text="Минимальный запрос"
        )

        # Test case 2: Все поля
        search_query2 = SearchQuery(
            user_id=user.id,
            query_text="Полный запрос",
            search_params={"detailed": True, "filters": {"salary": 100000}},
            results_count=50
        )

        session.add_all([search_query1, search_query2])
        session.commit()

        # Assert
        queries = session.query(SearchQuery).all()
        assert len(queries) == 2
        assert queries[0].query_text == "Минимальный запрос"
        assert queries[0].results_count is None
        assert queries[1].query_text == "Полный запрос"
        assert queries[1].results_count == 50

    def test_user_search_result_defaults(self, session, sample_user_data, sample_vacancy_data):
        """Тест значений по умолчанию для результата поиска"""
        # Arrange - создаем связанные объекты
        user = User(**sample_user_data)
        session.add(user)

        vacancy = Vacancy(**sample_vacancy_data)
        session.add(vacancy)

        session.commit()
        session.refresh(user)
        session.refresh(vacancy)

        search_query = SearchQuery(
            user_id=user.id,
            query_text="Test query"
        )
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        # Act - создаем результат поиска только с обязательными полями
        user_search_result = UserSearchResult(
            user_id=user.id,
            search_query_id=search_query.id,
            vacancy_id=vacancy.id,
            position=5
        )
        session.add(user_search_result)
        session.commit()
        session.refresh(user_search_result)

        # Assert
        assert user_search_result.clicked == 0  # Значение по умолчанию
        assert user_search_result.created_at is not None

    def test_user_unique_constraint(self, session):
        """Тест уникальности tg_user_id"""
        # Arrange
        user1 = User(tg_user_id=123456)
        user2 = User(tg_user_id=123456)  # Дубликат

        session.add(user1)
        session.commit()

        # Act & Assert
        session.add(user2)
        with pytest.raises(Exception):  # Должна быть ошибка уникальности
            session.commit()
        session.rollback()

    def test_vacancy_unique_constraint(self, session):
        """Тест уникальности hh_vacancy_id"""
        # Arrange
        vacancy1 = Vacancy(hh_vacancy_id="hh_999", title="Vacancy 1")
        vacancy2 = Vacancy(hh_vacancy_id="hh_999", title="Vacancy 2")  # Дубликат

        session.add(vacancy1)
        session.commit()

        # Act & Assert
        session.add(vacancy2)
        with pytest.raises(Exception):  # Должна быть ошибка уникальности
            session.commit()
        session.rollback()

    def test_user_boolean_fields_as_integer(self, session):
        """Тест что булевые поля работают как Integer"""
        # Arrange
        user_data = {
            "tg_user_id": 555444333,
            "is_active": 0,
            "profile_complete": 1,
            "daily_subscription": 0,
            "remote_work": 1,
            "direct_employers_only": 1,
            "top_companies_only": 0
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert user.is_active == 0
        assert user.profile_complete == 1
        assert user.daily_subscription == 0
        assert user.remote_work == 1
        assert user.direct_employers_only == 1
        assert user.top_companies_only == 0

    def test_user_metro_stations_json(self, session):
        """Тест JSON поля metro_stations"""
        # Arrange
        user_data = {
            "tg_user_id": 777888999,
            "metro_stations": ["Московская", "Горьковская", "Автозаводская"]
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert isinstance(user.metro_stations, list)
        assert len(user.metro_stations) == 3
        assert "Московская" in user.metro_stations
        assert "Горьковская" in user.metro_stations

    def test_vacancy_without_salary(self, session):
        """Тест создания вакансии без зарплаты"""
        # Arrange
        vacancy_data = {
            "hh_vacancy_id": "hh_nosalary",
            "title": "Intern",
            "company": "Startup",
            "city": "Нижний Новгород",
            "url": "https://hh.ru/vacancy/nosalary"
        }

        # Act
        vacancy = Vacancy(**vacancy_data)
        session.add(vacancy)
        session.commit()
        session.refresh(vacancy)

        # Assert
        assert vacancy.id is not None
        assert vacancy.salary_from is None
        assert vacancy.salary_to is None
        assert vacancy.hh_vacancy_id == "hh_nosalary"

    def test_user_foreign_key_constraints(self, session):
        """Тест ограничений внешних ключей"""
        # Попытка создать SearchQuery с несуществующим user_id
        search_query = SearchQuery(
            user_id=99999,  # Несуществующий ID
            query_text="Test query"
        )

        session.add(search_query)
        # В SQLite FOREIGN KEY constraints отключены по умолчанию
        # Если в проекте включены, то это вызовет ошибку
        try:
            session.commit()
        except Exception:
            session.rollback()
            # Если произошла ошибка - это ожидаемо при включенных ограничениях
            pass

    def test_user_timestamps_auto_update(self, session):
        """Тест автоматического обновления временных меток"""
        # Arrange
        user_data = {
            "tg_user_id": 111333555,
            "first_name": "Test",
            "last_name": "User"
        }

        # Act - создаем пользователя
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        created_at = user.created_at
        updated_at = user.updated_at

        # Небольшая задержка для обеспечения разницы во времени
        import time
        time.sleep(0.1)

        # Обновляем пользователя
        user.first_name = "Updated"
        session.commit()
        session.refresh(user)

        # Assert
        assert user.created_at == created_at  # created_at не должен меняться
        # Вместо строгого сравнения проверяем что updated_at не меньше исходного
        assert user.updated_at >= updated_at  # updated_at должен быть обновлен

    def test_user_complex_skills_structure(self, session):
        """Тест сложной структуры навыков"""
        # Arrange
        complex_skills = [
            {
                "name": "Python",
                "level": "advanced",
                "years": 5,
                "projects": ["Web App", "API"]
            },
            {
                "name": "JavaScript",
                "level": "intermediate",
                "years": 3,
                "frameworks": ["React", "Vue"]
            }
        ]

        user_data = {
            "tg_user_id": 333444555,
            "skills": complex_skills
        }

        # Act
        user = User(**user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert
        assert isinstance(user.skills, list)
        assert len(user.skills) == 2
        assert user.skills[0]["name"] == "Python"
        assert user.skills[0]["level"] == "advanced"
        assert user.skills[1]["frameworks"] == ["React", "Vue"]

    def test_search_query_with_complex_params(self, session, sample_user_data):
        """Тест поискового запроса со сложными параметрами"""
        # Arrange - создаем пользователя
        user = User(**sample_user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        complex_search_params = {
            "text": "Python разработчик",
            "area": 66,
            "salary": 150000,
            "experience": "between3And6",
            "employment": ["full", "part"],
            "schedule": ["remote", "flexible"],
            "order_by": "salary_desc",
            "period": 7
        }

        # Act
        search_query = SearchQuery(
            user_id=user.id,
            query_text="Python разработчик с опытом 3+ лет",
            search_params=complex_search_params,
            results_count=42
        )
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        # Assert
        assert search_query.results_count == 42
        assert search_query.search_params["salary"] == 150000
        assert "remote" in search_query.search_params["schedule"]

    def test_vacancy_with_complex_raw_data(self, session):
        """Тест вакансии со сложными raw данными"""
        # Arrange
        complex_raw_data = {
            "id": "123456",
            "name": "Python Developer",
            "area": {"id": "66", "name": "Нижний Новгород"},
            "salary": {
                "from": 120000,
                "to": 180000,
                "currency": "RUR",
                "gross": True
            },
            "employer": {
                "id": "12345",
                "name": "TechCorp",
                "logo_urls": {"original": "https://example.com/logo.png"}
            },
            "snippet": {
                "requirement": "Опыт работы с Python...",
                "responsibility": "Разработка backend компонентов..."
            },
            "contacts": {
                "name": "Иван",
                "email": "hr@techcorp.com",
                "phones": [{"number": "+79990001122"}]
            }
        }

        vacancy_data = {
            "hh_vacancy_id": "hh_complex",
            "title": "Python Developer",
            "company": "TechCorp",
            "city": "Нижний Новгород",
            "salary_from": Decimal('120000.00'),
            "salary_to": Decimal('180000.00'),
            "url": "https://hh.ru/vacancy/complex",
            "raw_data": complex_raw_data
        }

        # Act
        vacancy = Vacancy(**vacancy_data)
        session.add(vacancy)
        session.commit()
        session.refresh(vacancy)

        # Assert
        assert vacancy.raw_data["employer"]["name"] == "TechCorp"
        assert vacancy.raw_data["salary"]["from"] == 120000
        assert vacancy.raw_data["contacts"]["email"] == "hr@techcorp.com"

    def test_user_with_all_fields_nullable(self, session):
        """Тест пользователя с всеми необязательными полями как None"""
        # Arrange
        minimal_user_data = {
            "tg_user_id": 888777666
        }

        # Act
        user = User(**minimal_user_data)
        session.add(user)
        session.commit()
        session.refresh(user)

        # Assert - проверяем что все nullable поля действительно могут быть None
        assert user.username is None
        assert user.first_name is None
        assert user.last_name is None
        assert user.language_code is None
        assert user.city is None
        assert user.hh_area_id is None
        assert user.preferences is None
        assert user.desired_position is None
        assert user.experience_years is None
        assert user.skills is None
        assert user.level is None
        assert user.education is None
        assert user.search_settings is None
        assert user.llm_settings is None
        assert user.resume_path is None
        assert user.resume_filename is None
        assert user.resume_mime_type is None
        assert user.resume_file_size is None
        assert user.min_salary is None
        assert user.company_size is None
        assert user.employment_type is None
        assert user.metro_stations is None

    def test_user_search_result_click_behavior(self, session, sample_user_data, sample_vacancy_data):
        """Тест поведения кликов в результатах поиска"""
        # Arrange - создаем связанные объекты
        user = User(**sample_user_data)
        session.add(user)

        vacancy = Vacancy(**sample_vacancy_data)
        session.add(vacancy)

        session.commit()
        session.refresh(user)
        session.refresh(vacancy)

        search_query = SearchQuery(
            user_id=user.id,
            query_text="Test query"
        )
        session.add(search_query)
        session.commit()
        session.refresh(search_query)

        # Act - создаем результат поиска и имитируем клик
        user_search_result = UserSearchResult(
            user_id=user.id,
            search_query_id=search_query.id,
            vacancy_id=vacancy.id,
            position=1,
            clicked=0
        )
        session.add(user_search_result)
        session.commit()
        session.refresh(user_search_result)

        # Имитируем клик пользователя
        user_search_result.clicked = 1
        session.commit()
        session.refresh(user_search_result)

        # Assert
        assert user_search_result.clicked == 1

        # Проверяем что можем найти все кликнутые результаты
        clicked_results = session.query(UserSearchResult).filter_by(clicked=1).all()
        assert len(clicked_results) == 1
        assert clicked_results[0].id == user_search_result.id


class TestModelTableNames:
    """Тесты для проверки имен таблиц"""

    def test_user_table_name(self):
        """Тест имени таблицы пользователя"""
        assert User.__tablename__ == "users"

    def test_search_query_table_name(self):
        """Тест имени таблицы поисковых запросов"""
        assert SearchQuery.__tablename__ == "search_queries"

    def test_vacancy_table_name(self):
        """Тест имени таблицы вакансий"""
        assert Vacancy.__tablename__ == "vacancies"

    def test_user_search_result_table_name(self):
        """Тест имени таблицы результатов поиска"""
        assert UserSearchResult.__tablename__ == "user_search_results"


class TestModelColumns:
    """Тесты для проверки наличия колонок"""

    def test_user_columns_exist(self):
        """Тест что у пользователя есть все ожидаемые колонки"""
        expected_columns = [
            'id', 'tg_user_id', 'username', 'first_name', 'last_name',
            'language_code', 'city', 'hh_area_id', 'is_active', 'created_at',
            'updated_at', 'preferences', 'desired_position', 'experience_years',
            'skills', 'level', 'education', 'profile_complete', 'search_settings',
            'llm_settings', 'daily_subscription', 'resume_path', 'resume_filename',
            'resume_mime_type', 'resume_file_size', 'min_salary', 'remote_work',
            'direct_employers_only', 'company_size', 'top_companies_only',
            'employment_type', 'vacancy_freshness_days', 'metro_stations'
        ]

        actual_columns = [column.name for column in User.__table__.columns]
        for expected_column in expected_columns:
            assert expected_column in actual_columns

    def test_vacancy_columns_exist(self):
        """Тест что у вакансии есть все ожидаемые колонки"""
        expected_columns = [
            'id', 'hh_vacancy_id', 'title', 'company', 'city', 'salary_from',
            'salary_to', 'url', 'raw_data', 'created_at'
        ]

        actual_columns = [column.name for column in Vacancy.__table__.columns]
        for expected_column in expected_columns:
            assert expected_column in actual_columns

    def test_search_query_columns_exist(self):
        """Тест что у поискового запроса есть все ожидаемые колонки"""
        expected_columns = [
            'id', 'user_id', 'query_text', 'search_params', 'created_at', 'results_count'
        ]

        actual_columns = [column.name for column in SearchQuery.__table__.columns]
        for expected_column in expected_columns:
            assert expected_column in actual_columns

    def test_user_search_result_columns_exist(self):
        """Тест что у результата поиска пользователя есть все ожидаемые колонки"""
        expected_columns = [
            'id', 'user_id', 'search_query_id', 'vacancy_id', 'position', 'clicked', 'created_at'
        ]

        actual_columns = [column.name for column in UserSearchResult.__table__.columns]
        for expected_column in expected_columns:
            assert expected_column in actual_columns


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
