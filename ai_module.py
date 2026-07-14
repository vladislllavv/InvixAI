"""
AI модуль для обогащения данных о товарах
Использует AITunnel API (OpenAI-совместимый)
"""
import json
import re
import time
import hashlib
from typing import Dict, List, Optional
from dataclasses import asdict

import requests

import config


class ProductEnricher:
    """Обогатитель данных о товарах с помощью AI"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.AITUNNEL_API_KEY
        self.base_url = base_url or config.AITUNNEL_BASE_URL
        self.model = config.AI_MODEL
        self.cache = {}  # Кэш результатов
        self.processed_count = 0
        self.total_count = 0

    def _get_cache_key(self, brand: str, article: str, model: str) -> str:
        """Генерация ключа кэша"""
        key = f"{brand}_{article}_{model}"
        return hashlib.md5(key.encode()).hexdigest()

    def _load_cache(self):
        """Загрузка кэша из файла"""
        try:
            with open(config.CACHE_FILE, 'r', encoding='utf-8') as f:
                self.cache = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.cache = {}

    def _save_cache(self):
        """Сохранение кэша в файл"""
        try:
            with open(config.CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[AI] Ошибка сохранения кэша: {e}")

    def _check_cache(self, cache_key: str) -> Optional[Dict]:
        """Проверка наличия данных в кэше"""
        if not config.CACHE_ENABLED:
            return None
        return self.cache.get(cache_key)

    def _update_cache(self, cache_key: str, data: Dict):
        """Обновление кэша"""
        if config.CACHE_ENABLED:
            self.cache[cache_key] = data
            self._save_cache()

    def _call_ai(self, messages: list, temperature: float = 0.3) -> Optional[str]:
        """Вызов AI API через AITunnel"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": config.AI_MAX_TOKENS
        }

        for attempt in range(config.MAX_RETRIES):
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=config.SEARCH_TIMEOUT
                )

                if response.status_code == 200:
                    result = response.json()
                    return result['choices'][0]['message']['content']
                else:
                    print(f"[AI] Ошибка API (попытка {attempt + 1}): {response.status_code} - {response.text[:200]}")
                    time.sleep(2 ** attempt)  # Экспоненциальная задержка

            except requests.exceptions.Timeout:
                print(f"[AI] Таймаут (попытка {attempt + 1})")
                time.sleep(2 ** attempt)
            except Exception as e:
                print(f"[AI] Ошибка запроса (попытка {attempt + 1}): {e}")
                time.sleep(2 ** attempt)

        return None

    def _parse_ai_response(self, response: str) -> Dict:
        """Парсинг ответа AI в структурированные данные"""
        result = {
            'name_ru': '',
            'name_zh': '',
            'material': '',
            'description': '',
            'photo_urls': [],
            'product_url': ''
        }

        if not response:
            return result

        try:
            # Пытаемся найти JSON в ответе
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                result['name_ru'] = data.get('name_ru', data.get('russian_name', ''))
                result['name_zh'] = data.get('name_zh', data.get('chinese_name', ''))
                result['material'] = data.get('material', '')
                result['description'] = data.get('description', '')
                result['photo_urls'] = data.get('photo_urls', data.get('photos', []))
                result['product_url'] = data.get('product_url', data.get('url', ''))
            else:
                # Если JSON не найден, парсим текст
                lines = response.split('\n')
                for line in lines:
                    line = line.strip()
                    if line.startswith('Наименование (RU):') or line.startswith('Русское название:'):
                        result['name_ru'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Наименование (ZH):') or line.startswith('Китайское название:'):
                        result['name_zh'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Материал:'):
                        result['material'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Описание:'):
                        result['description'] = line.split(':', 1)[1].strip()
                    elif line.startswith('URL:') or line.startswith('Ссылка:'):
                        result['product_url'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Фото:') or line.startswith('Photos:'):
                        urls = line.split(':', 1)[1].strip()
                        result['photo_urls'] = [u.strip() for u in urls.split(',') if u.strip()]

        except Exception as e:
            print(f"[AI] Ошибка парсинга ответа: {e}")

        return result

    def enrich_product(self, brand: str, article: str, model: str) -> Dict:
        """Обогащение данных об одном товаре"""
        cache_key = self._get_cache_key(brand, article, model)

        # Проверяем кэш
        cached = self._check_cache(cache_key)
        if cached:
            print(f"[AI] Кэш hit: {brand} {article}")
            return cached

        # Формируем поисковый запрос
        search_query = f"{brand} {article} {model}".strip()

        # Промпт для AI
        system_prompt = """Ты — эксперт по промышленному оборудованию. 
Твоя задача — найти информацию о промышленном товаре и вернуть структурированные данные.

Ответь СТРОГО в формате JSON:
{
    "name_ru": "Русское наименование товара (технический перевод)",
    "name_zh": "Китайское наименование товара",
    "material": "Материалы изготовления (через запятую)",
    "description": "Краткое техническое описание на русском языке. Добавь ссылку на товар если знаешь.",
    "photo_urls": [],
    "product_url": "URL страницы товара на официальном сайте или каталоге"
}

Правила:
- name_ru: точный технический перевод (например: "Преобразователь давления", "Емкостный датчик уровня")
- name_zh: китайское название с указанием бренда
- material: перечисли основные материалы (нержавеющая сталь, пластик, электронные компоненты и т.д.)
- description: 2-3 предложения с техническими характеристиками
- Если не уверен в данных — оставь пустую строку, НЕ придумывай"""

        user_prompt = f"""Найди информацию о товаре:
Бренд: {brand}
Артикул: {article}
Модель: {model}

Верни только JSON без дополнительных комментариев."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        print(f"[AI] Обработка: {search_query}")
        response = self._call_ai(messages, temperature=config.AI_TEMPERATURE)

        if response:
            result = self._parse_ai_response(response)
            # Добавляем метаданные
            result['search_query'] = search_query
            result['brand'] = brand
            result['article'] = article
            result['model'] = model

            # Кэшируем результат
            self._update_cache(cache_key, result)

            self.processed_count += 1
            return result
        else:
            print(f"[AI] Не удалось получить данные для: {search_query}")
            return {
                'name_ru': '',
                'name_zh': '',
                'material': '',
                'description': '',
                'photo_urls': [],
                'product_url': '',
                'search_query': search_query,
                'brand': brand,
                'article': article,
                'model': model
            }

    def enrich_products(self, products: list, progress_callback=None) -> list:
        """Обогащение списка товаров"""
        self._load_cache()
        self.total_count = len(products)
        self.processed_count = 0

        enriched = []
        for i, product in enumerate(products):
            # Обновляем прогресс
            if progress_callback:
                progress_callback(i + 1, self.total_count, f"Обработка: {product.brand} {product.article}")

            # Получаем AI-данные
            ai_data = self.enrich_product(product.brand, product.article, product.model)

            # Обновляем продукт
            product.name_ru = ai_data.get('name_ru', '')
            product.name_zh = ai_data.get('name_zh', '')
            product.material = ai_data.get('material', '')
            product.description = ai_data.get('description', '')
            product.photo_urls = ai_data.get('photo_urls', [])

            # Добавляем ссылку в описание если есть
            product_url = ai_data.get('product_url', '')
            if product_url and product_url not in product.description:
                if product.description:
                    product.description += f"\n\nСсылка на товар: {product_url}"
                else:
                    product.description = f"Ссылка на товар: {product_url}"

            enriched.append(product)

            # Небольшая задержка чтобы не перегружать API
            time.sleep(0.5)

        self._save_cache()
        return enriched
