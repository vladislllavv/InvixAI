"""
Модуль конвертации валют (RMB ↔ USD)
"""
import requests
from typing import Optional

import config


class CurrencyConverter:
    """Конвертер валют с автоматическим получением курса"""

    def __init__(self):
        self.usd_to_rmb = config.DEFAULT_USD_TO_RMB
        self.rmb_to_usd = 1.0 / self.usd_to_rmb
        self.last_update = None

    def fetch_live_rate(self) -> bool:
        """Получение актуального курса USD/CNY с exchangerate-api.com"""
        try:
            # Бесплатный API для получения курсов валют
            url = "https://api.exchangerate-api.com/v4/latest/USD"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                cny_rate = data['rates'].get('CNY')
                if cny_rate:
                    self.usd_to_rmb = cny_rate
                    self.rmb_to_usd = 1.0 / cny_rate
                    print(f"[Currency] Получен курс: 1 USD = {self.usd_to_rmb:.4f} RMB")
                    return True

            # Запасной вариант - API ЦБ РФ
            return self._fetch_cbrf_rate()

        except Exception as e:
            print(f"[Currency] Ошибка получения курса: {e}")
            print(f"[Currency] Используем курс по умолчанию: 1 USD = {self.usd_to_rmb:.2f} RMB")
            return False

    def _fetch_cbrf_rate(self) -> bool:
        """Запасной метод: получение курса через ЦБ РФ"""
        try:
            url = "https://www.cbr-xml-daily.ru/daily_json.js"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                usd_rate = data['Valute']['USD']['Value']
                cny_rate = data['Valute']['CNY']['Value'] / data['Valute']['CNY']['Nominal']

                if usd_rate and cny_rate:
                    # Пересчитываем USD → CNY через рубль
                    self.usd_to_rmb = usd_rate / cny_rate
                    self.rmb_to_usd = 1.0 / self.usd_to_rmb
                    print(f"[Currency] Получен курс (ЦБ РФ): 1 USD = {self.usd_to_rmb:.4f} RMB")
                    return True
        except Exception as e:
            print(f"[Currency] Ошибка получения курса ЦБ РФ: {e}")

        return False

    def rmb_to_usd_amount(self, rmb_amount: float) -> float:
        """Конвертация суммы из RMB в USD"""
        return round(rmb_amount * self.rmb_to_usd, 2)

    def get_rate_display(self) -> str:
        """Отображение текущего курса"""
        return f"1 USD = {self.usd_to_rmb:.2f} RMB"
