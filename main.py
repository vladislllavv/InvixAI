"""
InvixAI — Desktop приложение для обработки инвойсов и пакинг-листов
Главный модуль с GUI на PyQt6
"""
import sys
import os
import time
import threading
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QFileDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QSplitter, QFrame,
    QGraphicsDropShadowEffect, QDialog, QLineEdit, QDialogButtonBox,
    QSizePolicy, QSpacerItem, QTextEdit, QStackedWidget, QComboBox
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation,
    QEasingCurve, QPoint, QSize
)
from PyQt6.QtGui import (
    QFont, QFontDatabase, QColor, QPalette, QIcon,
    QDragEnterEvent, QDropEvent, QLinearGradient, QBrush,
    QPainter, QPen, QPixmap
)

import config
from parser import ExcelParser, ProductItem
from ai_module import ProductEnricher
from currency import CurrencyConverter
from exporter import ExcelExporter


# ============ СТИЛИ ============
APP_STYLES = """
QMainWindow {
    background-color: #0F0F1A;
}

QWidget {
    font-family: 'Segoe UI', sans-serif;
}

/* === ЗАГОЛОВОК === */
.title-label {
    color: #FFFFFF;
    font-size: 42px;
    font-weight: 700;
    padding: 10px;
}

.subtitle-label {
    color: #8B8FA3;
    font-size: 16px;
    font-weight: 400;
}

/* === ЗОНА ЗАГРУЗКИ === */
.drop-zone {
    background-color: #1A1A2E;
    border: 2px dashed #4A4A6A;
    border-radius: 16px;
    padding: 40px;
    color: #8B8FA3;
}

.drop-zone:hover {
    border-color: #6366F1;
    background-color: #1E1E3A;
}

.drop-zone-active {
    border-color: #6366F1;
    background-color: #252550;
}

.drop-text {
    color: #A0A3B8;
    font-size: 18px;
    font-weight: 500;
}

.drop-hint {
    color: #6B6E8A;
    font-size: 13px;
}

/* === КНОПКИ === */
QPushButton {
    border: none;
    border-radius: 10px;
    padding: 14px 32px;
    font-size: 15px;
    font-weight: 600;
    cursor: pointer;
}

.btn-primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6366F1, stop:1 #8B5CF6);
    color: white;
}

.btn-primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #818CF8, stop:1 #A78BFA);
}

.btn-primary:disabled {
    background: #3A3A5A;
    color: #6B6E8A;
}

.btn-success {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #10B981, stop:1 #34D399);
    color: white;
}

.btn-success:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #34D399, stop:1 #6EE7B7);
}

.btn-secondary {
    background: #2A2A4A;
    color: #A0A3B8;
    border: 1px solid #3A3A5A;
}

.btn-secondary:hover {
    background: #353560;
    color: #FFFFFF;
}

/* === ПРОГРЕСС-БАР === */
QProgressBar {
    border: none;
    border-radius: 8px;
    background-color: #1A1A2E;
    height: 20px;
    text-align: center;
    color: white;
    font-size: 12px;
    font-weight: 600;
}

QProgressBar::chunk {
    border-radius: 8px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6366F1, stop:1 #8B5CF6);
}

/* === ТАБЛИЦА === */
QTableWidget {
    background-color: #1A1A2E;
    border: 1px solid #2A2A4A;
    border-radius: 12px;
    gridline-color: #2A2A4A;
    color: #E0E2F0;
    font-size: 13px;
}

QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #252540;
}

QTableWidget::item:selected {
    background-color: #6366F1;
    color: white;
}

QHeaderView::section {
    background-color: #252550;
    color: #A0A3B8;
    padding: 10px;
    border: none;
    font-weight: 600;
    font-size: 12px;
}

QHeaderView::section:first {
    border-top-left-radius: 12px;
}

QHeaderView::section:last {
    border-top-right-radius: 12px;
}

/* === СТАТУС-БАР === */
.status-bar {
    background-color: #151528;
    color: #6B6E8A;
    padding: 8px 20px;
    font-size: 12px;
    border-top: 1px solid #2A2A4A;
}

.status-success {
    color: #34D399;
}

.status-error {
    color: #F87171;
}

.status-warning {
    color: #FBBF24;
}

/* === ФРЕЙМЫ === */
.card-frame {
    background-color: #1A1A2E;
    border-radius: 16px;
    border: 1px solid #2A2A4A;
}

/* === ВКЛАДКИ === */
QTabWidget::pane {
    background-color: #1A1A2E;
    border: 1px solid #2A2A4A;
    border-radius: 12px;
}

QTabBar::tab {
    background-color: #1A1A2E;
    color: #8B8FA3;
    padding: 12px 24px;
    border: none;
    font-weight: 500;
}

QTabBar::tab:selected {
    background-color: #6366F1;
    color: white;
    border-radius: 8px;
}

QTabBar::tab:hover:!selected {
    background-color: #252550;
    color: #E0E2F0;
}

/* === ИНПУТЫ === */
QLineEdit {
    background-color: #1A1A2E;
    border: 1px solid #3A3A5A;
    border-radius: 8px;
    padding: 10px 14px;
    color: #E0E2F0;
    font-size: 14px;
}

QLineEdit:focus {
    border-color: #6366F1;
}

/* === МЕНЮ === */
QMenu {
    background-color: #1A1A2E;
    border: 1px solid #2A2A4A;
    border-radius: 8px;
    padding: 8px;
}

QMenu::item {
    color: #E0E2F0;
    padding: 8px 24px;
    border-radius: 6px;
}

QMenu::item:selected {
    background-color: #6366F1;
}

/* === СКРОЛЛБАР === */
QScrollBar:vertical {
    background-color: #1A1A2E;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background-color: #3A3A5A;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #6366F1;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #1A1A2E;
    height: 10px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal {
    background-color: #3A3A5A;
    border-radius: 5px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #6366F1;
}
"""


