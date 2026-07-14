"""
Модуль экспорта данных в Excel шаблон
"""
import os
from typing import List, Optional

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, numbers
from openpyxl.utils import get_column_letter

from parser import ProductItem


class ExcelExporter:
    """Экспортёр данных в Excel шаблон"""

    # Заголовки колонок выходного файла
    OUTPUT_COLUMNS = [
        'Наименование',
        'Китайское наименование товара',
        'Фото товара',
        'Материал',
        'Описание',
        'Ед. измерения',
        'Количество',
        'Вес брутто',
        'Торговая марка',
        'Артикул',
        'Общая закупочная цена $',
        'Закупочная цена за штуку $'
    ]

    # Стили
    HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    HEADER_FONT = Font(name='Segoe UI', size=11, bold=True, color="FFFFFF")
    DATA_FONT = Font(name='Segoe UI', size=10)
    BORDER = Border(
        left=Side(style='thin', color='D0D0D0'),
        right=Side(style='thin', color='D0D0D0'),
        top=Side(style='thin', color='D0D0D0'),
        bottom=Side(style='thin', color='D0D0D0')
    )
    ALIGNMENT = Alignment(vertical='center', wrap_text=True)

    def __init__(self, template_path: Optional[str] = None):
        self.template_path = template_path

    def _create_workbook(self) -> 'Workbook':
        """Создание нового workbook или загрузка шаблона"""
        if self.template_path and os.path.exists(self.template_path):
            return load_workbook(self.template_path)
        else:
            from openpyxl import Workbook
            return Workbook()

    def _apply_styles(self, ws, row_count: int):
        """Применение стилей к листу"""
        # Стили заголовков
        for cell in ws[1]:
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = self.BORDER

        # Стили данных
        for row in range(2, row_count + 2):
            for col in range(1, len(self.OUTPUT_COLUMNS) + 1):
                cell = ws.cell(row=row, column=col)
                cell.font = self.DATA_FONT
                cell.alignment = self.ALIGNMENT
                cell.border = self.BORDER

        # Чередование цветов строк
        for row in range(2, row_count + 2):
            if row % 2 == 0:
                fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
                for col in range(1, len(self.OUTPUT_COLUMNS) + 1):
                    ws.cell(row=row, column=col).fill = fill

    def _adjust_column_widths(self, ws):
        """Настройка ширины колонок"""
        column_widths = {
            1: 35,   # Наименование
            2: 35,   # Китайское наименование
            3: 30,   # Фото товара
            4: 40,   # Материал
            5: 60,   # Описание
            6: 12,   # Ед. измерения
            7: 12,   # Количество
            8: 12,   # Вес брутто
            9: 25,   # Торговая марка
            10: 35,  # Артикул
            11: 22,  # Общая цена $
            12: 25,  # Цена за шт $
        }

        for col_num, width in column_widths.items():
            ws.column_dimensions[get_column_letter(col_num)].width = width

    def export(self, products: List[ProductItem], output_path: str,
               currency_rate: float = 1.0) -> str:
        """
        Экспорт списка товаров в Excel

        Args:
            products: Список товаров
            output_path: Путь для сохранения
            currency_rate: Курс RMB → USD (для конвертации)

        Returns:
            Путь к сохранённому файлу
        """
        # Создаём DataFrame
        data = []
        for product in products:
            row = {
                'Наименование': product.name_ru or '—',
                'Китайское наименование товара': product.name_zh or '—',
                'Фото товара': '\n'.join(product.photo_urls) if product.photo_urls else '',
                'Материал': product.material or '—',
                'Описание': product.description or '—',
                'Ед. измерения': product.unit,
                'Количество': product.quantity,
                'Вес брутто': product.gross_weight if product.gross_weight else '',
                'Торговая марка': product.brand,
                'Артикул': product.model or product.article,
                'Общая закупочная цена $': round(product.total_rmb * currency_rate, 2),
                'Закупочная цена за штуку $': round(product.unit_price_rmb * currency_rate, 2)
            }
            data.append(row)

        df = pd.DataFrame(data, columns=self.OUTPUT_COLUMNS)

        # Сохраняем через openpyxl для применения стилей
        df.to_excel(output_path, index=False, engine='openpyxl')

        # Применяем стили
        wb = load_workbook(output_path)
        ws = wb.active

        self._apply_styles(ws, len(products))
        self._adjust_column_widths(ws)

        # Закрепляем заголовок
        ws.freeze_panes = 'A2'

        # Фильтр на заголовки
        ws.auto_filter.ref = f"A1:{get_column_letter(len(self.OUTPUT_COLUMNS))}{len(products) + 1}"

        wb.save(output_path)

        print(f"[Exporter] Файл сохранён: {output_path}")
        return output_path

    def export_to_template(self, products: List[ProductItem], template_path: str,
                          output_path: str, currency_rate: float = 1.0) -> str:
        """
        Экспорт в существующий шаблон Excel

        Args:
            products: Список товаров
            template_path: Путь к шаблону
            output_path: Путь для сохранения результата
            currency_rate: Курс RMB → USD

        Returns:
            Путь к сохранённому файлу
        """
        # Загружаем шаблон
        wb = load_workbook(template_path)
        ws = wb.active

        # Определяем начальную строку (после заголовков)
        start_row = 3  # Обычно данные начинаются с 3-й строки

        # Заполняем данные
        for i, product in enumerate(products):
            row = start_row + i

            ws.cell(row=row, column=1, value=product.name_ru or '')
            ws.cell(row=row, column=2, value=product.name_zh or '')
            ws.cell(row=row, column=3, value='\n'.join(product.photo_urls) if product.photo_urls else '')
            ws.cell(row=row, column=4, value=product.material or '')
            ws.cell(row=row, column=5, value=product.description or '')
            ws.cell(row=row, column=6, value=product.unit)
            ws.cell(row=row, column=7, value=product.quantity)
            ws.cell(row=row, column=8, value=product.gross_weight if product.gross_weight else '')
            ws.cell(row=row, column=9, value=product.brand)
            ws.cell(row=row, column=10, value=product.model or product.article)
            ws.cell(row=row, column=11, value=round(product.total_rmb * currency_rate, 2))
            ws.cell(row=row, column=12, value=round(product.unit_price_rmb * currency_rate, 2))

        # Применяем стили к данным
        for i in range(len(products)):
            row = start_row + i
            for col in range(1, 13):
                cell = ws.cell(row=row, column=col)
                cell.font = self.DATA_FONT
                cell.alignment = self.ALIGNMENT
                cell.border = self.BORDER

        wb.save(output_path)
        print(f"[Exporter] Файл сохранён по шаблону: {output_path}")
        return output_path
