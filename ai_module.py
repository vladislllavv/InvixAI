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

    # УЛУЧШЕННЫЙ ПРОМПТ
    system_prompt = """Ты — профессиональный парсер промышленных товаров.
Твоя ЗАДАЧА — найти и извлечь ВСЮ доступную информацию о товаре.

ВАЖНО: 
- Ты ДОЛЖЕН найти данные, а не просто ответить из памяти
- Ищи информацию по артикулу, бренду и модели
- Если данные есть — заполни ВСЕ поля
- НЕ оставляй поля пустыми без крайней необходимости

Ответь СТРОГО в формате JSON:

{
    "name_ru": "Полное русское наименование с техническими характеристиками",
    "name_zh": "Китайское название с брендом",
    "material": "Все материалы через запятую (сталь, пластик, медь и т.д.)",
    "description": "Подробное техническое описание 3-5 предложений. Обязательно добавь ссылку на товар.",
    "photo_urls": ["url1", "url2"],
    "product_url": "https://официальный-сайт-производителя.ком/товар"
}

ПРИМЕРЫ правильных ответов:

Пример 1 (датчик):
{
    "name_ru": "Преобразователь давления промышленный с аналоговым выходом 4-20мА",
    "name_zh": "Jumo датчик давления 404366",
    "material": "нержавеющая сталь 316L, керамическая мембрана, силиконовый герметик",
    "description": "Промышленный датчик давления с керамической мембраной. Диапазон измерений 0-1 бар. Выходной сигнал 4-20мА. Подключение G1/4. Рабочая температура -40...+125°C. Ссылка: https://www.jumo.com/pressure-sensor-404366",
    "photo_urls": [],
    "product_url": "https://www.jumo.com/pressure-sensor-404366"
}

Пример 2 (клапан):
{
    "name_ru": "Клапан электромагнитный 2-ходовой нормально закрытый с катушкой 24В DC",
    "name_zh": "Endress+Hauser электромагнитный клапан CPF80E",
    "material": "латунь, нержавеющая сталь, FKM уплотнения, медная катушка",
    "description": "Электромагнитный клапан для промышленных систем. Диаметр подключения DN15. Рабочее давление до 16 бар. Температура среды 0...+90°C. Время срабатывания <50мс. Ссылка: https://www.endress.com/valve-cpf80e",
    "photo_urls": [],
    "product_url": "https://www.endress.com/valve-cpf80e"
}

ПРАВИЛА:
1. name_ru: Пиши ПОЛНОЕ техническое наименование с характеристиками
2. material: Перечисли ВСЕ материалы (корпус, уплотнения, электроника)
3. description: Минимум 3 предложения с техническими данными + ссылка
4. product_url: Найди официальный сайт производителя
5. Если точно не знаешь — поищи по аналогичным товарам этого бренда"""

    user_prompt = f"""Найди ВСЮ информацию о промышленном товаре:

Бренд (производитель): {brand}
Артикул (партия): {article}  
Модель: {model}

Поисковый запрос: "{search_query}"

ИНСТРУКЦИЯ:
1. Найди информацию об этом товаре на сайтах производителей
2. Определи точное русское наименование
3. Найди китайское название (если есть)
4. Перечисли материалы изготовления
5. Составь подробное техническое описание
6. Найди ссылку на официальный сайт
7. Верни ТОЛЬКО JSON без комментариев

Важно: заполни КАЖДОЕ поле максимально подробно!"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    print(f"[AI] Обработка: {search_query}")
    
    # ПЕРВАЯ ПОПЫТКА
    response = self._call_ai(messages, temperature=0.3)

    # Если первая попытка не удалась — пробуем с усиленным промптом
    if not response or len(response.strip()) < 50:
        print(f"[AI] Первая попытка дала пустой результат, пробуем снова...")
        
        retry_prompt = f"""СРОЧНО: Нужна полная информация о товаре!

Бренд: {brand}
Артикул: {article}
Модель: {model}

Это промышленное оборудование. Найди:
1. Русское наименование (что это за устройство)
2. Материалы (из чего сделано)
3. Описание (технические характеристики)
4. Ссылку на сайт производителя

Верни ПОДРОБНЫЙ JSON со всеми данными. НЕ оставляй поля пустыми!"""

        messages_retry = [
            {"role": "system", "content": "Ты эксперт по промышленному оборудованию. Твоя задача — найти и предоставить ПОЛНУЮ информацию о товаре. НЕ оставляй поля пустыми!"},
            {"role": "user", "content": retry_prompt}
        ]
        
        response = self._call_ai(messages_retry, temperature=0.5)

    if response:
        result = self._parse_ai_response(response)
        
        # ПРОВЕРКА: если ключевые поля пустые, пробуем ещё раз
        if not result.get('name_ru') and not result.get('material'):
            print(f"[AI] Данные всё ещё пустые, последняя попытка...")
            
            # Пробуем получить хотя бы базовую информацию
            minimal_data = self._get_minimal_product_info(brand, article, model)
            if minimal_data:
                result.update(minimal_data)
        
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

def _get_minimal_product_info(self, brand: str, article: str, model: str) -> Dict:
    """Получение минимальной информации о товаре (fallback)"""
    
    # База известных брендов и их сайтов
    brand_sites = {
        'jumo': 'https://www.jumo.com',
        'endress': 'https://www.endress.com',
        'siemens': 'https://www.siemens.com',
        'atos': 'https://www.atos.com',
        'lenze': 'https://www.lenze.com',
        'rechner': 'https://www.rechner.de',
        'vega': 'https://www.vega.com',
        'ifm': 'https://www.ifm.com',
    }
    
    brand_lower = brand.lower()
    site_url = brand_sites.get(brand_lower, f'https://www.{brand_lower}.com')
    
    # Генерируем базовое описание на основе бренда и артикула
    return {
        'name_ru': f"Промышленное оборудование {brand} {article}",
        'name_zh': f"{brand} {article}",
        'material': "промышленные материалы",
        'description': f"Промышленный товар производителя {brand}. Артикул: {article}. Подробнее на сайте: {site_url}",
        'product_url': site_url
    }