# ============ РАБОЧИЕ ПОТОКИ ============

class ParseThread(QThread):
    """Поток парсинга Excel файла"""
    finished = pyqtSignal(list)  # Список ProductItem
    error = pyqtSignal(str)
    progress = pyqtSignal(str)

    def __init__(self, filepath: str):
        super().__init__()
        self.filepath = filepath

    def run(self):
        try:
            self.progress.emit("Чтение Excel файла...")
            parser = ExcelParser(self.filepath)

            self.progress.emit("Парсинг Invoice...")
            products = parser.parse()

            if not products:
                self.error.emit("Не удалось извлечь товары из файла")
                return

            self.progress.emit(f"Извлечено {len(products)} товаров")
            self.finished.emit(products)

        except Exception as e:
            self.error.emit(f"Ошибка парсинга: {str(e)}")


class AIProcessThread(QThread):
    """Поток AI-обработки товаров"""
    progress = pyqtSignal(int, int, str)  # current, total, message
    product_done = pyqtSignal(int, object)  # index, product
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, products: list, api_key: str, base_url: str):
        super().__init__()
        self.products = products
        self.api_key = api_key
        self.base_url = base_url
        self._is_running = True

    def stop(self):
        self._is_running = False

    def run(self):
        try:
            enricher = ProductEnricher(api_key=self.api_key, base_url=self.base_url)
            enricher.total_count = len(self.products)

            def progress_callback(current, total, message):
                if not self._is_running:
                    raise InterruptedError("Процесс остановлен")
                self.progress.emit(current, total, message)

            enriched = enricher.enrich_products(self.products, progress_callback)

            if self._is_running:
                self.finished.emit(enriched)

        except InterruptedError:
            pass
        except Exception as e:
            self.error.emit(f"Ошибка AI обработки: {str(e)}")


class CurrencyThread(QThread):
    """Поток получения курса валют"""
    finished = pyqtSignal(float, str)
    error = pyqtSignal(str)

    def run(self):
        try:
            converter = CurrencyConverter()
            success = converter.fetch_live_rate()

            if success:
                self.finished.emit(converter.rmb_to_usd, converter.get_rate_display())
            else:
                self.error.emit("Используем курс по умолчанию")
                self.finished.emit(converter.rmb_to_usd, converter.get_rate_display())

        except Exception as e:
            self.error.emit(str(e))
            self.finished.emit(1.0 / 7.25, "1 USD = 7.25 RMB (по умолчанию)")


