# -*- coding: utf-8 -*-
"""
Установка зависимостей + подготовка папок.

✅ Основные правки:
- Используем `python -m pip`, чтобы гарантировать установку в текущий интерпретатор/venv.
- Создаём отсутствующие директории (в т.ч. user_data/message).
- Создаём шаблон user_data/config/config.ini, если его нет.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
USER_DATA_DIR = PROJECT_ROOT / "user_data"
CONFIG_DIR = USER_DATA_DIR / "config"
CONFIG_MAIN = CONFIG_DIR / "config.ini"

DEFAULT_CONFIG_INI = """# TelegramMaster - основной конфиг
# Заполните telegram_settings.id и telegram_settings.hash (API ID / API HASH).

[telegram_settings]
id =
hash =

[account_limits]
account_limits = 40

[time_changing_accounts]
time_changing_accounts_1 = 10
time_changing_accounts_2 = 20

[time_subscription]
time_subscription_1 = 25
time_subscription_2 = 55

[time_inviting]
time_inviting_1 = 25
time_inviting_2 = 55

[time_sending_messages]
time_sending_messages_1 = 20
time_sending_messages_2 = 45

[time_activity_user]
time_activity_user_1 = 2
time_activity_user_2 = 7

[hour_minutes_every_day]
hour = 12
minutes = 00
"""


def run(cmd: list[str]) -> None:
    print(">>", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(PROJECT_ROOT))


def ensure_folders() -> None:
    # Базовые папки
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    (USER_DATA_DIR / "accounts").mkdir(parents=True, exist_ok=True)
    (USER_DATA_DIR / "message").mkdir(parents=True, exist_ok=True)
    (USER_DATA_DIR / "message" / "answering_machine").mkdir(parents=True, exist_ok=True)

    # Папки аккаунтов (как в исходнике)
    for folder_name in [
        "subscription", "unsubscribe", "inviting", "parsing", "reactions",
        "creating", "contact", "send_message", "answering_machine", "bio", "viewing",
        "banned", "deleted",
    ]:
        (USER_DATA_DIR / "accounts" / folder_name).mkdir(parents=True, exist_ok=True)

    # Основной конфиг
    if not CONFIG_MAIN.exists():
        CONFIG_MAIN.write_text(DEFAULT_CONFIG_INI, encoding="utf-8")
        print(f"[OK] Создан шаблон конфига: {CONFIG_MAIN}")


def main() -> None:
    ensure_folders()

    # Обновляем pip и ставим зависимости
    run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

    print("\n✅ Готово. Теперь запускай через: python main.py")


if __name__ == "__main__":
    main()
