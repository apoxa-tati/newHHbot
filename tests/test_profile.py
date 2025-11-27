from unittest.mock import AsyncMock, Mock, patch

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.handlers.profile import (
    ProfileStates,
    cancel_handler,
    create_profile_command,
    get_company_preferences_text,
    get_employment_type_text,
    process_city,
    process_education,
    process_employment_type,
    process_experience,
    process_level,
    process_min_salary,
    process_position,
    process_remote_work,
    process_skills,
    process_vacancy_freshness,
    profile_command,
)


class TestProfileHandlers:
    """Тесты для обработчиков профиля"""

    @pytest.fixture
    def mock_message(self):
        """Мок сообщения"""
        message = Mock(spec=Message)
        message.from_user = Mock()
        message.from_user.id = 123456
        message.text = "Тестовый текст"
        message.answer = AsyncMock()
        return message

    @pytest.fixture
    def mock_state(self):
        """Мок состояния FSM"""
        state = Mock(spec=FSMContext)
        state.set_state = AsyncMock()
        state.clear = AsyncMock()
        state.update_data = AsyncMock()
        state.get_data = AsyncMock(return_value={})
        state.get_state = AsyncMock(return_value=None)
        return state

    @pytest.fixture
    def mock_user(self):
        """Мок пользователя"""
        user = Mock()
        user.tg_user_id = 123456
        user.username = "test_user"
        user.first_name = "Иван"
        user.last_name = "Иванов"
        user.language_code = "ru"
        user.city = "Москва"
        user.desired_position = "Python разработчик"
        user.min_salary = 100000
        user.remote_work = True
        user.employment_type = 1
        user.experience_years = 3
        user.level = "Middle"
        user.education = "Высшее"
        user.direct_employers_only = 0
        user.company_size = 2
        user.top_companies_only = 0
        user.skills = ["Python", "Django", "PostgreSQL"]
        user.vacancy_freshness_days = 7
        user.profile_complete = True
        user.created_at = Mock()
        user.created_at.strftime = Mock(return_value="01.01.2024 12:00")
        return user

    # Тесты для команды /profile
    @pytest.mark.asyncio
    async def test_profile_command_no_user(self):
        """Тест команды /profile без пользователя"""
        mock_message = Mock(spec=Message)
        mock_message.from_user = None
        mock_message.answer = AsyncMock()

        await profile_command(mock_message)

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_profile_command_user_not_registered(self, mock_message):
        """Тест команды /profile для незарегистрированного пользователя"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.profile.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.profile.UserRepository', return_value=user_repo):
                await profile_command(mock_message)

        mock_message.answer.assert_called_once_with(
            "Вы еще не зарегистрированы. Используйте команду /start для начала."
        )

    @pytest.mark.asyncio
    async def test_profile_command_success(self, mock_message, mock_user):
        """Тест успешного выполнения команды /profile"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.profile.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.profile.UserRepository', return_value=user_repo):
                await profile_command(mock_message)

        # Проверяем, что сообщение было отправлено
        mock_message.answer.assert_called_once()

        # Проверяем содержимое профиля
        called_args = mock_message.answer.call_args
        profile_text = called_args[0][0]

        assert "👤 <b>Ваш профиль</b>" in profile_text
        assert "Python разработчик" in profile_text
        assert "Москва" in profile_text
        assert "100000" in profile_text
        assert "Да" in profile_text  # remote_work
        assert "Полная занятость" in profile_text
        assert "3 лет" in profile_text
        assert "Middle" in profile_text
        assert "Высшее" in profile_text
        assert "Python, Django, PostgreSQL" in profile_text
        assert "7 дней" in profile_text

    # Тесты для команды /create_profile
    @pytest.mark.asyncio
    async def test_create_profile_command_no_user(self, mock_state):
        """Тест команды /create_profile без пользователя"""
        mock_message = Mock(spec=Message)
        mock_message.from_user = None
        mock_message.answer = AsyncMock()

        await create_profile_command(mock_message, mock_state)

        mock_message.answer.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_profile_command_user_not_registered(self, mock_message, mock_state):
        """Тест команды /create_profile для незарегистрированного пользователя"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.profile.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.profile.UserRepository', return_value=user_repo):
                await create_profile_command(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Вы еще не зарегистрированы. Используйте команду /start для начала."
        )
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_profile_command_success(self, mock_message, mock_state, mock_user):
        """Тест успешного выполнения команды /create_profile"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.profile.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.profile.UserRepository', return_value=user_repo):
                await create_profile_command(mock_message, mock_state)

        # Проверяем установку состояния
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_position)

        # Проверяем отправку сообщения
        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "Давайте создадим ваш профиль" in message_text
        assert "Введите должность" in message_text

    # Тесты для обработки позиции
    @pytest.mark.asyncio
    async def test_process_position_no_user(self, mock_state):
        """Тест обработки позиции без пользователя"""
        mock_message = Mock(spec=Message)
        mock_message.from_user = None
        mock_message.text = "Python разработчик"
        mock_message.answer = AsyncMock()

        await process_position(mock_message, mock_state)

        mock_message.answer.assert_not_called()
        mock_state.update_data.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_position_invalid_short(self, mock_message, mock_state):
        """Тест обработки слишком короткой позиции"""
        mock_message.text = "P"  # Слишком коротко

        await process_position(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное название должности (минимум 2 символа)."
        )
        mock_state.update_data.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_position_success(self, mock_message, mock_state):
        """Тест успешной обработки позиции"""
        mock_message.text = "Python разработчик"

        await process_position(mock_message, mock_state)

        # Проверяем обновление данных
        mock_state.update_data.assert_called_once_with(position="Python разработчик")

        # Проверяем установку следующего состояния
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_city)

        # Проверяем сообщение
        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "Отлично!" in message_text
        assert "Python разработчик" in message_text
        assert "Теперь укажите город" in message_text

    # Тесты для обработки города
    @pytest.mark.asyncio
    async def test_process_city_invalid_short(self, mock_message, mock_state):
        """Тест обработки слишком короткого названия города"""
        mock_message.text = "М"  # Слишком коротко

        await process_city(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное название города (минимум 2 символа)."
        )
        mock_state.update_data.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_city_success(self, mock_message, mock_state):
        """Тест успешной обработки города"""
        mock_message.text = "Москва"

        await process_city(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(city="Москва")
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_min_salary)

        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "Город: <b>Москва</b>" in message_text
        assert "Укажите минимальную зарплату" in message_text

    # Тесты для обработки зарплаты
    @pytest.mark.asyncio
    async def test_process_min_salary_invalid_not_number(self, mock_message, mock_state):
        """Тест обработки некорректной зарплаты (не число)"""
        mock_message.text = "не число"

        await process_min_salary(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное значение зарплаты (число)."
        )
        mock_state.update_data.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_min_salary_invalid_negative(self, mock_message, mock_state):
        """Тест обработки отрицательной зарплаты"""
        mock_message.text = "-1000"

        await process_min_salary(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное значение зарплаты (число)."
        )

    @pytest.mark.asyncio
    async def test_process_min_salary_success(self, mock_message, mock_state):
        """Тест успешной обработки зарплаты"""
        mock_message.text = "100000"

        await process_min_salary(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(min_salary=100000)
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_remote_work)

        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "Минимальная зарплата: <b>100000</b>" in message_text
        assert "Укажите, рассматриваете ли вы удалённую работу" in message_text

    # Тесты для обработки удаленной работы
    @pytest.mark.asyncio
    async def test_process_remote_work_invalid(self, mock_message, mock_state):
        """Тест обработки некорректного значения удаленной работы"""
        mock_message.text = "5"  # Недопустимое значение

        await process_remote_work(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите 0, 1 или 2:\n"
            "0 - ищу работу в офисе\n"
            "1 - рассматриваю удалённую работу\n"
            "2 - предпочитаю гибридный формат"
        )

    @pytest.mark.asyncio
    async def test_process_remote_work_success_remote(self, mock_message, mock_state):
        """Тест успешной обработки удаленной работы (удаленно)"""
        mock_message.text = "1"  # Удаленная работа

        await process_remote_work(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(remote_work=1)
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_vacancy_freshness)

        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "Удалённая работа: <b>Да</b>" in message_text

    @pytest.mark.asyncio
    async def test_process_remote_work_success_office(self, mock_message, mock_state):
        """Тест успешной обработки удаленной работы (офис)"""
        mock_message.text = "0"  # Офис

        await process_remote_work(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(remote_work=0)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Удалённая работа: <b>Нет</b>" in message_text

    @pytest.mark.asyncio
    async def test_process_remote_work_success_hybrid(self, mock_message, mock_state):
        """Тест успешной обработки удаленной работы (гибрид)"""
        mock_message.text = "2"  # Гибрид

        await process_remote_work(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(remote_work=2)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Удалённая работа: <b>Гибридный формат</b>" in message_text

    # Тесты для вспомогательных функций
    def test_get_employment_type_text(self):
        """Тест функции получения текста типа занятости"""
        assert get_employment_type_text(1) == "Полная занятость"
        assert get_employment_type_text(2) == "Частичная занятость"
        assert get_employment_type_text(3) == "Удалённая работа"
        assert get_employment_type_text(4) == "Не указан"  # Несуществующий тип
        assert get_employment_type_text(None) == "Не указан"

    def test_get_company_preferences_text(self):
        """Тест функции получения текста предпочтений по компаниям"""
        # Без предпочтений
        assert get_company_preferences_text(0, None, 0) == "Не указаны"

        # Только прямые работодатели
        assert get_company_preferences_text(1, None, 0) == "Только прямые работодатели"

        # Размеры компаний
        assert get_company_preferences_text(0, 1, 0) == "Маленькие компании"
        assert get_company_preferences_text(0, 2, 0) == "Средние компании"
        assert get_company_preferences_text(0, 3, 0) == "Крупные компании"

        # Только ТОП-компании
        assert get_company_preferences_text(0, None, 1) == "ТОП-компании"

        # Комбинации
        result = get_company_preferences_text(1, 2, 1)
        assert "Только прямые работодатели" in result
        assert "Средние компании" in result
        assert "ТОП-компании" in result

    # Тест для отмены
    @pytest.mark.asyncio
    async def test_cancel_handler_no_state(self, mock_message, mock_state):
        """Тест отмены когда нет активного состояния"""
        mock_state.get_state.return_value = None

        await cancel_handler(mock_message, mock_state)

        mock_message.answer.assert_not_called()
        mock_state.clear.assert_not_called()

    @pytest.mark.asyncio
    async def test_cancel_handler_with_state(self, mock_message, mock_state):
        """Тест отмены с активным состоянием"""
        mock_state.get_state.return_value = ProfileStates.waiting_for_position

        await cancel_handler(mock_message, mock_state)

        mock_state.clear.assert_called_once()
        mock_message.answer.assert_called_once_with(
            "Создание профиля отменено. Вы можете начать снова с помощью команды /create_profile"
        )

    # Тесты для обработки свежести вакансий
    @pytest.mark.asyncio
    async def test_process_vacancy_freshness_invalid(self, mock_message, mock_state):
        """Тест обработки некорректной свежести вакансий"""
        mock_message.text = "50"  # Слишком большое значение

        await process_vacancy_freshness(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное количество дней (от 1 до 30)."
        )

    @pytest.mark.asyncio
    async def test_process_vacancy_freshness_success(self, mock_message, mock_state):
        """Тест успешной обработки свежести вакансий"""
        mock_message.text = "7"

        await process_vacancy_freshness(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(vacancy_freshness=7)
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_employment_type)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Свежесть вакансий: <b>7</b> дней" in message_text

    # Тесты для обработки типа занятости
    @pytest.mark.asyncio
    async def test_process_employment_type_invalid(self, mock_message, mock_state):
        """Тест обработки некорректного типа занятости"""
        mock_message.text = "5"  # Недопустимое значение

        await process_employment_type(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите 1, 2 или 3:\n"
            "1 - Полная занятость\n"
            "2 - Частичная занятость\n"
            "3 - Удалённая работа"
        )

    @pytest.mark.asyncio
    async def test_process_employment_type_success(self, mock_message, mock_state):
        """Тест успешной обработки типа занятости"""
        mock_message.text = "1"  # Полная занятость

        await process_employment_type(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(employment_type=1)
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_experience)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Тип занятости: <b>Полная занятость</b>" in message_text

    # Тесты для обработки опыта
    @pytest.mark.asyncio
    async def test_process_experience_invalid(self, mock_message, mock_state):
        """Тест обработки некорректного опыта"""
        mock_message.text = "60"  # Слишком большой опыт

        await process_experience(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите корректное количество лет опыта (число от 0 до 50)."
        )

    @pytest.mark.asyncio
    async def test_process_experience_success(self, mock_message, mock_state):
        """Тест успешной обработки опыта"""
        mock_message.text = "3"

        await process_experience(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(experience=3)
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_company_preferences)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Ваш опыт: <b>3 лет</b>" in message_text

    # Тесты для обработки навыков
    @pytest.mark.asyncio
    async def test_process_skills_invalid_empty(self, mock_message, mock_state):
        """Тест обработки пустых навыков"""
        mock_message.text = "   "  # Пустая строка

        await process_skills(mock_message, mock_state)

        mock_message.answer.assert_called_once_with("Пожалуйста, укажите хотя бы один навык.")

    @pytest.mark.asyncio
    async def test_process_skills_success(self, mock_message, mock_state):
        """Тест успешной обработки навыков"""
        mock_message.text = "Python, Django, PostgreSQL"

        await process_skills(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(skills=["Python", "Django", "PostgreSQL"])
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_level)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Ваши навыки: <b>Python, Django, PostgreSQL</b>" in message_text

    # Тесты для обработки уровня
    @pytest.mark.asyncio
    async def test_process_level_invalid(self, mock_message, mock_state):
        """Тест обработки некорректного уровня"""
        mock_message.text = "J"  # Слишком коротко

        await process_level(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, укажите ваш уровень (Junior, Middle, Senior, Lead и др.)."
        )

    @pytest.mark.asyncio
    async def test_process_level_success(self, mock_message, mock_state):
        """Тест успешной обработки уровня"""
        mock_message.text = "Middle"

        await process_level(mock_message, mock_state)

        mock_state.update_data.assert_called_once_with(level="Middle")
        mock_state.set_state.assert_called_once_with(ProfileStates.waiting_for_education)

        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]
        assert "Ваш уровень: <b>Middle</b>" in message_text

    # Тесты для обработки образования
    @pytest.mark.asyncio
    async def test_process_education_invalid(self, mock_message, mock_state):
        """Тест обработки некорректного образования"""
        mock_message.text = "В"  # Слишком коротко

        await process_education(mock_message, mock_state)

        mock_message.answer.assert_called_once_with("Пожалуйста, укажите ваше образование.")

    @pytest.mark.asyncio
    async def test_process_education_success(self, mock_message, mock_state, mock_user):
        """Тест успешной обработки образования и завершения профиля"""
        mock_message.text = "Высшее образование"

        # Настраиваем данные состояния
        user_data = {
            'position': 'Python разработчик',
            'city': 'Москва',
            'min_salary': 100000,
            'remote_work': 1,
            'employment_type': 1,
            'vacancy_freshness': 7,
            'experience': 3,
            'skills': ['Python', 'Django'],
            'level': 'Middle',
            'education': 'Высшее образование',
            'direct_employers_only': 0,
            'company_size': 2,
            'top_companies_only': 0
        }
        mock_state.get_data.return_value = user_data

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.profile.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.update_user_profile = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.profile.UserRepository', return_value=user_repo):
                await process_education(mock_message, mock_state)

        # Проверяем обновление профиля
        user_repo.update_user_profile.assert_called_once_with(
            tg_user_id=mock_message.from_user.id,
            desired_position='Python разработчик',
            city='Москва',
            min_salary=100000,
            remote_work=1,
            direct_employers_only=0,
            company_size=2,
            top_companies_only=0,
            employment_type=1,
            vacancy_freshness_days=7,
            experience_years=3,
            skills=['Python', 'Django'],
            level='Middle',
            education='Высшее образование',
            profile_complete=1
        )

        # Проверяем сообщение об успехе
        mock_message.answer.assert_called_once()
        called_args = mock_message.answer.call_args
        message_text = called_args[0][0]

        assert "🎉 Поздравляем! Ваш профиль успешно создан и заполнен!" in message_text
        assert "Python разработчик" in message_text
        assert "Москва" in message_text
        assert "100000" in message_text

        # Проверяем очистку состояния
        mock_state.clear.assert_called_once()
