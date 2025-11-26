import httpx
import asyncio
import logging
from typing import Optional, Dict, Any, List
from bot.config import settings


logger = logging.getLogger(__name__)

# Глобальный HTTP клиент
http_client: Optional[httpx.AsyncClient] = None


async def init_session():
    """
    Инициализация HTTP сессии для API HH.ru
    """
    global http_client
    
    try:
        http_client = httpx.AsyncClient(
            base_url="https://api.hh.ru",
            timeout=httpx.Timeout(30.0),  # Таймаут 30 секунд
            headers={
                "User-Agent": "HH-Bot/1.0 (compatible; bot)",
                "Accept": "application/json"
            }
        )
        logger.info("Сессия API HH.ru инициализирована успешно")
        return True
    except Exception as e:
        logger.error(f"Не удалось инициализировать сессию API HH.ru: {e}")
        raise


async def close_session():
    """
    Закрытие HTTP сессии
    """
    global http_client
    if http_client:
        await http_client.aclose()
        logger.info("Сессия API HH.ru закрыта")


async def search_vacancies(
    query: str, 
    area_id: Optional[int] = None, 
    salary: Optional[int] = None,
    experience: Optional[str] = None,  # Пример: 'noExperience', 'between1And3', 'between3And6', 'moreThan6'
    employment: Optional[str] = None,  # Пример: 'full', 'part', 'project', 'volunteer', 'probation'
    schedule: Optional[str] = None,   # Пример: 'fullDay', 'shift', 'flexible', 'remote', 'flyInFlyOut'
    page: int = 0,
    per_page: int = 20
) -> Dict[str, Any]:
    """
    Поиск вакансий на HH.ru
    """
    global http_client
    if not http_client:
        raise RuntimeError("Сессия API HH.ru не инициализирована. Вызовите init_session() сначала.")
    
    try:
        params = {
            "text": query,
            "page": page,
            "per_page": per_page
        }
        
        if area_id:
            params["area"] = area_id
        if salary:
            params["salary"] = salary
        if experience:
            params["experience"] = experience
        if employment:
            params["employment"] = employment
        if schedule:
            params["schedule"] = schedule

        start_time = asyncio.get_event_loop().time()
        response = await http_client.get("/vacancies", params=params)
        end_time = asyncio.get_event_loop().time()
        
        logger.info(f"Запрос к API HH.ru /vacancies: {response.url} - Статус: {response.status_code}, Время: {end_time - start_time:.2f}с")
        
        if response.status_code != 200:
            logger.error(f"Запрос к API HH.ru не удался со статусом {response.status_code}: {response.text}")
            response.raise_for_status()
        
        data = response.json()
        
        # Обработка и возврат вакансий
        processed_vacancies = []
        for item in data.get("items", []):
            vacancy_data = {
                "hh_vacancy_id": str(item.get("id")),
                "title": item.get("name", ""),
                "company": item.get("employer", {}).get("name") if item.get("employer") else "",
                "city": item.get("area", {}).get("name") if item.get("area") else "",
                "salary_from": item.get("salary", {}).get("from") if item.get("salary") else None,
                "salary_to": item.get("salary", {}).get("to") if item.get("salary") else None,
                "url": item.get("alternate_url", ""),
                "raw_data": item
            }
            processed_vacancies.append(vacancy_data)
        
        return {
            "vacancies": processed_vacancies,
            "found": data.get("found", 0),
            "pages": data.get("pages", 0),
            "page": data.get("page", 0)
        }
        
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса при поиске вакансий: {e}")
        raise
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка HTTP при поиске вакансий: {e}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка при поиске вакансий: {e}")
        raise


