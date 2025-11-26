import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

class TestSettings(BaseSettings):
    tg_bot_api_key: str = 'default'
    database_url: str = 'default_db'
    llm_api_key: str = 'default_key'
    llm_base_url: str = 'default_url'
    llm_model: str = 'default_model'
    log_level: str = 'INFO'
    env: str = 'dev'

    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

s = TestSettings()
print('From pydantic settings:', s.tg_bot_api_key)
print('From os.environ:', os.environ.get('TG_BOT_API_KEY'))