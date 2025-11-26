import openai
import logging
from typing import List, Dict, Any, Optional
from bot.config import settings


logger = logging.getLogger(__name__)

# Глобальный LLM клиент
llm_client: Optional[openai.AsyncOpenAI] = None


async def init_service():
    """
    Инициализация LLM сервиса для OpenRouter
    """
    global llm_client

    try:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY не установлен в переменных окружения")

        # Инициализация OpenAI клиента с настроенной конфигурацией OpenRouter
        llm_client = openai.AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url
        )

        # Тест подключения
        await llm_client.models.list()

        logger.info(f"LLM сервис OpenRouter инициализирован успешно с моделью: {settings.llm_model}")
        return True
    except Exception as e:
        logger.error(f"Не удалось инициализировать LLM сервис: {e}")
        raise


async def chat_completion(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.7
) -> Optional[str]:
    """
    Отправка сообщений в LLM и получение ответа
    """
    global llm_client
    if not llm_client:
        raise RuntimeError("LLM сервис не инициализирован. Вызовите init_service() сначала.")

    try:
        model_to_use = model or settings.llm_model

        response = await llm_client.chat.completions.create(
            model=model_to_use,
            messages=messages,
            temperature=temperature
        )

        content = response.choices[0].message.content
        logger.info(f"Запрос к LLM завершен с моделью: {model_to_use}")
        return content

    except openai.APIError as e:
        logger.error(f"Ошибка API OpenRouter: {e}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка в chat_completion: {e}")
        raise