# ============ КАСТОМНЫЕ ВИДЖЕТЫ ============

class DropZone(QFrame):
    """Зона перетаскивания файлов"""
    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(220)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # Layout
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)

        # Иконка (заменяем на текстовую)
        self.icon_label = QLabel("📁")
        self.icon_label.setStyleSheet("font-size: 64px;")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        # Текст
        self.text_label = QLabel("Перетащите файл сюда")
        self.text_label.setStyleSheet("color: #A0A3B8; font-size: 18px; font-weight: 500;")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.text_label)

        # Подсказка
        self.hint_label = QLabel("или нажмите для выбора файла")
        self.hint_label.setStyleSheet("color: #6B6E8A; font-size: 13px;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint_label)

        # Форматы
        self.formats_label = QLabel(".xlsx, .xls — Invoice, Packing List, Contract")
        self.formats_label.setStyleSheet("color: #4A4A6A; font-size: 12px;")
        self.formats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.formats_label)

        self.setStyleSheet("""
            DropZone {
                background-color: #1A1A2E;
                border: 2px dashed #4A4A6A;
                border-radius: 16px;
            }
            DropZone:hover {
                border-color: #6366F1;
                background-color: #1E1E3A;
            }
        """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().endswith(('.xlsx', '.xls')):
                event.acceptProposedAction()
                self.setStyleSheet("""
                    DropZone {
                        background-color: #252550;
                        border: 2px dashed #6366F1;
                        border-radius: 16px;
                    }
                """)

    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            DropZone {
                background-color: #1A1A2E;
                border: 2px dashed #4A4A6A;
                border-radius: 16px;
            }
            DropZone:hover {
                border-color: #6366F1;
                background-color: #1E1E3A;
            }
        """)

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            if filepath.endswith(('.xlsx', '.xls')):
                self.file_dropped.emit(filepath)

        self.setStyleSheet("""
            DropZone {
                background-color: #1A1A2E;
                border: 2px dashed #4A4A6A;
                border-radius: 16px;
            }
            DropZone:hover {
                border-color: #6366F1;
                background-color: #1E1E3A;
            }
        """)

    def mousePressEvent(self, event):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите Excel файл",
            "",
            "Excel Files (*.xlsx *.xls)"
        )
        if filepath:
            self.file_dropped.emit(filepath)


# ============ ОСНОВНОЕ ОКНО ============

class InvixAIMainWindow(QMainWindow):
    """Главное окно приложения InvixAI"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{config.APP_NAME} v{config.APP_VERSION}")
        self.setMinimumSize(1400, 900)
        self.resize(1600, 1000)

        # Данные
        self.current_file = None
        self.products = []
        self.currency_rate = 1.0 / 7.25  # По умолчанию
        self.api_key = config.AITUNNEL_API_KEY
        self.base_url = config.AITUNNEL_BASE_URL
        self.ai_thread = None

        # Настройка UI
        self._setup_ui()
        self._apply_theme()

        # Получаем курс валют
        self._fetch_currency_rate()

    def _setup_ui(self):
        """Настройка пользовательского интерфейса"""
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Главный layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(20)

        # === ЗАГОЛОВОК ===
        header_widget = QWidget()
        header_layout = QVBoxLayout(header_widget)
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.setSpacing(4)

        # Название приложения с градиентом
        title = QLabel(config.APP_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 48px;
            font-weight: 800;
            color: #FFFFFF;
            padding: 10px;
        """)
        # Эффект тени для заголовка
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(QColor("#6366F1"))
        shadow.setOffset(0, 0)
        title.setGraphicsEffect(shadow)
        header_layout.addWidget(title)

        # Подзаголовок
        subtitle = QLabel(config.APP_DESCRIPTION)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #8B8FA3; font-size: 16px; font-weight: 400;")
        header_layout.addWidget(subtitle)

        main_layout.addWidget(header_widget)

        # === STACKED WIDGET (экраны) ===
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack, 1)

        # --- Экран 1: Загрузка ---
        self.upload_page = self._create_upload_page()
        self.stack.addWidget(self.upload_page)

        # --- Экран 2: Предпросмотр и обработка ---
        self.preview_page = self._create_preview_page()
        self.stack.addWidget(self.preview_page)

        # --- Экран 3: Результат ---
        self.result_page = self._create_result_page()
        self.stack.addWidget(self.result_page)

        # === СТАТУС-БАР ===
        self.status_bar = QLabel("Готов к работе")
        self.status_bar.setStyleSheet("""
            color: #6B6E8A;
            font-size: 12px;
            padding: 8px 20px;
            background-color: #151528;
            border-top: 1px solid #2A2A4A;
            border-radius: 8px;
        """)
        main_layout.addWidget(self.status_bar)

    def _create_upload_page(self) -> QWidget:
        """Создание страницы загрузки файла"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(24)

        # Зона перетаскивания
        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self._on_file_dropped)
        layout.addWidget(self.drop_zone)

        # Разделитель
        or_label = QLabel("— или —")
        or_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        or_label.setStyleSheet("color: #4A4A6A; font-size: 14px;")
        layout.addWidget(or_label)

        # Кнопка выбора файла
        btn_select = QPushButton("📂  Выбрать файл")
        btn_select.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6366F1, stop:1 #8B5CF6);
                color: white;
                border: none;
                border-radius: 12px;
                padding: 16px 40px;
                font-size: 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #818CF8, stop:1 #A78BFA);
            }
        """)
        btn_select.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_select.clicked.connect(self._select_file)
        layout.addWidget(btn_select, alignment=Qt.AlignmentFlag.AlignCenter)

        # Настройки API
        settings_btn = QPushButton("⚙️  Настройки API")
        settings_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #6B6E8A;
                border: 1px solid #3A3A5A;
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #2A2A4A;
                color: #A0A3B8;
            }
        """)
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(self._show_settings)
        layout.addWidget(settings_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # Курс валют
        self.rate_label = QLabel("")
        self.rate_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rate_label.setStyleSheet("color: #4A4A6A; font-size: 12px;")
        layout.addWidget(self.rate_label)

        return page

    def _create_preview_page(self) -> QWidget:
        """Создание страницы предпросмотра"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        # Инфо о файле
        self.file_info = QLabel("")
        self.file_info.setStyleSheet("color: #A0A3B8; font-size: 14px;")
        layout.addWidget(self.file_info)

        # Таблица товаров
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "№", "Бренд", "Артикул", "Модель", "Кол-во",
            "Цена (RMB)", "Вес брутто"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)

        # Прогресс-бар (скрыт по умолчанию)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        # Кнопки действий
        buttons = QHBoxLayout()

        self.btn_back = QPushButton("←  Назад")
        self.btn_back.setStyleSheet("""
            QPushButton {
                background: #2A2A4A;
                color: #A0A3B8;
                border: 1px solid #3A3A5A;
                border-radius: 10px;
                padding: 14px 28px;
                font-size: 14px;
            }
            QPushButton:hover { background: #353560; color: #FFFFFF; }
        """)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.clicked.connect(self._go_to_upload)
        buttons.addWidget(self.btn_back)

        buttons.addStretch()

        self.btn_process = QPushButton("✨  Обработать с AI")
        self.btn_process.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6366F1, stop:1 #8B5CF6);
                color: white;
                border: none;
                border-radius: 10px;
                padding: 14px 32px;
                font-size: 15px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #818CF8, stop:1 #A78BFA);
            }
            QPushButton:disabled {
                background: #3A3A5A;
                color: #6B6E8A;
            }
        """)
        self.btn_process.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_process.clicked.connect(self._start_ai_processing)
        buttons.addWidget(self.btn_process)

        layout.addLayout(buttons)

        return page

    def _create_result_page(self) -> QWidget:
        """Создание страницы результата"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)

        # Заголовок результата
        result_header = QLabel("✅ Обработка завершена")
        result_header.setStyleSheet("""
            color: #34D399;
            font-size: 24px;
            font-weight: 700;
        """)
        layout.addWidget(result_header)

        # Таблица результатов
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(12)
        self.result_table.setHorizontalHeaderLabels([
            "Наименование", "Китайское наим.", "Фото", "Материал",
            "Описание", "Ед.", "Кол-во", "Вес", "Бренд",
            "Артикул", "Общая $", "За шт $"
        ])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.result_table.horizontalHeader().setStretchLastSection(False)
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.result_table, 1)

        # Кнопки
        buttons = QHBoxLayout()

        self.btn_back2 = QPushButton("←  Новый файл")
        self.btn_back2.setStyleSheet("""
            QPushButton {
                background: #2A2A4A;
                color: #A0A3B8;
                border: 1px solid #3A3A5A;
                border-radius: 10px;
                padding: 14px 28px;
                font-size: 14px;
            }
            QPushButton:hover { background: #353560; color: #FFFFFF; }
        """)
        self.btn_back2.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back2.clicked.connect(self._go_to_upload)
        buttons.addWidget(self.btn_back2)

        buttons.addStretch()

        self.btn_download = QPushButton("💾  Скачать результат")
        self.btn_download.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981, stop:1 #34D399);
                color: white;
                border: none;
                border-radius: 10px;
                padding: 14px 32px;
                font-size: 15px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #34D399, stop:1 #6EE7B7);
            }
        """)
        self.btn_download.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_download.clicked.connect(self._download_result)
        buttons.addWidget(self.btn_download)

        layout.addLayout(buttons)

        return page

    def _apply_theme(self):
        """Применение тёмной темы"""
        self.setStyleSheet(APP_STYLES)

        # Тёмный фон окна
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#0F0F1A"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#1A1A2E"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#252540"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#E0E2F0"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#2A2A4A"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#E0E2F0"))
        self.setPalette(palette)

    def _fetch_currency_rate(self):
        """Получение курса валют в фоне"""
        self.currency_thread = CurrencyThread()
        self.currency_thread.finished.connect(self._on_currency_fetched)
        self.currency_thread.error.connect(lambda msg: print(f"[Currency] {msg}"))
        self.currency_thread.start()

    def _on_currency_fetched(self, rate, display):
        """Обработка полученного курса"""
        self.currency_rate = rate
        self.rate_label.setText(f"💱 {display}")
        self._set_status(f"Курс валют: {display}", "success")

    def _on_file_dropped(self, filepath: str):
        """Обработка dropped файла"""
        self._load_file(filepath)

    def _select_file(self):
        """Открытие диалога выбора файла"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите Excel файл",
            "",
            "Excel Files (*.xlsx *.xls)"
        )
        if filepath:
            self._load_file(filepath)

    def _load_file(self, filepath: str):
        """Загрузка и парсинг файла"""
        self.current_file = filepath
        filename = os.path.basename(filepath)

        self._set_status(f"Загрузка файла: {filename}...")

        # Запускаем парсинг в потоке
        self.parse_thread = ParseThread(filepath)
        self.parse_thread.finished.connect(self._on_parse_finished)
        self.parse_thread.error.connect(self._on_parse_error)
        self.parse_thread.progress.connect(self._set_status)
        self.parse_thread.start()

    def _on_parse_finished(self, products: list):
        """Обработка завершения парсинга"""
        self.products = products

        # Заполняем таблицу предпросмотра
        self._fill_preview_table()

        # Инфо о файле
        filename = os.path.basename(self.current_file)
        self.file_info.setText(
            f"📄 {filename}  |  📦 {len(products)} товаров  |  💱 {self.rate_label.text()}"
        )

        # Переходим на страницу предпросмотра
        self.stack.setCurrentIndex(1)
        self._set_status(f"Загружено {len(products)} товаров", "success")

    def _on_parse_error(self, error_msg: str):
        """Обработка ошибки парсинга"""
        self._show_error("Ошибка парсинга", error_msg)
        self._set_status(f"Ошибка: {error_msg}", "error")

    def _fill_preview_table(self):
        """Заполнение таблицы предпросмотра"""
        self.table.setRowCount(len(self.products))

        for i, product in enumerate(self.products):
            self.table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.table.setItem(i, 1, QTableWidgetItem(product.brand))
            self.table.setItem(i, 2, QTableWidgetItem(product.article))
            self.table.setItem(i, 3, QTableWidgetItem(product.model))
            self.table.setItem(i, 4, QTableWidgetItem(str(product.quantity)))
            self.table.setItem(i, 5, QTableWidgetItem(f"{product.unit_price_rmb:,.0f}"))
            self.table.setItem(i, 6, QTableWidgetItem(
                f"{product.gross_weight}" if product.gross_weight else "—"
            ))

        # Настройка ширины колонок
        self.table.resizeColumnsToContents()

    def _start_ai_processing(self):
        """Запуск AI-обработки"""
        if not self.products:
            self._show_error("Ошибка", "Нет товаров для обработки")
            return

        # Проверяем API ключ
        if self.api_key == "YOUR_AITUNNEL_API_KEY_HERE":
            self._show_error(
                "API ключ не настроен",
                "Пожалуйста, укажите ваш AITunnel API ключ в настройках"
            )
            return

        # Блокируем кнопки
        self.btn_process.setEnabled(False)
        self.btn_back.setEnabled(False)

        # Показываем прогресс
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(self.products))
        self.progress_bar.setValue(0)

        self._set_status("Начинаем AI-обработку...")

        # Запускаем AI поток
        self.ai_thread = AIProcessThread(self.products, self.api_key, self.base_url)
        self.ai_thread.progress.connect(self._on_ai_progress)
        self.ai_thread.finished.connect(self._on_ai_finished)
        self.ai_thread.error.connect(self._on_ai_error)
        self.ai_thread.start()

    def _on_ai_progress(self, current: int, total: int, message: str):
        """Обновление прогресса AI обработки"""
        self.progress_bar.setValue(current)
        self.progress_bar.setFormat(f"{current}/{total} — {message}")
        self._set_status(f"Обработка: {current} из {total} — {message}")

    def _on_ai_finished(self, enriched_products: list):
        """Обработка завершения AI обработки"""
        self.products = enriched_products

        # Разблокируем кнопки
        self.btn_process.setEnabled(True)
        self.btn_back.setEnabled(True)
        self.progress_bar.setVisible(False)

        # Заполняем таблицу результатов
        self._fill_result_table()

        # Переходим на страницу результата
        self.stack.setCurrentIndex(2)
        self._set_status(f"Обработано {len(enriched_products)} товаров", "success")

    def _on_ai_error(self, error_msg: str):
        """Обработка ошибки AI"""
        self.btn_process.setEnabled(True)
        self.btn_back.setEnabled(True)
        self.progress_bar.setVisible(False)

        self._show_error("Ошибка AI обработки", error_msg)
        self._set_status(f"Ошибка: {error_msg}", "error")

    def _fill_result_table(self):
        """Заполнение таблицы результатов"""
        self.result_table.setRowCount(len(self.products))

        for i, product in enumerate(self.products):
            total_usd = product.total_rmb * self.currency_rate
            unit_usd = product.unit_price_rmb * self.currency_rate

            self.result_table.setItem(i, 0, QTableWidgetItem(product.name_ru or "—"))
            self.result_table.setItem(i, 1, QTableWidgetItem(product.name_zh or "—"))
            self.result_table.setItem(i, 2, QTableWidgetItem(
                "\n".join(product.photo_urls[:2]) if product.photo_urls else ""
            ))
            self.result_table.setItem(i, 3, QTableWidgetItem(product.material or "—"))
            self.result_table.setItem(i, 4, QTableWidgetItem(product.description or "—"))
            self.result_table.setItem(i, 5, QTableWidgetItem(product.unit))
            self.result_table.setItem(i, 6, QTableWidgetItem(str(product.quantity)))
            self.result_table.setItem(i, 7, QTableWidgetItem(
                str(product.gross_weight) if product.gross_weight else ""
            ))
            self.result_table.setItem(i, 8, QTableWidgetItem(product.brand))
            self.result_table.setItem(i, 9, QTableWidgetItem(product.model or product.article))
            self.result_table.setItem(i, 10, QTableWidgetItem(f"{total_usd:,.2f}"))
            self.result_table.setItem(i, 11, QTableWidgetItem(f"{unit_usd:,.2f}"))

        # Настройка ширины колонок
        self.result_table.resizeColumnsToContents()
        self.result_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

    def _download_result(self):
        """Скачивание результата в Excel"""
        if not self.products:
            self._show_error("Ошибка", "Нет данных для экспорта")
            return

        # Диалог сохранения
        default_name = f"InvixAI_Result_{int(time.time())}.xlsx"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить результат",
            default_name,
            "Excel Files (*.xlsx)"
        )

        if not filepath:
            return

        try:
            exporter = ExcelExporter()
            exporter.export(self.products, filepath, self.currency_rate)

            self._set_status(f"Файл сохранён: {filepath}", "success")
            QMessageBox.information(self, "Успех", f"Файл сохранён:\n{filepath}")

        except Exception as e:
            self._show_error("Ошибка сохранения", str(e))

    def _go_to_upload(self):
        """Возврат на страницу загрузки"""
        # Останавливаем AI поток если запущен
        if self.ai_thread and self.ai_thread.isRunning():
            self.ai_thread.stop()
            self.ai_thread.wait()

        self.products = []
        self.current_file = None
        self.progress_bar.setVisible(False)
        self.btn_process.setEnabled(True)
        self.btn_back.setEnabled(True)

        self.stack.setCurrentIndex(0)
        self._set_status("Готов к работе")

    def _show_settings(self):
        """Показать диалог настроек API"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Настройки API")
        dialog.setMinimumWidth(500)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #1A1A2E;
                color: #E0E2F0;
            }
            QLabel {
                color: #A0A3B8;
                font-size: 14px;
            }
            QLineEdit {
                background-color: #252540;
                border: 1px solid #3A3A5A;
                border-radius: 8px;
                padding: 10px;
                color: #E0E2F0;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #6366F1;
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(16)

        # API Key
        layout.addWidget(QLabel("🔑 AITunnel API Key:"))
        api_input = QLineEdit(self.api_key)
        api_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(api_input)

        # Base URL
        layout.addWidget(QLabel("🌐 Base URL:"))
        url_input = QLineEdit(self.base_url)
        layout.addWidget(url_input)

        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.api_key = api_input.text().strip()
            self.base_url = url_input.text().strip()

            # Сохраняем в конфиг
            config.AITUNNEL_API_KEY = self.api_key
            config.AITUNNEL_BASE_URL = self.base_url

            self._set_status("Настройки API сохранены", "success")

    def _set_status(self, message: str, status_type: str = "normal"):
        """Установка статуса"""
        colors = {
            "normal": "#6B6E8A",
            "success": "#34D399",
            "error": "#F87171",
            "warning": "#FBBF24"
        }
        color = colors.get(status_type, "#6B6E8A")
        self.status_bar.setStyleSheet(f"""
            color: {color};
            font-size: 12px;
            padding: 8px 20px;
            background-color: #151528;
            border-top: 1px solid #2A2A4A;
            border-radius: 8px;
        """)
        self.status_bar.setText(message)

    def _show_error(self, title: str, message: str):
        """Показать ошибку"""
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #1A1A2E;
                color: #E0E2F0;
            }
            QLabel {
                color: #E0E2F0;
            }
            QPushButton {
                background: #6366F1;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 20px;
            }
        """)
        msg.exec()

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        if self.ai_thread and self.ai_thread.isRunning():
            self.ai_thread.stop()
            self.ai_thread.wait(3000)
        event.accept()


def main():
    """Точка входа в приложение"""
    app = QApplication(sys.argv)

    # Настройка шрифтов
    font = QFont("Segoe UI", 10)
    if "Segoe UI" not in QFontDatabase.families():
        font = QFont("Arial", 10)
    app.setFont(font)

    # Создание и показ окна
    window = InvixAIMainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
