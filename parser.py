"""
Модуль парсинга Excel файлов (Invoice, Packing List, Contract)
"""
import pandas as pd
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class ProductItem:
    """Структура данных товара"""
    # Из Invoice
    brand: str = ""                           # Торговая марка
    article: str = ""                         # Артикул (краткий)
    model: str = ""                           # Полная модель
    quantity: int = 0                         # Количество
    unit: str = "шт"                          # Единица измерения
    unit_price_rmb: float = 0.0               # Цена за штуку в RMB
    total_rmb: float = 0.0                    # Общая сумма в RMB
    currency: str = "RMB"                     # Валюта

    # Из Packing List
    gross_weight: float = 0.0                 # Вес брутто (кг)
    net_weight: float = 0.0                   # Вес нетто (кг)
    dimensions: str = ""                      # Размеры упаковки
    box_no: int = 0                           # Номер коробки

    # AI-обогащённые данные
    name_ru: str = ""                         # Наименование на русском
    name_zh: str = ""                         # Китайское наименование
    photo_urls: List[str] = field(default_factory=list)   # Ссылки на фото
    material: str = ""                        # Материал
    description: str = ""                     # Описание со ссылками
    unit_price_usd: float = 0.0               # Цена за штуку в USD
    total_usd: float = 0.0                    # Общая сумма в USD

    # Вспомогательные
    raw_code: str = ""                        # Исходный код товара
    search_query: str = ""                    # Поисковый запрос


