import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from bot.services import hh_service, openai_service


@pytest.mark.asyncio
async def test_hh_service_search_vacancies():
    """
    Тестирование поиска вакансий через HH сервис
    """
    # Мокаем HTTP клиент
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "items": [
            {
                "id": "123456",
                "name": "Тестовая вакансия",
                "employer": {"name": "Тестовая компания"},
                "area": {"name": "Москва"},
                "salary": {"from": 100000, "to": 150000},
                "alternate_url": "https://hh.ru/vacancy/123456"
            }
        ],
        "found": 1,
        "pages": 1,
        "page": 0
    }
    mock_client.get.return_value = mock_response

    # Временно заменяем клиент в hh_service
    original_client = hh_service.http_client
    hh_service.http_client = mock_client

    try:
        # Вызываем функцию поиска
        results = await hh_service.search_vacancies("тест", area_id=1)

        # Проверяем результаты
        assert "vacancies" in results
        assert len(results["vacancies"]) > 0
        assert results["vacancies"][0]["title"] == "Тестовая вакансия"
        assert results["vacancies"][0]["company"] == "Тестовая компания"
    finally:
        # Восстанавливаем оригинальный клиент
        hh_service.http_client = original_client


@pytest.mark.asyncio
async def test_openai_service_chat_completion():
    """
    Тестирование генерации ответа через OpenRouter
    """
    # Мокаем OpenRouter клиент
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message = MagicMock()
    mock_choice.message.content = "Тестовый ответ от модели"
    mock_response.choices = [mock_choice]

    # Мокируем асинхронный метод
    async def mock_create(*args, **kwargs):
        return mock_response

    mock_client.chat = MagicMock()
    mock_client.chat.completions = MagicMock()
    mock_client.chat.completions.create = mock_create

    # Временно заменяем клиент в openai_service
    original_client = openai_service.llm_client
    openai_service.llm_client = mock_client

    try:
        # Вызываем функцию генерации
        messages = [{"role": "user", "content": "Привет"}]
        result = await openai_service.chat_completion(messages)

        # Проверяем результат
        assert result == "Тестовый ответ от модели"
    finally:
        # Восстанавливаем оригинальный клиент
        openai_service.llm_client = original_client


@pytest.mark.asyncio
async def test_hh_service_get_areas():
    """
    Тестирование получения списка областей
    """
    # Мокаем HTTP клиент
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {
            "id": "1",
            "name": "Москва",
            "areas": [
                {
                    "id": "2",
                    "name": "Московская область",
                    "areas": []
                }
            ]
        }
    ]
    mock_client.get.return_value = mock_response

    # Временно заменяем клиент в hh_service
    original_client = hh_service.http_client
    hh_service.http_client = mock_client

    try:
        # Вызываем функцию получения областей
        areas = await hh_service.get_areas()

        # Проверяем, что список областей не пуст
        assert len(areas) > 0
        assert any(area["name"] == "Москва" for area in areas)
    finally:
        # Восстанавливаем оригинальный клиент
        hh_service.http_client = original_client