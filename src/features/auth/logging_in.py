# -*- coding: utf-8 -*-
"""src.features.auth.logging_in

В исходнике этот модуль использовался для:
1) Логирования инфо о номере телефона (страна/оператор)
2) Определения страны по IP (для прокси-чекера)
3) (Раньше) отправки логов в Telegram — это мы отключили, чтобы не ломать запуск.

Эта версия сохраняет совместимость с проектом:
- getting_phone_number_data_by_phone_number()
- get_country_flag()
и НЕ делает никаких сетевых действий автоматически при импорте.
"""

from __future__ import annotations

import datetime
import json
from typing import Tuple
from urllib.request import urlopen

from loguru import logger

import phonenumbers
from phonenumbers import carrier, geocoder

from src.core.configs import program_version, date_of_program_change, program_name


def getting_phone_number_data_by_phone_number(phone_numbers: str) -> None:
    """Логирует страну и оператора по номеру телефона.
    Проект вызывает эту функцию как лог (return нигде не используется).

    Args:
        phone_numbers: номер без '+' (например: '380XXXXXXXXX')
    """
    try:
        cleaned = "".join(ch for ch in str(phone_numbers) if ch.isdigit())
        if not cleaned:
            logger.warning("Phone is empty/invalid: %r", phone_numbers)
            return

        number = phonenumbers.parse(f"+{cleaned}", None)
        country_name = geocoder.description_for_number(number, "ru") or ""
        operator_name = carrier.name_for_number(number, "ru") or ""

        logger.info(f"Номер: {cleaned}, Оператор: {operator_name}, Страна: {country_name}")
    except Exception as e:
        logger.warning(f"Не удалось распарсить номер {phone_numbers!r}: {e}")


def get_country_flag(ip_address: str) -> Tuple[str, str]:
    """Определение страны по IP через https://ipwho.is/.
    Возвращает (emoji_flag, country_name).
    """
    try:
        ipwhois = json.load(urlopen(f"https://ipwho.is/{ip_address}"))
        flag = (ipwhois.get("flag") or {}).get("emoji") or "🏳️"
        country = ipwhois.get("country") or "🌍"
        return flag, country
    except Exception as e:
        logger.debug(f"get_country_flag failed for {ip_address!r}: {e}")
        return "🏳️", "🌍"


async def loging() -> None:
    """Локально логируем запуск (без Telegram-отправок)."""
    message = (
        f"🚀 {program_name} старт\n"
        f"🕒 Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"🔧 Version: {program_version}\n"
        f"📅 Date of change: {date_of_program_change}"
    )
    logger.info(message)