class ExcelParser:
    """Парсер Excel файлов инвойсов и пакинг-листов"""

    # Распознаваемые листы
    INVOICE_SHEETS = ['invoice', 'инвойс', '发票', '发     票']
    PACKING_SHEETS = ['packing', 'пакинг', 'packing list', '装箱单', '装  箱  单']
    CONTRACT_SHEETS = ['contract', 'контракт', '合约', '合同']

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.wb = None
        self.sheet_names = []
        self._load_workbook()

    def _load_workbook(self):
        """Загрузка Excel файла"""
        try:
            self.wb = pd.ExcelFile(self.filepath)
            self.sheet_names = self.wb.sheet_names
            print(f"[Parser] Загружен файл: {self.filepath}")
            print(f"[Parser] Листы: {self.sheet_names}")
        except Exception as e:
            raise ValueError(f"Ошибка загрузки файла: {e}")

    def detect_sheet_type(self, sheet_name: str) -> str:
        """Определение типа листа"""
        name_lower = sheet_name.lower().strip()

        for key in self.INVOICE_SHEETS:
            if key in name_lower:
                return 'invoice'
        for key in self.PACKING_SHEETS:
            if key in name_lower:
                return 'packing'
        for key in self.CONTRACT_SHEETS:
            if key in name_lower:
                return 'contract'

        # Анализ содержимого если по имени не определилось
        try:
            df = pd.read_excel(self.wb, sheet_name=sheet_name, header=None)
            content = str(df.values)

            if 'INVOICE' in content or '发票' in content or '货物名称' in content:
                return 'invoice'
            elif 'PACKING' in content or '装箱' in content or 'G.W.' in content:
                return 'packing'
            elif 'CONTRACT' in content or '合约' in content:
                return 'contract'
        except:
            pass

        return 'unknown'

    def _find_header_row(self, df: pd.DataFrame, keywords: list) -> Optional[int]:
        """Поиск строки с заголовками по ключевым словам"""
        for i, row in df.iterrows():
            row_text = ' '.join([str(v) for v in row.values if pd.notna(v)])
            for keyword in keywords:
                if keyword in row_text:
                    return i
        return None

    def _extract_products_from_code(self, code: str) -> tuple:
        """Извлечение артикула и бренда из кода товара

        Форматы:
        - '№ S124811_Jumo' → ('S124811', 'Jumo')
        - '№S125841_Endress' → ('S125841', 'Endress')
        - 'U124911_Atos' → ('U124911', 'Atos')
        - '№ S126654 _AVITEQ' → ('S126654', 'AVITEQ')
        """
        code = code.replace('№', '').strip()

        # Убираем лишние слова
        code = code.replace('- order', '').replace('-order', '').strip()

        # Разбиваем по подчёркиванию
        parts = code.split('_')

        if len(parts) >= 2:
            article = parts[0].strip()
            brand = parts[1].strip()
            return article, brand

        return code, "Unknown"

    def parse_invoice(self) -> List[ProductItem]:
        """Парсинг Invoice (основной источник данных о товарах)"""
        products = []

        # Находим лист с инвойсом
        invoice_sheet = None
        for sheet in self.sheet_names:
            if self.detect_sheet_type(sheet) == 'invoice':
                invoice_sheet = sheet
                break

        if not invoice_sheet:
            # Берём первый лист если не нашли по типу
            invoice_sheet = self.sheet_names[0]
            print(f"[Parser] Invoice не найден по типу, используем первый лист: {invoice_sheet}")

        df = pd.read_excel(self.wb, sheet_name=invoice_sheet, header=None)
        print(f"[Parser] Размер листа Invoice: {df.shape}")

        # Ищем строку с заголовками товаров
        header_keywords = ['Description', '货物名称', '型号规格', '数量']
        header_row = self._find_header_row(df, header_keywords)

        if header_row is None:
            print("[Parser] Предупреждение: не найдена строка заголовков товаров")
            return products

        print(f"[Parser] Строка заголовков: индекс {header_row}")

        # Определяем структуру колонок из заголовков
        headers = df.iloc[header_row]
        print(f"[Parser] Заголовки: {headers.values}")

        # Парсим товары
        for i in range(header_row + 1, len(df)):
            row = df.iloc[i]

            # Проверяем наличие данных
            code_cell = row[3] if len(row) > 3 else None
            if pd.isna(code_cell):
                continue

            code_str = str(code_cell).strip()

            # Пропускаем итоговые строки
            if 'TOTAL' in str(row.values) or 'ИТОГО' in str(row.values):
                break

            # Проверяем что это строка с товаром
            if not (code_str.startswith('№') or len(code_str) > 3):
                continue

            try:
                article, brand = self._extract_products_from_code(code_str)

                product = ProductItem(
                    brand=brand,
                    article=article,
                    model=str(row[4]).strip() if len(row) > 4 and pd.notna(row[4]) else '',
                    quantity=int(row[5]) if len(row) > 5 and pd.notna(row[5]) else 0,
                    unit=str(row[6]).strip() if len(row) > 6 and pd.notna(row[6]) else 'шт',
                    unit_price_rmb=float(row[7]) if len(row) > 7 and pd.notna(row[7]) else 0.0,
                    currency=str(row[8]).strip() if len(row) > 8 and pd.notna(row[8]) else 'RMB',
                    total_rmb=float(row[9]) if len(row) > 9 and pd.notna(row[9]) else 0.0,
                    raw_code=code_str,
                    search_query=f"{brand} {article} {str(row[4]) if len(row) > 4 and pd.notna(row[4]) else ''}".strip()
                )
                products.append(product)

            except Exception as e:
                print(f"[Parser] Ошибка парсинга строки {i}: {e}")
                continue

        print(f"[Parser] Извлечено товаров из Invoice: {len(products)}")
        return products

    def parse_packing_list(self) -> Dict[str, dict]:
        """Парсинг Packing List (данные о весах и упаковке)"""
        weights = {}

        # Находим лист с пакинг-листом
        packing_sheet = None
        for sheet in self.sheet_names:
            if self.detect_sheet_type(sheet) == 'packing':
                packing_sheet = sheet
                break

        if not packing_sheet:
            print("[Parser] Packing List не найден")
            return weights

        df = pd.read_excel(self.wb, sheet_name=packing_sheet, header=None)
        print(f"[Parser] Размер листа Packing: {df.shape}")

        # Ищем строку с заголовками
        header_keywords = ['货物名称', 'Name', 'G.W.', '毛重', '总毛重']
        header_row = self._find_header_row(df, header_keywords)

        if header_row is None:
            header_row = 9  # Стандартная позиция

        # Парсим данные о весах
        for i in range(header_row + 1, len(df)):
            row = df.iloc[i]

            code_cell = row[3] if len(row) > 3 else None
            if pd.isna(code_cell):
                continue

            code_str = str(code_cell).strip()
            if not code_str or code_str == 'nan':
                continue

            try:
                # Извлекаем код для сопоставления
                code_clean = code_str.replace('№', '').replace(' ', '').strip()

                gross_weight = float(row[8]) if len(row) > 8 and pd.notna(row[8]) else 0.0
                net_weight = float(row[9]) if len(row) > 9 and pd.notna(row[9]) else 0.0
                dimensions = str(row[5]).strip() if len(row) > 5 and pd.notna(row[5]) else ''
                box_no = int(row[2]) if len(row) > 2 and pd.notna(row[2]) else 0

                weights[code_str] = {
                    'gross_weight': gross_weight,
                    'net_weight': net_weight,
                    'dimensions': dimensions,
                    'box_no': box_no,
                    'model': str(row[4]).strip() if len(row) > 4 and pd.notna(row[4]) else ''
                }
            except Exception as e:
                continue

        print(f"[Parser] Извлечено весов из Packing List: {len(weights)}")
        return weights

    def merge_invoice_with_packing(self, products: List[ProductItem],
                                   weights: Dict[str, dict]) -> List[ProductItem]:
        """Сопоставление данных Invoice с Packing List"""
        matched = 0

        for product in products:
            # Пробуем найти по разным вариантам кода
            for code_key in weights.keys():
                # Нормализуем коды для сравнения
                pk_clean = code_key.replace('№', '').replace(' ', '').strip().lower()
                pr_clean = product.raw_code.replace('№', '').replace(' ', '').strip().lower()

                if pk_clean == pr_clean:
                    w = weights[code_key]
                    product.gross_weight = w['gross_weight']
                    product.net_weight = w['net_weight']
                    product.dimensions = w['dimensions']
                    product.box_no = w['box_no']
                    matched += 1
                    break

        print(f"[Parser] Сопоставлено товаров с весами: {matched}/{len(products)}")
        return products

    def parse(self) -> List[ProductItem]:
        """Основной метод парсинга — извлекает и объединяет все данные"""
        print("\n" + "=" * 60)
        print("НАЧАЛО ПАРСИНГА")
        print("=" * 60)

        # 1. Парсим Invoice
        products = self.parse_invoice()

        # 2. Парсим Packing List
        weights = self.parse_packing_list()

        # 3. Сопоставляем данные
        if weights:
            products = self.merge_invoice_with_packing(products, weights)

        print(f"[Parser] Итого товаров: {len(products)}")
        print("=" * 60)

        return products
