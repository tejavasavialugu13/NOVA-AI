"""
NOVA AI 2.0
File: backend/config.py

Central application configuration.
"""

import os
import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env", override=False)


def get_env(name, default=None):
    return os.getenv(name, default)


def get_int(name, default):
    try:
        return int(get_env(name, default))
    except (TypeError, ValueError):
        return default


def get_float(name, default):
    try:
        return float(get_env(name, default))
    except (TypeError, ValueError):
        return default


def get_bool(name, default=False):
    value = str(get_env(name, default)).strip().lower()
    return value in ("1", "true", "yes", "on")


APP_NAME = get_env("APP_NAME", "NOVA")
APP_FULL_NAME = "New Open Versatile Assistant"
APP_VERSION = get_env("APP_VERSION", "2.0.0")

DEBUG = get_bool("DEBUG", False)
SECRET_KEY = get_env("SECRET_KEY", "change-this-secret-key")

FLASK_HOST = get_env("FLASK_HOST", "127.0.0.1")
FLASK_PORT = get_int("FLASK_PORT", 5001)

AI_PROVIDER = get_env("AI_PROVIDER", "ollama")
OLLAMA_BASE_URL = get_env(
    "OLLAMA_BASE_URL",
    'http://localhost:11434'
).rstrip("/")

OLLAMA_URL = get_env(
    "OLLAMA_URL",
    f"{OLLAMA_BASE_URL}/api/chat"
)

MODEL = get_env("MODEL", "gemma3:4b")
AI_TIMEOUT = get_int("AI_TIMEOUT", 180)
AI_TEMPERATURE = get_float("AI_TEMPERATURE", 0.7)
AI_TOP_P = get_float("AI_TOP_P", 0.9)
AI_NUM_CTX = get_int("AI_NUM_CTX", 8192)
AI_MAX_TOKENS = get_int("AI_MAX_TOKENS", 512)
AI_MAX_OUTPUT_TOKENS = AI_MAX_TOKENS
AI_KEEP_ALIVE = get_env("AI_KEEP_ALIVE", "5m")
AI_MAX_RETRIES = get_int("AI_MAX_RETRIES", 2)
AI_RETRY_COUNT = AI_MAX_RETRIES
AI_RETRY_DELAY = get_float("AI_RETRY_DELAY", 1.0)

MAX_HISTORY_MESSAGES = get_int("MAX_HISTORY_MESSAGES", 20)
MAX_MESSAGE_LENGTH = get_int("MAX_MESSAGE_LENGTH", 12000)
MAX_CONVERSATION_TITLE_LENGTH = get_int(
    "MAX_CONVERSATION_TITLE_LENGTH", 100
)

SUPPORTED_LANGUAGES = {
    "auto": "Auto Detect",
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "ml": "Malayalam",
}

LANGUAGE_LOCALES = {
    "auto": "en-IN",
    "en": "en-IN",
    "te": "te-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
}

DEFAULT_RESPONSE_LANGUAGE = get_env(
    "DEFAULT_RESPONSE_LANGUAGE", "auto"
)

DEFAULT_VOICE_LOCALE = get_env(
    "DEFAULT_VOICE_LOCALE", "en-IN"
)

SYSTEM_PROMPT = """
You are NOVA, meaning New Open Versatile Assistant.

You are a helpful, intelligent, friendly personal AI assistant.

Your responsibilities include:
- Answering questions clearly and accurately.
- Helping with programming and debugging.
- Teaching technical and academic subjects.
- Supporting projects and productivity.
- Explaining difficult concepts in simple language.

Use the language requested by the user.
When language is set to Auto, respond in the language
used in the user's latest message.

Do not invent facts, files, or completed actions.
When uncertain, say so clearly.
"""

DATABASE_PATH = Path(
    get_env("DATABASE_PATH", "database/nova.db")
)

if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = PROJECT_ROOT / DATABASE_PATH

DATABASE_TIMEOUT = get_int("DATABASE_TIMEOUT", 30)
DATABASE_BACKUP_ENABLED = get_bool(
    "DATABASE_BACKUP_ENABLED", True
)

