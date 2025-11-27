"""
Bot package for job search automation.
"""

from .config import settings
from .core import Bot

# Version of the package
__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

# Define what gets imported with `from bot import *`
__all__ = [
    "Bot",
    "settings",
    "__version__",
]

# Package initialization code
print(f"Initializing bot package version {__version__}")

# You can also import subpackages to make them available
# from . import db
# from . import services
# from . import handlers
