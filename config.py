"""
Конфигурация приложения InvixAI
"""
import os

# === API КЛЮЧИ ===
# Ключ для AITunnel API (OpenAI-совместимый)
AITUNNEL_API_KEY = os.getenv("AITUNNEL_API_KEY", "sk-aitunnel-7AFc5XtMGll6k60Lb3z3DlGpsJwYskf4")

# Базовый URL для AITunnel API
AITUNNEL_BASE_URL = os.getenv("AITUNNEL_BASE_URL", "https://api.aitunnel.ru/v1")

# Модель для использования
AI_MODEL = os.getenv("AI_MODEL", "kimi-k2.6")

# === НАСТРОЙКИ ПРИЛОЖЕНИЯ ===
APP_NAME = "InvixAI"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Автоматическая обработка инвойсов и пакинг-листов"

# === ПУТИ ===
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

CACHE_FILE = os.path.join(CACHE_DIR, "product_cache.json")

# === КУРСЫ ВАЛЮТ ===
# Будет обновляться автоматически, это значение по умолчанию
DEFAULT_USD_TO_RMB = 7.25  # 1 USD = 7.25 RMB (примерно)

# === НАСТРОЙКИ AI ===
AI_MAX_TOKENS = 2000
AI_TEMPERATURE = 0.3

# === НАСТРОЙКИ ПОИСКА ===
SEARCH_TIMEOUT = 15  # секунд
MAX_RETRIES = 3

# === КЭШИРОВАНИЕ ===
CACHE_ENABLED = True
CACHE_EXPIRY_DAYS = 30  # Кэш действителен 30 дней