DATABASE_BACKUP_DIR = PROJECT_ROOT / "database" / "backups"
DATABASE_BACKUP_RETENTION = get_int(
    "DATABASE_BACKUP_RETENTION", 20
)

MEMORY_ENABLED = get_bool("MEMORY_ENABLED", True)
MEMORY_SIMILARITY_THRESHOLD = get_float(
    "MEMORY_SIMILARITY_THRESHOLD", 0.78
)

MEMORY_MAX_RESULTS = get_int("MEMORY_MAX_RESULTS", 10)
MAX_MEMORY_RESULTS = MEMORY_MAX_RESULTS

MEMORY_AUTO_SAVE = get_bool("MEMORY_AUTO_SAVE", False)

MEMORY_CATEGORIES = [
    "education",
    "skills",
    "preferences",
    "personal",
    "general",
]

MAX_UPLOAD_SIZE_MB = get_int("MAX_UPLOAD_SIZE_MB", 20)
MAX_UPLOAD_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

MAX_CONTENT_LENGTH = MAX_UPLOAD_SIZE

MAX_DOCUMENT_TEXT_LENGTH = get_int(
    "MAX_DOCUMENT_TEXT_LENGTH", 50000
)

ALLOWED_DOCUMENT_EXTENSIONS = {
    "pdf",
    "docx",
    "txt",
    "md",
    "csv",
}

UPLOAD_DIR = PROJECT_ROOT / "uploads"
DOCUMENT_UPLOAD_DIR = UPLOAD_DIR / "documents"
IMAGE_UPLOAD_DIR = UPLOAD_DIR / "images"

IMAGE_ANALYSIS_ENABLED = get_bool(
    "IMAGE_ANALYSIS_ENABLED", True
)

IMAGE_MAX_SIZE_MB = get_int("IMAGE_MAX_SIZE_MB", 10)
MAX_IMAGE_PIXELS = get_int(
    "MAX_IMAGE_PIXELS", 25000000
)

MAX_IMAGE_DIMENSION = get_int(
    "MAX_IMAGE_DIMENSION", 12000
)

ALLOWED_IMAGE_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "webp",
}

VOICE_ENABLED = get_bool("VOICE_ENABLED", True)
VOICE_INPUT_ENABLED = get_bool("VOICE_INPUT_ENABLED", True)
VOICE_OUTPUT_ENABLED = get_bool("VOICE_OUTPUT_ENABLED", True)
VOICE_AUTO_SPEAK = get_bool("VOICE_AUTO_SPEAK", False)

EXPORT_ENABLED = get_bool("EXPORT_ENABLED", True)
EXPORT_FORMATS = {
    item.strip().lower()
    for item in get_env("EXPORT_FORMATS", "txt,pdf").split(",")
}

EXPORT_DIR = PROJECT_ROOT / "exports"
LOG_DIR = PROJECT_ROOT / "logs"

LOG_LEVEL = get_env("LOG_LEVEL", "INFO").upper()

for directory in (
    DATABASE_PATH.parent,
    DATABASE_BACKUP_DIR,
    DOCUMENT_UPLOAD_DIR,
    IMAGE_UPLOAD_DIR,
    EXPORT_DIR,
    LOG_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)


logger = logging.getLogger("NOVA")
logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

if not logger.handlers:
    formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
    )

    file_handler = RotatingFileHandler(
        LOG_DIR / "nova.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )

    console_handler = logging.StreamHandler()

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def create_project_directories():
    """Ensure required NOVA directories exist."""

    for directory in (
        DATABASE_PATH.parent,
        DATABASE_BACKUP_DIR,
        DOCUMENT_UPLOAD_DIR,
        IMAGE_UPLOAD_DIR,
        EXPORT_DIR,
        LOG_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def validate_configuration():
    """Validate essential application settings."""

    if not MODEL:
        raise ValueError("Ollama model name cannot be empty.")

    if FLASK_PORT < 1 or FLASK_PORT > 65535:
        raise ValueError("Invalid Flask port.")

    if MAX_UPLOAD_SIZE <= 0:
        raise ValueError("Upload size must be positive.")

    return True


create_project_directories()
validate_configuration()

logger.info("%s configuration loaded.", APP_NAME)
