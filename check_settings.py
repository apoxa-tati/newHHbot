import os
print('CWD:', os.getcwd())
from bot.config import settings
print('Token:', repr(settings.tg_bot_api_key))