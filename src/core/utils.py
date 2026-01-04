# -*- coding: utf-8 -*-
import asyncio
import json
import os
import os.path
import random  # Импортируем модуль random, чтобы генерировать случайное число

from loguru import logger
from pathlib import Path


from src.core.sqlite_working_tools import DatabaseHandler

import inspect
from typing import Any, Awaitable, Callable, Optional

def spawn(coro: Awaitable[Any]) -> "asyncio.Task[Any]":
    """Безопасно планирует корутину в текущем event loop (Flet/asyncio)."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.get_event_loop()
    return loop.create_task(coro)

def event_handler(fn: Callable[..., Any]) -> Callable[[Any], None]:
    """Адаптер для Flet callbacks: принимает sync/async функции и не теряет корутины."""
    def _handler(e: Any) -> None:
        try:
            res = fn(e)
        except TypeError:
            # некоторые обработчики объявлены без параметров
            res = fn()
        if inspect.isawaitable(res):
            spawn(res)  # type: ignore[arg-type]
    return _handler


def read_json_file(filename):
    """
    Чтение данных из файла JSON.

    :param filename: Полный путь к файлу JSON.
    :return:         Данные из файла JSON в виде словаря.
    """
    with open(filename, 'r', encoding="utf-8") as file:
        data = json.load(file)
    return data


def all_find_files(directory_path) -> list:
    """
    Поиск файлов в директории.

    ✅ Никогда не падает, если директории нет.
    ✅ Если директории нет — создаёт её и возвращает пустой список.

    :param directory_path:  Путь к директории
    :return list:           Список имён найденных файлов
    """
    try:
        p = Path(directory_path)
        p.mkdir(parents=True, exist_ok=True)
        return [x.name for x in p.iterdir() if x.is_file()]
    except Exception as error:
        logger.exception(f"❌ Ошибка! Не удалось прочитать директорию: {directory_path}. Ошибка: {error}")
        return []


def find_filess(directory_path: str | None = None, file_format: str = 'json', *, extension: str | None = None, directory: str | None = None):
    """Return list of files in directory that match extension.

    Compatibility: callers may pass `directory=` and/or `extension=`.
    """
    if directory_path is None and directory is not None:
        directory_path = directory
    if directory_path is None:
        return []
    if extension is not None and (file_format is None or file_format == 'json'):
        file_format = extension
    if isinstance(file_format, str) and file_format.startswith('.'):
        file_format = file_format[1:]
    directory_path = os.path.abspath(directory_path)
    if not os.path.isdir(directory_path):
        return []
    out = []
    ext = str(file_format).lower()
    for name in os.listdir(directory_path):
        if name.lower().endswith(f'.{ext}'):
            out.append(os.path.join(directory_path, name))
    return out
def find_folders(directory_path: str):
    """
    Возвращает список папок в директории.

    ✅ Никогда не выбрасывает FileNotFoundError наружу.
    ✅ Если директории нет — создаёт её и возвращает пустой список.
    """
    try:
        p = Path(directory_path)
        p.mkdir(parents=True, exist_ok=True)

        folders = [x.name for x in p.iterdir() if x.is_dir()]
        return folders

    except Exception as error:
        logger.exception(f"❌ Ошибка! Не удалось прочитать директорию: {directory_path}. Ошибка: {error}")
        return []



def find_files(directory_path=None, extension='json', *, file_format=None, directory=None) -> list:
    """Return list of files in directory that match extension.

    Compatibility:
      - old: find_files(path, extension)
      - kwargs: directory=..., extension=...
      - new:  file_format=...
    """
    if directory_path is None and directory is not None:
        directory_path = directory
    if directory_path is None:
        return []
    if file_format is not None:
        extension = file_format
    if isinstance(extension, str) and extension.startswith('.'):
        extension = extension[1:]
    directory_path = os.path.abspath(directory_path)
    if not os.path.isdir(directory_path):
        return []
    out = []
    ext = str(extension).lower()
    for name in os.listdir(directory_path):
        if name.lower().endswith(f'.{ext}'):
            out.append(os.path.join(directory_path, name))
    return out
def working_with_accounts(account_folder, new_account_folder) -> None:
    """
    Перемещение файла аккаунта (session/json) из одного места в другое.

    Исторически `new_account_folder` передавался как *полный путь назначения* (включая имя файла), например:
        user_data/accounts/banned/name.session

    В старой версии был баг: при отсутствии папки назначения вызывался os.makedirs(полный_путь_к_файлу),
    создавая директорию с именем файла (*.session), после чего os.replace падал.

    ✅ Создаёт родительские директории назначения.
    ✅ Корректно обрабатывает случай, когда `new_account_folder` — это директория.
    """
    try:
        src = Path(str(account_folder))
        dst = Path(str(new_account_folder))

        # Если в dst передали директорию — переносим внутрь с исходным именем
        if str(new_account_folder).endswith(("/", "\\")) or dst.suffix == "":
            # dst.suffix == '' тоже может означать папку
            dst.mkdir(parents=True, exist_ok=True)
            dst = dst / src.name
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)

        # os.replace атомарнее, чем shutil.move
        src_str = str(src)
        dst_str = str(dst)
        os.replace(src_str, dst_str)

    except FileNotFoundError:
        # источника нет — просто выходим
        return
    except PermissionError as error:
        logger.error(f"❌ Ошибка: {error}")
        logger.error("❌ Не удалось перенести файлы в нужную папку")
    except Exception as error:
        logger.exception(f"❌ Ошибка: {error}")


async def record_inviting_results(time_range_1: int, time_range_2: int, username: str) -> None:
    """
    Запись результатов inviting, отправка сообщений в базу данных.

    :param time_range_1:  - диапазон времени смены аккаунта
    :param time_range_2:  - диапазон времени смены аккаунта
    :param username: - username аккаунта
    """
    logger.info(f'Удаляем с базы данных username {username[0]}')
    # Открываем базу с аккаунтами и с выставленными лимитами
    await DatabaseHandler().delete_row_db(table="members", column="username", value=username[0])
    # Смена username через случайное количество секунд
    await record_and_interrupt(time_range_1, time_range_2)


async def record_and_interrupt(time_range_1, time_range_2) -> None:
    """
    Запись данных в базу данных и прерывание выполнения кода.

    :param time_range_1:  - диапазон времени смены аккаунта
    :param time_range_2:  - диапазон времени смены аккаунта
    """
    # Смена аккаунта через случайное количество секунд
    selected_shift_time = random.randrange(int(time_range_1), int(time_range_2))
    logger.info(f"Переход к новому username через {selected_shift_time} секунд")
    await asyncio.sleep(selected_shift_time)