async def get_vacancy(vacancy_id: str) -> Optional[Dict[str, Any]]:
    """
    Получить подробную информацию о конкретной вакансии
    """
    global http_client
    if not http_client:
        raise RuntimeError("Сессия API HH.ru не инициализирована. Вызовите init_session() сначала.")
    
    try:
        start_time = asyncio.get_event_loop().time()
        response = await http_client.get(f"/vacancies/{vacancy_id}")
        end_time = asyncio.get_event_loop().time()
        
        logger.info(f"Запрос к API HH.ru /vacancies/{vacancy_id}: Статус: {response.status_code}, Время: {end_time - start_time:.2f}с")
        
        if response.status_code != 200:
            if response.status_code == 404:
                logger.info(f"Вакансия {vacancy_id} не найдена")
                return None
            logger.error(f"Запрос к API HH.ru не удался со статусом {response.status_code}: {response.text}")
            response.raise_for_status()
        
        item = response.json()
        
        return {
            "hh_vacancy_id": str(item.get("id")),
            "title": item.get("name", ""),
            "company": item.get("employer", {}).get("name") if item.get("employer") else "",
            "city": item.get("area", {}).get("name") if item.get("area") else "",
            "salary_from": item.get("salary", {}).get("from") if item.get("salary") else None,
            "salary_to": item.get("salary", {}).get("to") if item.get("salary") else None,
            "url": item.get("alternate_url", ""),
            "description": item.get("description", ""),
            "requirements": item.get("snippet", {}).get("requirement", ""),
            "responsibilities": item.get("snippet", {}).get("responsibility", ""),
            "raw_data": item
        }
        
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса получения вакансии {vacancy_id}: {e}")
        raise
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка HTTP получения вакансии {vacancy_id}: {e}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка получения вакансии {vacancy_id}: {e}")
        raise


async def get_employer(employer_id: str) -> Optional[Dict[str, Any]]:
    """
    Получить информацию о работодателе/компании
    """
    global http_client
    if not http_client:
        raise RuntimeError("Сессия API HH.ru не инициализирована. Вызовите init_session() сначала.")
    
    try:
        start_time = asyncio.get_event_loop().time()
        response = await http_client.get(f"/employers/{employer_id}")
        end_time = asyncio.get_event_loop().time()
        
        logger.info(f"Запрос к API HH.ru /employers/{employer_id}: Статус: {response.status_code}, Время: {end_time - start_time:.2f}с")
        
        if response.status_code != 200:
            if response.status_code == 404:
                logger.info(f"Работодатель {employer_id} не найден")
                return None
            logger.error(f"Запрос к API HH.ru не удался со статусом {response.status_code}: {response.text}")
            response.raise_for_status()
        
        return response.json()
        
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса получения работодателя {employer_id}: {e}")
        raise
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка HTTP получения работодателя {employer_id}: {e}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка получения работодателя {employer_id}: {e}")
        raise


async def get_areas() -> List[Dict[str, Any]]:
    """
    Получить список областей (городов и регионов) от HH.ru
    """
    global http_client
    if not http_client:
        raise RuntimeError("Сессия API HH.ru не инициализирована. Вызовите init_session() сначала.")
    
    try:
        start_time = asyncio.get_event_loop().time()
        response = await http_client.get("/areas")
        end_time = asyncio.get_event_loop().time()
        
        logger.info(f"Запрос к API HH.ru /areas: Статус: {response.status_code}, Время: {end_time - start_time:.2f}с")
        
        if response.status_code != 200:
            logger.error(f"Запрос к API HH.ru не удался со статусом {response.status_code}: {response.text}")
            response.raise_for_status()
        
        areas_data = response.json()
        
        # Плоский список областей для получения всех областей включая вложенные
        def flatten_areas(areas_list, parent_name=""):
            flattened = []
            for area in areas_list:
                full_name = f"{parent_name}/{area['name']}" if parent_name else area['name']
                flattened.append({
                    "id": area["id"],
                    "name": area["name"],
                    "parent_name": parent_name,
                    "full_name": full_name
                })
                
                # Добавление дочерних областей, если они существуют
                if "areas" in area and area["areas"]:
                    flattened.extend(flatten_areas(area["areas"], full_name))
            
            return flattened
        
        return flatten_areas(areas_data)
        
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса получения областей: {e}")
        raise
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка HTTP получения областей: {e}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка получения областей: {e}")
        raise


async def find_area_by_name(area_name: str) -> Optional[Dict[str, Any]]:
    """
    Найти область (город/регион) по названию
    """
    try:
        areas = await get_areas()
        
        # Точное совпадение сначала
        for area in areas:
            if area["name"].lower() == area_name.lower():
                return area
        
        # Частичное совпадение
        for area in areas:
            if area_name.lower() in area["name"].lower() or area["name"].lower() in area_name.lower():
                return area
        
        return None
    except Exception as e:
        logger.error(f"Ошибка поиска области по названию '{area_name}': {e}")
        raise