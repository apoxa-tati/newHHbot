import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

# Добавляем корневую директорию проекта в Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bot.db.models import Vacancy
from bot.db.vacancy_repository import VacancyRepository


class TestVacancyRepository:
    """Тесты для VacancyRepository"""

    @pytest.fixture
    def mock_session(self):
        """Фикстура для мока асинхронной сессии"""
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        """Фикстура для создания репозитория"""
        return VacancyRepository(mock_session)

    @pytest.fixture
    def sample_vacancy_data(self):
        """Фикстура с тестовыми данными вакансии"""
        return {
            "hh_vacancy_id": "hh_123456",
            "title": "Python разработчик",
            "company": "ТехноКорп",
            "city": "Нижний Новгород",
            "salary_from": 120000,
            "salary_to": 180000,
            "url": "https://hh.ru/vacancy/123456",
            "raw_data": {
                "description": "Ищем Python разработчика...",
                "requirements": "Опыт работы от 3 лет..."
            }
        }

    @pytest.fixture
    def sample_vacancy(self, sample_vacancy_data):
        """Фикстура с тестовым объектом Vacancy"""
        return Vacancy(
            id=1,
            **sample_vacancy_data
        )

    # Тесты для bulk_upsert_vacancies
    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_create_new(self, repository, mock_session):
        """Тест массового создания новых вакансий"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_111",
                "title": "Python Developer",
                "company": "Company A",
                "city": "Москва",
                "salary_from": 100000,
                "salary_to": 150000,
                "url": "https://hh.ru/vacancy/111"
            },
            {
                "hh_vacancy_id": "hh_222",
                "title": "Java Developer",
                "company": "Company B",
                "city": "Санкт-Петербург",
                "salary_from": 120000,
                "salary_to": 170000,
                "url": "https://hh.ru/vacancy/222"
            }
        ]

        # Настраиваем моки для поиска существующих вакансий (не найдены)
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert len(result) == 2
        assert mock_session.add.call_count == 2
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_update_existing(self, repository, mock_session, sample_vacancy):
        """Тест массового обновления существующих вакансий"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_123456",  # Существующий ID
                "title": "Обновленный Python разработчик",
                "company": "Новая компания",
                "city": "Москва",  # Измененный город
                "salary_from": 150000,  # Обновленная зарплата
                "salary_to": 200000,
                "url": "https://hh.ru/vacancy/123456"
            }
        ]

        # Настраиваем моки для поиска существующих вакансий (найдена)
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_vacancy
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert result == []  # При обновлении возвращаются только новые вакансии
        assert sample_vacancy.title == "Обновленный Python разработчик"
        assert sample_vacancy.company == "Новая компания"
        assert sample_vacancy.city == "Москва"
        assert sample_vacancy.salary_from == 150000
        assert sample_vacancy.salary_to == 200000
        mock_session.commit.assert_awaited_once()
        mock_session.add.assert_not_called()  # Не должно быть вызовов add при обновлении

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_mixed_operations(self, repository, mock_session, sample_vacancy):
        """Тест смешанных операций (создание + обновление)"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_123456",  # Существующий - обновить
                "title": "Обновленная вакансия",
                "company": "Company A",
                "city": "Москва"
            },
            {
                "hh_vacancy_id": "hh_999",  # Новый - создать
                "title": "Новая вакансия",
                "company": "Company B",
                "city": "Санкт-Петербург"
            }
        ]

        # Настраиваем моки для поиска: первая вакансия найдена, вторая - нет
        mock_session.execute = AsyncMock(side_effect=[
            MagicMock(scalar_one_or_none=MagicMock(return_value=sample_vacancy)),  # Первый вызов - найдено
            MagicMock(scalar_one_or_none=MagicMock(return_value=None))  # Второй вызов - не найдено
        ])

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert len(result) == 1  # Только одна новая вакансия
        assert result[0].hh_vacancy_id == "hh_999"
        assert sample_vacancy.title == "Обновленная вакансия"  # Первая вакансия обновлена
        mock_session.commit.assert_awaited_once()
        mock_session.add.assert_called_once()  # Только один вызов add для новой вакансии

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_empty_list(self, repository, mock_session):
        """Тест массового обновления с пустым списком"""
        # Arrange
        vacancies_data = []

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert result == []
        mock_session.execute.assert_not_called()
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_partial_data(self, repository, mock_session):
        """Тест создания вакансии с частичными данными"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_777",
                "title": "Минимальная вакансия"
                # Остальные поля не обязательны
            }
        ]

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert len(result) == 1
        added_vacancy = mock_session.add.call_args[0][0]
        assert added_vacancy.hh_vacancy_id == "hh_777"
        assert added_vacancy.title == "Минимальная вакансия"
        assert added_vacancy.company is None
        assert added_vacancy.city is None
        assert added_vacancy.salary_from is None
        assert added_vacancy.salary_to is None
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при массовом обновлении"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_111",
                "title": "Test Vacancy"
            }
        ]

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        mock_session.commit.side_effect = SQLAlchemyError("Database error")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.bulk_upsert_vacancies(vacancies_data)

        mock_session.rollback.assert_awaited_once()

    # Тесты для get_vacancy_by_hh_id
    @pytest.mark.asyncio
    async def test_get_vacancy_by_hh_id_found(self, repository, mock_session, sample_vacancy):
        """Тест получения вакансии по HH ID (найдена)"""
        # Arrange
        hh_vacancy_id = "hh_123456"

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_vacancy
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancy_by_hh_id(hh_vacancy_id)

        # Assert
        assert result == sample_vacancy
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancy_by_hh_id_not_found(self, repository, mock_session):
        """Тест получения вакансии по HH ID (не найдена)"""
        # Arrange
        hh_vacancy_id = "hh_999999"

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancy_by_hh_id(hh_vacancy_id)

        # Assert
        assert result is None
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancy_by_hh_id_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении вакансии по HH ID"""
        # Arrange
        hh_vacancy_id = "hh_123456"

        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_vacancy_by_hh_id(hh_vacancy_id)

    # Тесты для get_vacancy_by_id
    @pytest.mark.asyncio
    async def test_get_vacancy_by_id_found(self, repository, mock_session, sample_vacancy):
        """Тест получения вакансии по внутреннему ID (найдена)"""
        # Arrange
        vacancy_id = 1

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_vacancy
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancy_by_id(vacancy_id)

        # Assert
        assert result == sample_vacancy
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancy_by_id_not_found(self, repository, mock_session):
        """Тест получения вакансии по внутреннему ID (не найдена)"""
        # Arrange
        vacancy_id = 999

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancy_by_id(vacancy_id)

        # Assert
        assert result is None
        mock_session.execute.assert_awaited_once()

    # Тесты для get_vacancies_by_ids
    @pytest.mark.asyncio
    async def test_get_vacancies_by_ids_found(self, repository, mock_session):
        """Тест получения нескольких вакансий по ID (найдены)"""
        # Arrange
        vacancy_ids = [1, 2, 3]

        vacancies = [
            Vacancy(id=1, hh_vacancy_id="hh_111", title="Vacancy 1"),
            Vacancy(id=2, hh_vacancy_id="hh_222", title="Vacancy 2"),
            Vacancy(id=3, hh_vacancy_id="hh_333", title="Vacancy 3")
        ]

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = vacancies

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_by_ids(vacancy_ids)

        # Assert
        assert result == vacancies
        assert len(result) == 3
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_by_ids_empty_list(self, repository, mock_session):
        """Тест получения вакансий по пустому списку ID"""
        # Arrange
        vacancy_ids = []

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_by_ids(vacancy_ids)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_by_ids_partial_found(self, repository, mock_session):
        """Тест получения вакансий по ID (частично найдены)"""
        # Arrange
        vacancy_ids = [1, 2, 999]  # Один ID не существует

        found_vacancies = [
            Vacancy(id=1, hh_vacancy_id="hh_111", title="Vacancy 1"),
            Vacancy(id=2, hh_vacancy_id="hh_222", title="Vacancy 2")
        ]

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = found_vacancies

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_by_ids(vacancy_ids)

        # Assert
        assert result == found_vacancies
        assert len(result) == 2
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_by_ids_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении вакансий по ID"""
        # Arrange
        vacancy_ids = [1, 2, 3]

        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_vacancies_by_ids(vacancy_ids)


