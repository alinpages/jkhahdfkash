# -*- coding: utf-8 -*-
"""
Единая точка чтения конфигов TelegramMaster.

Правки:
- Нет "None" там, где дальше идет арифметика / sleep().
- API ID приводится к int (Telethon ожидает int).
- Пути делаются абсолютными (не зависят от cwd).
- Если user_data/config/config.ini отсутствует — создаётся шаблон.
- В конце файла есть exports (глобальные переменные) для старых импортов:
  BUTTON_WIDTH, time_activity_user_2 и т.д.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple


# -------- Paths (root-safe) --------
PROJECT_ROOT = Path(__file__).resolve().parents[2]  # .../MASTER PRO (корень проекта)
USER_DATA_DIR = PROJECT_ROOT / "user_data"
CONFIG_DIR = USER_DATA_DIR / "config"

CONFIG_MAIN = CONFIG_DIR / "config.ini"
CONFIG_GUI = CONFIG_DIR / "config_gui.ini"
CONFIG_PATH = CONFIG_DIR / "config_path.ini"


_DEFAULT_CONFIG_INI = """# TelegramMaster - основной конфиг
# Заполните telegram_settings.id и telegram_settings.hash (API ID / API HASH).
# Остальные параметры можно оставить по умолчанию и изменить в меню "Настройки".

[telegram_settings]
id =
hash =

[account_limits]
# Сколько действий (инвайт/сообщения) на 1 аккаунт за один запуск
account_limits = 40

[time_changing_accounts]
# Пауза перед сменой аккаунта (сек)
time_changing_accounts_1 = 10
time_changing_accounts_2 = 20

[time_subscription]
# Пауза между подписками (сек)
time_subscription_1 = 25
time_subscription_2 = 55

[time_inviting]
# Пауза между инвайтами (сек)
time_inviting_1 = 25
time_inviting_2 = 55

[time_sending_messages]
# Пауза между сообщениями (сек)
time_sending_messages_1 = 20
time_sending_messages_2 = 45

[time_activity_user]
# "Активность пользователя" (дни) – диапазон для фильтрации (если используется)
time_activity_user_1 = 2
time_activity_user_2 = 7

[hour_minutes_every_day]
# Время ежедневного запуска (если используется)
hour = 12
minutes = 00
"""

_DEFAULT_CONFIG_GUI_INI = """# TelegramMaster - GUI конфиг (можно менять через меню)
[line_width_button]
line_width_button = 730

[height_button]
height_button = 45

[small_button_width]
small_button_width = 180

[line_width]
line_width = 820

[program_name]
program_name = TelegramMaster

[program_version]
program_version = 2.x

[date_of_program_change]
date_of_program_change =

[window_width]
window_width = 900

[window_height]
window_height = 700

[window_resizable]
window_resizable = true
"""

_DEFAULT_CONFIG_PATH_INI = """# TelegramMaster - пути (можно оставить дефолт)
[path_parsing_folder]
path_parsing_folder = user_data/accounts/parsing

[path_inviting_folder]
path_inviting_folder = user_data/accounts/inviting

[path_subscription_folder]
path_subscription_folder = user_data/accounts/subscription

[path_unsubscribe_folder]
path_unsubscribe_folder = user_data/accounts/unsubscribe

[path_reactions_folder]
path_reactions_folder = user_data/accounts/reactions

[path_contact_folder]
path_contact_folder = user_data/accounts/contact

[path_creating_folder]
path_creating_folder = user_data/accounts/creating

[path_send_message_folder]
path_send_message_folder = user_data/accounts/send_message

[path_bio_folder]
path_bio_folder = user_data/accounts/bio

[path_viewing_folder]
path_viewing_folder = user_data/accounts/viewing

[path_accounts_folder]
path_accounts_folder = user_data/accounts

[path_send_message_folder_answering_machine]
path_send_message_folder_answering_machine = user_data/accounts/answering_machine

