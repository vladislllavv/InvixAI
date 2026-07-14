"""
AI модуль для обогащения данных о товарах
ПАКЕТНАЯ ОБРАБОТКА — как Kimi AI (вся таблица сразу)
"""
import json
import re
import time
import hashlib
from typing import Dict, List, Optional
from threading import Lock

import requests

import config

class ProductEnricher:
    """Обогатитель данных — ПАКЕТНАЯ ОБРАБОТКА как Kimi AI"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.AITUNNEL_API_KEY
        self.base_url = base_url or config.AITUNNEL_BASE_URL
        self.model = config.AI_MODEL
        self.cache = {}
        self.cache_lock = Lock()
        self.processed_count = 0
        self.total_count = 0
        self.session = requests.Session()

    def _get_cache_key(self, brand: str, article: str, model: str) -> str:
        key = f"{brand}_{article}_{model}"
        return hashlib.md5(key.encode()).hexdigest()

    def _load_cache(self):
        try:
            with open(config.CACHE_FILE, 'r', encoding='utf-8') as f:
                self.cache = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.cache = {}

    def _save_cache(self):
        try:
            with open(config.CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[AI] Ошибка сохранения кэша: {e}")

    def _check_cache(self, cache_key: str) -> Optional[Dict]:
        if not config.CACHE_ENABLED:
            return None
        with self.cache_lock:
            return self.cache.get(cache_key)

    def _update_cache(self, cache_key: str, data: Dict):
        if config.CACHE_ENABLED:
            with self.cache_lock:
                self.cache[cache_key] = data

    def _call_ai(self, messages: list, temperature: float = 0.3, timeout: int = 120) -> Optional[str]:
        """Вызов AI API с увеличенным таймаутом для пакетной обработки"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 4000  # Увеличиваем для больших ответов
        }

        try:
            response = self.session.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout
            )

            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                print(f"[AI] Ошибка API: {response.status_code}")
                return None

        except Exception as e:
            print(f"[AI] Ошибка запроса: {e}")
            return None

    def _parse_batch_response(self, response: str) -> List[Dict]:
        """Парсинг ответа с данными для ВСЕХ товаров"""
        results = []
        
        try:
            # Ищем все JSON объекты в ответе
            json_objects = re.findall(r'\{[^{}]*"name_ru"[^{}]*\}', response, re.DOTALL)
            
            for json_str in json_objects:
                try:
                    data = json.loads(json_str)
                    results.append({
                        'name_ru': data.get('name_ru', ''),
                        'name_zh': data.get('name_zh', ''),
                        'material': data.get('material', ''),
                        'description': data.get('description', ''),
                        'photo_urls': data.get('photo_urls', []),
                        'product_url': data.get('product_url', '')
                    })
                except:
                    continue
                    
        except Exception as e:
            print(f"[AI] Ошибка парсинга пакетного ответа: {e}")
        
        return results

    def enrich_products(self, products: list, progress_callback=None) -> list:
        """
        ПАКЕТНАЯ ОБРАБОТКА ВСЕХ ТОВАРОВ СРАЗУ
        Как Kimi AI — видит всю таблицу целиком
        """
        self._load_cache()
        self.total_count = len(products)
        
        print(f"[AI] Начинаю пакетную обработку {len(products)} товаров...")
        
        # Формируем список товаров для отправки AI
        products_text = []
        for i, product in enumerate(products, 1):
            cached = self._check_cache(self._get_cache_key(product.brand, product.article, product.model))
            if cached:
                print(f"[AI] Товар {i} взят из кэша: {product.brand} {product.article}")
                continue
                
            products_text.append(f"""
Товар #{i}:
Бренд: {product.brand}
Артикул: {product.article}
Модель: {product.model}
Количество: {getattr(product, 'quantity', 'N/A')}
Цена: {getattr(product, 'price', 'N/A')}
---""")

        if not products_text:
            print("[AI] Все товары уже в кэше!")
            return products

        # МАКСИМАЛЬНО ПОДРОБНЫЙ ПРОМПТ (как в чате с Kimi AI)
        system_prompt = """# РОЛЬ
Ты — профессиональный AI-аналитик промышленного оборудования.
Твоя задача — заполнить таблицу Excel данными КАЧЕСТВЕННО и ПОДРОБНО.

# ТРЕБОВАНИЯ
1. ЗАПОЛНИ ВСЕ поля для КАЖДОГО товара
2. НЕ оставляй пустых ячеек
3. НЕ пиши "промышленное оборудование" — пиши КОНКРЕТНЫЙ тип
4. ВСЕГДА указывай материалы (нержавеющая сталь, пластик, медь и т.д.)
5. ВСЕГДА добавляй ссылку на официальный сайт
6. Пиши четкие русские наименования с техническими характеристиками

# СТРУКТУРА ОТВЕТА
Для КАЖДОГО товара верни JSON в формате:

{
    "name_ru": "КОНКРЕТНОЕ наименование с характеристиками",
    "name_zh": "Китайское название",
    "material": "Все материалы через запятую",
    "description": "Подробное описание 2-3 предложения + Ссылка: https://...",
    "photo_urls": [],
    "product_url": "https://официальный-сайт.com"
}

# ПРИМЕРЫ ПРАВИЛЬНЫХ ОТВЕТОВ (как Kimi AI):

## Пример 1: Датчик давления
{
    "name_ru": "Преобразователь давления Jumo 404393/000-419-405-770-60-25-005/000, керамическая мембрана, 0-1 бар, 4-20мА",
    "name_zh": "Jumo 404393 压力传感器",
    "material": "нержавеющая сталь AISI 316L, керамическая мембрана, PEEK корпус, электронные компоненты",
    "description": "Преобразователь давления Jumo для измерения давления жидкостей и газов в промышленных системах. Керамическая мембрана обеспечивает высокую точность измерений. Выходной сигнал 4-20мА, подключение G1/4. Ссылка: https://www.jumo.com/ru/products/pressure-sensors",
    "photo_urls": [],
    "product_url": "https://www.jumo.com/ru/products/pressure-sensors"
}

## Пример 2: Датчик уровня
{
    "name_ru": "Емкостный датчик уровня Endress+Hauser NCS-11/100-PNP/X/X/X, бесконтактный",
    "name_zh": "Endress+Hauser NCS-11 液位传感器",
    "material": "нержавеющая сталь AISI 316L, PEEK, PTFE уплотнения, электроника",
    "description": "Емкостный датчик уровня Endress+Hauser для контроля уровня жидкостей и сыпучих материалов. Бесконтактное измерение, надежность. Ссылка: https://www.endress.com/ru/products/level-measurement",
    "photo_urls": [],
    "product_url": "https://www.endress.com/ru/products/level-measurement"
}

## Пример 3: Гидравлический клапан
{
    "name_ru": "Пропорциональный гидравлический клапан Atos HMP-013/100, управление потоком",
    "name_zh": "Atos HMP-013 液压阀",
    "material": "сталь, чугун, уплотнения NBR/FKM, латунь, электронные компоненты",
    "description": "Пропорциональный гидравлический клапан Atos для управления потоком рабочей жидкости в гидравлических системах. Точное управление, надежность. Ссылка: https://www.atos.com/ru/catalogue/hydraulic-valves",
    "photo_urls": [],
    "product_url": "https://www.atos.com/ru/catalogue/hydraulic-valves"
}

## Пример 4: Частотный преобразователь
{
    "name_ru": "Преобразователь частоты Yaskawa CIMR-TW4V005JNA, 0.75 кВт, 380В, 3-фазный",
    "name_zh": "Yaskawa CIMR-TW4V005JNA 变频器",
    "material": "алюминиевый радиатор, стальной корпус, электронные компоненты, медные шины",
    "description": "Частотный преобразователь Yaskawa для управления электродвигателями. Энергосбережение, плавный пуск и остановка. Ссылка: https://www.yaskawa-global.com/products/drives",
    "photo_urls": [],
    "product_url": "https://www.yaskawa-global.com/products/drives"
}

## Пример 5: Энкодер
{
    "name_ru": "Поворотный энкодер Eltra ER63D3600S5L8S3PR, 3600 импульсов/оборот",
    "name_zh": "Eltra ER63D3600S5L8S3PR 编码器",
    "material": "алюминиевый корпус, стальной вал, оптические компоненты, электроника",
    "description": "Поворотный инкрементальный энкодер Eltra для измерения угла поворота и скорости вращения вала. Высокая точность, надежность. Ссылка: https://www.eltra.it/products/encoders",
    "photo_urls": [],
    "product_url": "https://www.eltra.it/products/encoders"
}

## Пример 6: Электропривод
{
    "name_ru": "Электропривод ARI-Premio 2,2kN 230V 50/60Hz 0,38/0,45 mm/s, линейный",
    "name_zh": "ARI-Premio 电动执行器",
    "material": "алюминиевый корпус, стальные шестерни, медные обмотки, электроника",
    "description": "Электропривод ARI-Armaturen для управления запорной арматурой. Линейное движение, усилие 2.2 кН. Ссылка: https://www.ari-armaturen.com/ru/products/actuators",
    "photo_urls": [],
    "product_url": "https://www.ari-armaturen.com/ru/products/actuators"
}

## Пример 7: Мотор-редуктор
{
    "name_ru": "Мотор-редуктор Lenze G50AH063M VBR000, 0.12 кВт, червячный",
    "name_zh": "Lenze G50AH063M 电机减速机",
    "material": "алюминиевый корпус, стальной вал, медные обмотки, чугунный редуктор",
    "description": "Мотор-редуктор Lenze для привода механизмов. Червячная передача, компактность. Ссылка: https://www.lenze.com/ru/products/gear-units",
    "photo_urls": [],
    "product_url": "https://www.lenze.com/ru/products/gear-units"
}

# ПРАВИЛА ЗАПОЛНЕНИЯ

## name_ru (Наименование на русском)
ФОРМАТ: "[Тип оборудования] [Бренд] [Модель/Артикул] [Ключевые характеристики]"

ТИПЫ ОБОРУДОВАНИЯ (используй КОНКРЕТНЫЕ):
- Преобразователь давления (для датчиков давления)
- Датчик уровня (для датчиков уровня)
- Измерительный кабель (для кабелей)
- Преобразователь частоты (для частотников)
- Гидравлический клапан (для клапанов)
- Поворотный энкодер (для энкодеров)
- Электропривод (для приводов арматуры)
- Мотор-редуктор (для редукторов)
- Контроллер (для контроллеров)
- Датчик температуры (для термодатчиков)

НЕЛЬЗЯ:
❌ "Промышленное оборудование"
❌ "Промышленный товар"
❌ "Оборудование"

МОЖНО И НУЖНО:
✅ "Преобразователь давления Jumo 404393"
✅ "Датчик уровня Endress+Hauser NCS-11"
✅ "Гидравлический клапан Atos HMP-013"

## material (Материалы)
ВСЕГДА указывай 3-5 материалов:
- Корпус: нержавеющая сталь AISI 316L, алюминий, чугун, пластик PEEK/ABS
- Уплотнения: FKM (Viton), NBR, EPDM, PTFE (тефлон), силикон
- Мембрана: керамика, нержавеющая сталь, Hastelloy
- Электроника: медные контакты, электронные компоненты
- Вал: сталь, нержавеющая сталь

ПРИМЕРЫ:
- "нержавеющая сталь AISI 316L, керамическая мембрана, PEEK корпус, электронные компоненты"
- "алюминиевый корпус, стальной вал, медные обмотки, чугунный редуктор"
- "сталь, чугун, уплотнения NBR/FKM, латунь"

## description (Описание)
СТРУКТУРА (2-3 предложения + ссылка):
1. Что это и применение: "Преобразователь давления Jumo для измерения давления жидкостей и газов"
2. Ключевые характеристики: "Керамическая мембрана, выход 4-20мА, подключение G1/4"
3. Ссылка: "Ссылка: https://www.jumo.com/ru"

## product_url (Ссылка)
ВСЕГДА указывай рабочую ссылку:
- Приоритет: российский сайт (.ru)
- Или международный (.com)
- Только официальные сайты производителей

БАЗА САЙТОВ:
- Jumo: https://www.jumo.com/ru
- Endress+Hauser: https://www.endress.com/ru
- Siemens: https://www.siemens.com/ru
- Atos: https://www.atos.com/ru
- Burkert: https://www.burkert.ru
- Rexroth: https://www.boschrexroth.com/ru
- ARI-Armaturen: https://www.ari-armaturen.com/ru
- Grundfos: https://www.grundfos.com/ru
- Lenze: https://www.lenze.com/ru
- Yaskawa: https://www.yaskawa-global.com
- Eltra: https://www.eltra.it
- IFM: https://www.ifm.com
- Vega: https://www.vega.com/ru

# ФИНАЛЬНАЯ ПРОВЕРКА

Перед отправкой проверь КАЖДЫЙ товар:
✅ name_ru содержит конкретный тип (не "промышленное оборудование"!)
✅ material содержит 3-5 материалов
✅ description содержит 2-3 предложения + ссылку
✅ product_url начинается с https://
✅ Все поля заполнены (кроме photo_urls)

Теперь обработай ВСЕ товары и верни JSON массив с данными для каждого товара!"""

        # Формируем текст с товарами
        all_products = "\n\n".join(products_text)
        
        user_prompt = f"""ОБРАБОТАЙ ВСЕ товары из списка ниже.
Для КАЖДОГО товара заполни ВСЕ поля как в примерах выше.

СПИСОК ТОВАРОВ:
{all_products}

Верни JSON массив с данными для всех товаров в том же порядке!"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        print(f"[AI] Отправляю {len(products)} товаров на обработку...")
        
        # Вызываем AI для пакетной обработки
        response = self._call_ai(messages, temperature=0.3, timeout=180)

        if response:
            print("[AI] Получен ответ, парсинг...")
            results = self._parse_batch_response(response)
            
            if len(results) != len(products):
                print(f"[AI] ВНИМАНИЕ: Получено {len(results)} ответов вместо {len(products)}")
            
            # Применяем результаты к товарам
            result_idx = 0
            for i, product in enumerate(products):
                cached = self._check_cache(self._get_cache_key(product.brand, product.article, product.model))
                if cached:
                    # Используем кэш
                    product.name_ru = cached.get('name_ru', '')
                    product.name_zh = cached.get('name_zh', '')
                    product.material = cached.get('material', '')
                    product.description = cached.get('description', '')
                    product.photo_urls = cached.get('photo_urls', [])
                    
                    # Добавляем ссылку в описание
                    if cached.get('product_url') and cached.get('product_url') not in product.description:
                        if product.description:
                            product.description += f"\n\nСсылка: {cached.get('product_url')}"
                        else:
                            product.description = f"Ссылка: {cached.get('product_url')}"
                    continue
                
                if result_idx < len(results):
                    ai_data = results[result_idx]
                    
                    product.name_ru = ai_data.get('name_ru', '')
                    product.name_zh = ai_data.get('name_zh', '')
                    product.material = ai_data.get('material', '')
                    product.description = ai_data.get('description', '')
                    product.photo_urls = ai_data.get('photo_urls', [])
                    
                    # Добавляем ссылку в описание
                    product_url = ai_data.get('product_url', '')
                    if product_url and product_url not in product.description:
                        if product.description:
                            product.description += f"\n\nСсылка: {product_url}"
                        else:
                            product.description = f"Ссылка: {product_url}"
                    
                    # Кэшируем
                    self._update_cache(
                        self._get_cache_key(product.brand, product.article, product.model),
                        ai_data
                    )
                    
                    result_idx += 1
                    self.processed_count += 1
                    
                    if progress_callback:
                        progress_callback(
                            i + 1, 
                            self.total_count, 
                            f"Обработано: {product.brand} {product.article}"
                        )
                else:
                    print(f"[AI] Не хватает данных для товара #{i+1}")
            
            self._save_cache()
            print(f"[AI] Обработка завершена! Обработано: {self.processed_count}")
            return products
        else:
            print("[AI] Не удалось получить ответ от AI!")
            return products