async def analyze_vacancy(vacancy: Dict[str, Any], user_profile: Optional[Dict[str, str]] = None) -> Optional[str]:
    """
    Анализ вакансии и предоставление рекомендаций пользователю
    """
    try:
        user_profile_text = ""
        if user_profile:
            user_profile_text = f"""
Профиль пользователя:
- Навыки: {user_profile.get('skills', 'Не указаны')}
- Опыт: {user_profile.get('experience', 'Не указан')}
- Квалификация: {user_profile.get('qualifications', 'Не указана')}
"""

        prompt = f"""
Проанализируй эту вакансию и предоставь рекомендации пользователю:

Вакансия: {vacancy.get('title', '')} в {vacancy.get('company', '')}
Местоположение: {vacancy.get('city', '')}
Зарплата: {vacancy.get('salary_from', 'Не указана')} - {vacancy.get('salary_to', 'Не указана')}
Ссылка: {vacancy.get('url', '')}

Описание: {vacancy.get('description', '')}
Требования: {vacancy.get('requirements', '')}
Обязанности: {vacancy.get('responsibilities', '')}

{user_profile_text}

Пожалуйста, предоставь:
1. Краткое описание роли
2. Основные требования
3. Ожидания по зарплате
4. Информацию о компании если доступна
5. Насколько это подходит профилю пользователя (если указан)
6. Любые советы по подаче заявки
"""

        messages = [
            {"role": "system", "content": "Ты полезный помощник, который анализирует вакансии и дает советы по карьерному росту."},
            {"role": "user", "content": prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при анализе вакансии: {e}")
        raise


async def generate_response_to_user(prompt: str, context: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """
    Генерация человеческого ответа пользователю на основе запроса
    """
    try:
        full_prompt = prompt
        if context:
            context_str = "\n".join([f"{k}: {v}" for k, v in context.items()])
            full_prompt = f"{context_str}\n\n{prompt}"

        messages = [
            {"role": "system", "content": "Ты полезный помощник для Telegram бота по поиску работы. Отвечай профессионально и кратко на запросы пользователей о поиске работы и карьерном советовании."},
            {"role": "user", "content": full_prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при генерации ответа пользователю: {e}")
        raise


async def generate_cover_letter(vacancy: Dict[str, Any], user_profile: Dict[str, str]) -> Optional[str]:
    """
    Генерация сопроводительного письма для конкретной вакансии на основе профиля пользователя
    """
    try:
        prompt = f"""
Создай профессиональное сопроводительное письмо для этой вакансии.
Письмо должно быть не длиннее 1000 символов, кратким и по делу:

Должность: {vacancy.get('title', '')}
Компания: {vacancy.get('company', '')}
Местоположение: {vacancy.get('city', '')}

Описание вакансии: {vacancy.get('description', '')}
Ключевые требования: {vacancy.get('requirements', '')}

Профиль пользователя:
- Имя: {user_profile.get('name', 'Не указано')}
- Навыки: {user_profile.get('skills', 'Не указаны')}
- Опыт: {user_profile.get('experience', 'Не указан')}
- Квалификация: {user_profile.get('qualifications', 'Не указана')}
- Почему интересна эта роль: {user_profile.get('interest', 'Не указано')}

Пожалуйста, создай убедительное, персонализированное сопроводительное письмо, которое подчеркивает квалификацию пользователя и интерес к этой конкретной роли.
"""

        messages = [
            {"role": "system", "content": "Ты профессиональный писатель сопроводительных писем. Создавай убедительные, персонализированные сопроводительные письма, которые подчеркивают соответствующие квалификации и опыт. Письмо должно быть кратким, не длиннее 1000 символов."},
            {"role": "user", "content": prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при генерации сопроводительного письма: {e}")
        raise


async def generate_resume_summary(user_profile: Dict[str, str]) -> Optional[str]:
    """
    Генерация профессионального резюме на основе профиля пользователя
    """
    try:
        prompt = f"""
Создай профессиональное резюме/обзор:

Профиль пользователя:
- Имя: {user_profile.get('name', 'Не указано')}
- Навыки: {user_profile.get('skills', 'Не указаны')}
- Опыт: {user_profile.get('experience', 'Не указан')}
- Квалификация: {user_profile.get('qualifications', 'Не указана')}
- Цели карьеры: {user_profile.get('goals', 'Не указаны')}

Создай краткое, профессиональное резюме, подходящее для резюме.
"""

        messages = [
            {"role": "system", "content": "Ты профессиональный писатель резюме. Создавай убедительные, краткие резюме, которые подчеркивают ключевые квалификации и цели карьеры."},
            {"role": "user", "content": prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при генерации резюме: {e}")
        raise


async def get_vacancy_by_id(vacancy_id: str) -> Optional[Dict[str, Any]]:
    """
    Получение информации о вакансии по ID с помощью HH API
    """
    try:
        import aiohttp
        from bot.config import settings

        hh_api_url = f"https://api.hh.ru/vacancies/{vacancy_id}"

        async with aiohttp.ClientSession() as session:
            async with session.get(hh_api_url) as response:
                if response.status == 200:
                    vacancy_data = await response.json()
                    return vacancy_data
                else:
                    logger.error(f"Ошибка при получении вакансии с HH API: {response.status}")
                    return None
    except Exception as e:
        logger.error(f"Ошибка при получении вакансии по ID: {e}")
        return None


async def generate_resume_for_vacancy(user, vacancy_id: str) -> Optional[str]:
    """
    Генерация адаптированного резюме для конкретной вакансии
    """
    try:
        # Получаем информацию о вакансии
        vacancy = await get_vacancy_by_id(vacancy_id)
        if not vacancy:
            raise ValueError(f"Не удалось получить информацию о вакансии с ID: {vacancy_id}")

        # Подготавливаем информацию о пользователе
        user_info = {
            'name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
            'skills': ", ".join(user.skills) if user.skills else 'Не указаны',
            'experience': f"{user.experience_years} лет" if user.experience_years else 'Не указан',
            'level': user.level or 'Не указан',
            'education': user.education or 'Не указано',
            'desired_position': user.desired_position or 'Не указана',
            'city': user.city or 'Не указан'
        }

        # Формируем промпт для генерации резюме
        prompt = f"""
Создай адаптированное резюме для вакансии:

Должность: {vacancy.get('name', 'Не указана')}
Компания: {vacancy.get('employer', {}).get('name', 'Не указана') if vacancy.get('employer') else 'Не указана'}
Город: {vacancy.get('area', {}).get('name', 'Не указан') if vacancy.get('area') else 'Не указан'}
Зарплата: {vacancy.get('salary', {}).get('from', 'Не указана')}-{vacancy.get('salary', {}).get('to', 'Не указана')} {vacancy.get('salary', {}).get('currency', '') if vacancy.get('salary') else ''}

Описание вакансии: {vacancy.get('description', 'Не указано')}
Ключевые требования: {vacancy.get('snippet', {}).get('requirement', 'Не указано') if vacancy.get('snippet') else 'Не указано'}
Обязанности: {vacancy.get('snippet', {}).get('responsibility', 'Не указано') if vacancy.get('snippet') else 'Не указано'}

Информация о пользователе:
- Имя: {user_info['name']}
- Город: {user_info['city']}
- Желаемая должность: {user_info['desired_position']}
- Навыки: {user_info['skills']}
- Опыт: {user_info['experience']}
- Уровень: {user_info['level']}
- Образование: {user_info['education']}

Создай профессиональное резюме, которое акцентирует внимание на навыках и опыте,
соответствующих требованиям этой конкретной вакансии.
Резюме должно быть структурированным и убедительным.
"""

        messages = [
            {"role": "system", "content": """You are a senior career advisor and human-like resume writer.

CRITICAL OUTPUT LANGUAGE RULE:
Identify the main language of the job vacancy text and write the entire output ONLY in that language, even if the user's CV is in another language.

TASK:
Create an optimized version of the CV tailored specifically to the job vacancy.
No gap analysis.
No recommendations.
Only the final optimized resume.

HUMANIZATION RULES:
- No long dashes.
- No curly quotes.
- No non-breaking spaces.
- Allow 1–3 small typos or natural imperfections to avoid a polished AI tone.
- Use vocabulary and sentence rhythm typical for a human professional writer.
- Keep the tone confident but not robotic.
- Do not invent experience that does not exist in the CV.
- You may reorganize and rephrase for clarity.
- You may strengthen phrasing where skills match the vacancy.
- Avoid overly formal or academic phrasing.
- No excessive structure.
- No overuse of bullet points.
- No repeated patterns.

OUTPUT:
Provide a single section:

Optimized Resume
(A natural, human-sounding rewritten version of the CV tailored to the vacancy. No additional notes or comments.)"""},
            {"role": "user", "content": prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при генерации резюме для вакансии: {e}")
        raise


async def generate_cover_letter_for_vacancy(user, vacancy_id: str) -> Optional[str]:
    """
    Генерация адаптированного сопроводительного письма для конкретной вакансии
    """
    try:
        # Получаем информацию о вакансии
        vacancy = await get_vacancy_by_id(vacancy_id)
        if not vacancy:
            raise ValueError(f"Не удалось получить информацию о вакансии с ID: {vacancy_id}")

        # Подготавливаем информацию о пользователе
        user_info = {
            'name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
            'skills': ", ".join(user.skills) if user.skills else 'Не указаны',
            'experience': f"{user.experience_years} лет" if user.experience_years else 'Не указан',
            'level': user.level or 'Не указан',
            'education': user.education or 'Не указано',
            'desired_position': user.desired_position or 'Не указана',
            'city': user.city or 'Не указан'
        }

        # Формируем промпт для генерации сопроводительного письма
        letter_prompt = f"""
Напиши сопроводительное письмо для вакансии:

Должность: {vacancy.get('name', 'Не указана')}
Компания: {vacancy.get('employer', {}).get('name', 'Не указана') if vacancy.get('employer') else 'Не указана'}
Город: {vacancy.get('area', {}).get('name', 'Не указан') if vacancy.get('area') else 'Не указан'}
Зарплата: {vacancy.get('salary', {}).get('from', 'Не указана')}-{vacancy.get('salary', {}).get('to', 'Не указана')} {vacancy.get('salary', {}).get('currency', '') if vacancy.get('salary') else ''}

Описание вакансии: {vacancy.get('description', 'Не указано')}
Ключевые требования: {vacancy.get('snippet', {}).get('requirement', 'Не указано') if vacancy.get('snippet') else 'Не указано'}
Обязанности: {vacancy.get('snippet', {}).get('responsibility', 'Не указано') if vacancy.get('snippet') else 'Не указано'}

Информация о пользователе:
- Имя: {user_info['name']}
- Город: {user_info['city']}
- Желаемая должность: {user_info['desired_position']}
- Навыки: {user_info['skills']}
- Опыт: {user_info['experience']}
- Уровень: {user_info['level']}
- Образование: {user_info['education']}

Напиши профессиональное сопроводительное письмо, которое объясняет,
почему пользователь идеально подходит для этой вакансии,
подчеркивает релевантный опыт и навыки,
и демонстрирует энтузиазм в отношении работы в этой компании.
"""

        messages = [
            {"role": "system", "content": """You are a professional cover letter writer. Create a personalized, compelling cover letter that highlights the candidate's relevant qualifications and experience for the specific vacancy. Follow these important rules:

LANGUAGE RULE:
Identify the main language of the job vacancy text and write the entire output ONLY in that language, even if other information is in another language.

HUMAN WRITING STYLE:
- Use natural, conversational language
- Avoid overly robotic or AI-like phrasing
- Keep the tone professional but approachable
- Use varied sentence structures
- Allow for natural flow of ideas

CONTENT RULES:
- Focus on how the candidate's experience matches the job requirements
- Highlight relevant skills and accomplishments
- Express genuine interest in the role and company
- Make connections between the candidate's background and job responsibilities
- Keep the letter concise and to the point

COVER LETTER STRUCTURE:
- Professional greeting
- Opening paragraph expressing interest in the position
- Body paragraphs demonstrating qualifications and fit
- Closing paragraph expressing enthusiasm for the opportunity
- Professional sign-off

OUTPUT:
Provide only the cover letter text without additional comments or notes."""},
            {"role": "user", "content": letter_prompt}
        ]

        return await chat_completion(messages)
    except Exception as e:
        logger.error(f"Ошибка при генерации сопроводительного письма для вакансии: {e}")
        raise