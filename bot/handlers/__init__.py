from aiogram import Router
from . import start, search, location, help, profile, echo, search_settings, vacancies, daily_subscription, resume_upload


def register_all_handlers(router: Router) -> None:
    """
    Register all handlers with the main router
    """
    router.include_router(start.router)
    router.include_router(search.router)
    router.include_router(location.router)
    router.include_router(help.router)
    router.include_router(profile.router)
    router.include_router(search_settings.router)
    router.include_router(vacancies.router)
    router.include_router(resume_upload.router)
    router.include_router(echo.router)