[path_send_message_folder_answering_machine_message]
path_send_message_folder_answering_machine_message = user_data/message/answering_machine

[path_folder_with_messages]
path_folder_with_messages = user_data/message

[path_folder_database]
path_folder_database = user_data/software_database.db
"""


@dataclass(frozen=True)
class Defaults:
    # Паузы/лимиты (секунды)
    time_changing_accounts_1: int = 10
    time_changing_accounts_2: int = 20

    time_subscription_1: int = 25
    time_subscription_2: int = 55

    time_inviting_1: int = 25
    time_inviting_2: int = 55

    time_sending_messages_1: int = 20
    time_sending_messages_2: int = 45

    # "активность" (дни)
    time_activity_user_1: int = 2
    time_activity_user_2: int = 7

    # лимит действий на аккаунт
    account_limits: int = 40

    # время ежедневного запуска
    hour: str = "12"
    minutes: str = "00"

    # GUI defaults
    line_width_button: int = 730
    height_button: int = 45
    small_button_width: int = 180
    line_width: int = 820
    program_name: str = "TelegramMaster"
    program_version: str = "2.x"
    date_of_program_change: str = ""
    window_width: int = 900
    window_height: int = 700
    window_resizable: bool = True


class ConfigReader:
    """Читает 3 конфигурационных файла: config.ini, config_gui.ini, config_path.ini."""

    def __init__(self) -> None:
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

        # Создаём шаблоны, если файлов нет
        if not CONFIG_MAIN.exists():
            CONFIG_MAIN.write_text(_DEFAULT_CONFIG_INI, encoding="utf-8")
        if not CONFIG_GUI.exists():
            CONFIG_GUI.write_text(_DEFAULT_CONFIG_GUI_INI, encoding="utf-8")
        if not CONFIG_PATH.exists():
            CONFIG_PATH.write_text(_DEFAULT_CONFIG_PATH_INI, encoding="utf-8")

        self.config = configparser.ConfigParser()
        self.config_gui = configparser.ConfigParser()
        self.config_path = configparser.ConfigParser()

        self.config.read(CONFIG_MAIN, encoding="utf-8")
        self.config_gui.read(CONFIG_GUI, encoding="utf-8")
        self.config_path.read(CONFIG_PATH, encoding="utf-8")

        self.defaults = Defaults()

    # ---------- helpers ----------
    @staticmethod
    def _abs_path(value: str | None) -> str | None:
        if not value:
            return None
        p = Path(value)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        return str(p)

    def _get_int(self, section: str, key: str, fallback: int) -> int:
        try:
            return self.config.getint(section, key, fallback=fallback)
        except Exception:
            return fallback

    def _get_str(self, section: str, key: str, fallback: str) -> str:
        try:
            return self.config.get(section, key, fallback=fallback)
        except Exception:
            return fallback

    def _get_gui_int(self, section: str, key: str, fallback: int) -> int:
        try:
            return self.config_gui.getint(section, key, fallback=fallback)
        except Exception:
            return fallback

    def _get_gui_str(self, section: str, key: str, fallback: str) -> str:
        try:
            return self.config_gui.get(section, key, fallback=fallback)
        except Exception:
            return fallback

    def _get_gui_bool(self, section: str, key: str, fallback: bool) -> bool:
        try:
            return self.config_gui.getboolean(section, key, fallback=fallback)
        except Exception:
            return fallback

    def _get_path(self, section: str, key: str, fallback: str | None) -> str | None:
        try:
            v = self.config_path.get(section, key, fallback=fallback)
        except Exception:
            v = fallback
        return self._abs_path(v)

    # ---------- timings / limits ----------
    def get_config_time_changing_accounts(self) -> Tuple[int, int]:
        return (
            self._get_int("time_changing_accounts", "time_changing_accounts_1", self.defaults.time_changing_accounts_1),
            self._get_int("time_changing_accounts", "time_changing_accounts_2", self.defaults.time_changing_accounts_2),
        )

    def get_time_subscription(self) -> Tuple[int, int]:
        return (
            self._get_int("time_subscription", "time_subscription_1", self.defaults.time_subscription_1),
            self._get_int("time_subscription", "time_subscription_2", self.defaults.time_subscription_2),
        )

    def get_time_inviting(self) -> Tuple[int, int]:
        return (
            self._get_int("time_inviting", "time_inviting_1", self.defaults.time_inviting_1),
            self._get_int("time_inviting", "time_inviting_2", self.defaults.time_inviting_2),
        )

    def get_time_sending_messages(self) -> Tuple[int, int]:
        return (
            self._get_int("time_sending_messages", "time_sending_messages_1", self.defaults.time_sending_messages_1),
            self._get_int("time_sending_messages", "time_sending_messages_2", self.defaults.time_sending_messages_2),
        )

    def get_limits(self) -> int:
        return self._get_int("account_limits", "account_limits", self.defaults.account_limits)

    def get_time_activity_user(self) -> Tuple[int, int]:
        return (
            self._get_int("time_activity_user", "time_activity_user_1", self.defaults.time_activity_user_1),
            self._get_int("time_activity_user", "time_activity_user_2", self.defaults.time_activity_user_2),
        )

    def get_api_id_data_api_hash_data(self) -> Tuple[Optional[int], Optional[str]]:
        api_id_raw = self.config.get("telegram_settings", "id", fallback="").strip()
        api_hash = self.config.get("telegram_settings", "hash", fallback="").strip()

        api_id: Optional[int] = None
        if api_id_raw:
            try:
                api_id = int(api_id_raw)
            except ValueError:
                api_id = None

        return api_id, (api_hash or None)

    def get_hour_minutes_every_day(self) -> Tuple[str, str]:
        return (
            self._get_str("hour_minutes_every_day", "hour", self.defaults.hour),
            self._get_str("hour_minutes_every_day", "minutes", self.defaults.minutes),
        )

    # ---------- GUI ----------
    def get_line_width_button(self) -> int:
        return self._get_gui_int("line_width_button", "line_width_button", self.defaults.line_width_button)

    def get_line_height_button(self) -> int:
        return self._get_gui_int("height_button", "height_button", self.defaults.height_button)

    def get_small_button_width(self) -> int:
        return self._get_gui_int("small_button_width", "small_button_width", self.defaults.small_button_width)

    def get_line_width(self) -> int:
        return self._get_gui_int("line_width", "line_width", self.defaults.line_width)

    def program_name(self) -> str:
        return self._get_gui_str("program_name", "program_name", self.defaults.program_name)

    def program_version(self) -> str:
        return self._get_gui_str("program_version", "program_version", self.defaults.program_version)

    def date_of_program_change(self) -> str:
        return self._get_gui_str("date_of_program_change", "date_of_program_change", self.defaults.date_of_program_change)

    def window_width(self) -> int:
        return self._get_gui_int("window_width", "window_width", self.defaults.window_width)

    def window_height(self) -> int:
        return self._get_gui_int("window_height", "window_height", self.defaults.window_height)

    def window_resizable(self) -> bool:
        return self._get_gui_bool("window_resizable", "window_resizable", self.defaults.window_resizable)

    # ---------- Paths ----------
    def path_parsing_folder(self) -> str | None:
        return self._get_path("path_parsing_folder", "path_parsing_folder", "user_data/accounts/parsing")

    def path_inviting_folder(self) -> str | None:
        return self._get_path("path_inviting_folder", "path_inviting_folder", "user_data/accounts/inviting")

    def path_subscription_folder(self) -> str | None:
        return self._get_path("path_subscription_folder", "path_subscription_folder", "user_data/accounts/subscription")

    def path_unsubscribe_folder(self) -> str | None:
        return self._get_path("path_unsubscribe_folder", "path_unsubscribe_folder", "user_data/accounts/unsubscribe")

    def path_reactions_folder(self) -> str | None:
        return self._get_path("path_reactions_folder", "path_reactions_folder", "user_data/accounts/reactions")

    def path_contact_folder(self) -> str | None:
        return self._get_path("path_contact_folder", "path_contact_folder", "user_data/accounts/contact")

    def path_creating_folder(self) -> str | None:
        return self._get_path("path_creating_folder", "path_creating_folder", "user_data/accounts/creating")

    def path_send_message_folder(self) -> str | None:
        return self._get_path("path_send_message_folder", "path_send_message_folder", "user_data/accounts/send_message")

    def path_bio_folder(self) -> str | None:
        return self._get_path("path_bio_folder", "path_bio_folder", "user_data/accounts/bio")

    def path_viewing_folder(self) -> str | None:
        return self._get_path("path_viewing_folder", "path_viewing_folder", "user_data/accounts/viewing")

    def path_accounts_folder(self) -> str | None:
        return self._get_path("path_accounts_folder", "path_accounts_folder", "user_data/accounts")

    def path_send_message_folder_answering_machine(self) -> str | None:
        return self._get_path(
            "path_send_message_folder_answering_machine",
            "path_send_message_folder_answering_machine",
            "user_data/accounts/answering_machine",
        )

    def path_send_message_folder_answering_machine_message(self) -> str | None:
        return self._get_path(
            "path_send_message_folder_answering_machine_message",
            "path_send_message_folder_answering_machine_message",
            "user_data/message/answering_machine",
        )

    def path_folder_with_messages(self) -> str | None:
        return self._get_path("path_folder_with_messages", "path_folder_with_messages", "user_data/message")

    def path_folder_database(self) -> str | None:
        return self._get_path("path_folder_database", "path_folder_database", "user_data/software_database.db")


# ---------- exports (backward-compatible with old imports) ----------
CR = ConfigReader()

# Timings / limits
time_changing_accounts_1, time_changing_accounts_2 = CR.get_config_time_changing_accounts()
time_subscription_1, time_subscription_2 = CR.get_time_subscription()
time_inviting_1, time_inviting_2 = CR.get_time_inviting()
time_sending_messages_1, time_sending_messages_2 = CR.get_time_sending_messages()

account_limits = CR.get_limits()

time_activity_user_1, time_activity_user_2 = CR.get_time_activity_user()

hour_every_day, minutes_every_day = CR.get_hour_minutes_every_day()

# GUI
line_width_button = CR.get_line_width_button()
BUTTON_HEIGHT = CR.get_line_height_button()
small_button_width = CR.get_small_button_width()
line_width = CR.get_line_width()

BUTTON_WIDTH = line_width_button  # alias for old GUI imports

program_name = CR.program_name()
program_version = CR.program_version()
date_of_program_change = CR.date_of_program_change()
window_width = CR.window_width()
window_height = CR.window_height()
window_resizable = CR.window_resizable()

# Paths
path_parsing_folder = CR.path_parsing_folder()
path_inviting_folder = CR.path_inviting_folder()
path_subscription_folder = CR.path_subscription_folder()
path_unsubscribe_folder = CR.path_unsubscribe_folder()
path_reactions_folder = CR.path_reactions_folder()
path_contact_folder = CR.path_contact_folder()
path_creating_folder = CR.path_creating_folder()
path_send_message_folder = CR.path_send_message_folder()
path_bio_folder = CR.path_bio_folder()
path_viewing_folder = CR.path_viewing_folder()
path_accounts_folder = CR.path_accounts_folder()

path_send_message_folder_answering_machine = CR.path_send_message_folder_answering_machine()
path_send_message_folder_answering_machine_message = CR.path_send_message_folder_answering_machine_message()
path_folder_with_messages = CR.path_folder_with_messages()
path_folder_database = CR.path_folder_database()