class TestVacancyRepositoryEdgeCases:
    """Тесты граничных случаев для VacancyRepository"""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        return VacancyRepository(mock_session)

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_with_raw_data(self, repository, mock_session):
        """Тест создания вакансии с raw_data"""
        # Arrange
        vacancies_data = [
            {
                "hh_vacancy_id": "hh_888",
                "title": "Вакансия с данными",
                "raw_data": {
                    "description": "Подробное описание",
                    "requirements": "Требования к кандидату",
                    "contacts": {"email": "hr@company.com"}
                }
            }
        ]

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert len(result) == 1
        added_vacancy = mock_session.add.call_args[0][0]
        assert added_vacancy.raw_data == vacancies_data[0]["raw_data"]
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_bulk_upsert_vacancies_update_only_some_fields(self, repository, mock_session):
        """Тест обновления только некоторых полей вакансии"""
        # Arrange
        existing_vacancy = Vacancy(
            id=1,
            hh_vacancy_id="hh_123",
            title="Старый заголовок",
            company="Старая компания",
            city="Старый город",
            salary_from=100000,
            salary_to=150000
        )

        vacancies_data = [
            {
                "hh_vacancy_id": "hh_123",
                "title": "Новый заголовок"  # Только заголовок обновляем
                # Остальные поля не передаем
            }
        ]

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_vacancy
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.bulk_upsert_vacancies(vacancies_data)

        # Assert
        assert result == []
        assert existing_vacancy.title == "Новый заголовок"
        # Остальные поля не должны измениться
        assert existing_vacancy.company == "Старая компания"
        assert existing_vacancy.city == "Старый город"
        assert existing_vacancy.salary_from == 100000
        assert existing_vacancy.salary_to == 150000
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_by_ids_single_id(self, repository, mock_session):
        """Тест получения вакансий по одному ID"""
        # Arrange
        vacancy_ids = [42]

        vacancy = Vacancy(id=42, hh_vacancy_id="hh_42", title="Single Vacancy")

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = [vacancy]

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_by_ids(vacancy_ids)

        # Assert
        assert len(result) == 1
        assert result[0].id == 42
        mock_session.execute.assert_awaited_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
