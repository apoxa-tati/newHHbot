import os
print('Current working directory:', os.getcwd())
from dotenv import load_dotenv
load_dotenv()
print('TG_BOT_API_KEY after load_dotenv():', repr(os.environ.get('TG_BOT_API_KEY')))

# Now test if Pydantic can see it
from pydantic_settings import BaseSettings, SettingsConfigDict

class TestSettings(BaseSettings):
    tg_bot_api_key: str = 'default_value'
    model_config = SettingsConfigDict(extra='ignore')

test_settings = TestSettings()
print('Value from Pydantic settings:', repr(test_settings.tg_bot_api_key))