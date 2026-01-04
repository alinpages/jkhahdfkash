# -*- coding: utf-8 -*-
import asyncio
import datetime
from pathlib import Path

import flet as ft

from src.core.flet_compat import patch_flet
patch_flet(ft)

from loguru import logger

from docs.app import start_app
from src.core.checking_program import CheckingProgram
from src.core.configs import (
    program_name,
    program_version,
    date_of_program_change,
    window_width,
    window_height,
    window_resizable,
)
from src.core.sqlite_working_tools import DatabaseHandler
from src.features.account.TGAccountBIO import AccountBIO
from src.features.account.TGChek import TGChek
from src.features.account.TGConnect import TGConnect
from src.features.account.TGContact import TGContact
from src.features.account.TGCreating import CreatingGroupsAndChats
from src.features.account.TGInviting import InvitingToAGroup
from src.features.account.TGParsing import ParsingGroupMembers
from src.features.account.TGReactions import WorkingWithReactions
from src.features.account.TGSendingMessages import SendTelegramMessages
from src.features.account.TGSubUnsub import SubscribeUnsubscribeTelegram
from src.features.account.TGViewingPosts import ViewingPosts
from src.features.auth.logging_in import loging
from src.features.recording.receiving_and_recording import ReceivingAndRecording
from src.features.settings.setting import SettingPage, get_unique_filename, reaction_gui
from src.gui.main_menu import main_menu_program
from src.gui.menu import (
    inviting_menu,
    bio_editing_menu,
    settings_menu,
    menu_parsing,
    reactions_menu,
    subscribe_and_unsubscribe_menu,
    account_verification_menu,
    account_connection_menu,
    connecting_accounts_by_number_menu,
    connecting_accounts_by_session_menu,
    viewing_posts_menu,
    show_notification,
    creating_groups_and_chats_menu,
    working_with_contacts_menu,
)

# ensure log dir exists
Path("user_data/log").mkdir(parents=True, exist_ok=True)
logger.add("user_data/log/log_ERROR.log", rotation="500 KB", compression="zip", level="ERROR")


DEFAULT_ACCOUNT_FOLDERS = [
    "banned",
    "inviting",
    "bio",
    "parsing",
    "reactions",
    "reactions_list",
    "send_message",
    "subscription",
    "unsubscribe",
    "viewing",
    "contact",
    "creating",
    "answering_machine",
]


def ensure_user_data_structure() -> None:
    """
    Создаёт базовые папки проекта, чтобы интерфейс и функции не падали
    из-за отсутствующих директорий (WinError 3 / FileNotFoundError / len(None)).
    """
    base = Path("user_data")
    (base / "accounts").mkdir(parents=True, exist_ok=True)
    (base / "log").mkdir(parents=True, exist_ok=True)
    (base / "logs").mkdir(parents=True, exist_ok=True)
    (base / "message").mkdir(parents=True, exist_ok=True)
    (base / "reactions").mkdir(parents=True, exist_ok=True)

    # Доп. папки, которые используются в функциях (чтобы не падать на FileNotFoundError)
    (base / "bio").mkdir(parents=True, exist_ok=True)
    (base / "files_to_send").mkdir(parents=True, exist_ok=True)
    (base / "message" / "message").mkdir(parents=True, exist_ok=True)
    (base / "message" / "answering_machine").mkdir(parents=True, exist_ok=True)

    for name in DEFAULT_ACCOUNT_FOLDERS:
        (base / "accounts" / name).mkdir(parents=True, exist_ok=True)


def _make_view(route: str, controls: list[ft.Control]) -> ft.View:
    """
    Универсальный конструктор View.
    ВАЖНО: только keyword-аргументы — чтобы не ловить
    'got multiple values for argument controls' на разных версиях Flet.
    """
    return ft.View(route=route, controls=controls)


async def main(page: ft.Page):
    # Базовые папки должны существовать ещё до первого перехода по кнопкам.
    ensure_user_data_structure()

    page.title = f"{program_name}: {program_version} (Дата изменения {date_of_program_change})"
    page.window.width = window_width
    page.window.height = window_height
    page.window.resizable = window_resizable
    logger.info(f"Program version: {program_version}. Date of change: {date_of_program_change}")

    # Логин/инициализация — не блокируем UI и не получаем RuntimeWarning.
    try:
        asyncio.create_task(loging())
    except Exception as e:
        logger.exception(f"❌ Не удалось запланировать loging(): {e}")

    cp = CheckingProgram()

    def _ensure_top_view_matches(current_route: str) -> None:
        """
        Страховка от серого экрана:
        - если views пустой → создаём Recovery View
        - если верхний view имеет другой route → пересоздаём View с текущим route, сохраняя controls
        """
        if not page.views:
            page.views.append(
                _make_view(
                    route=current_route,
                    controls=[
                        ft.Text("⚠️ Recovery view: экран был пустым, восстановлено."),
                        ft.Text(f"route = {current_route}"),
                    ],
                )
            )
            return

        top = page.views[-1]
        top_route = getattr(top, "route", None)

        if top_route != current_route:
            controls = list(getattr(top, "controls", []) or [])
            new_view = _make_view(route=current_route, controls=controls)

            # переносим важные свойства, если они есть
            for attr in (
                "appbar",
                "bottom_appbar",
                "floating_action_button",
                "drawer",
                "end_drawer",
                "scroll",
                "vertical_alignment",
                "horizontal_alignment",
                "padding",
                "spacing",
                "bgcolor",
                "auto_scroll",
            ):
                if hasattr(top, attr):
                    try:
                        setattr(new_view, attr, getattr(top, attr))
                    except Exception:
                        pass

            page.views[-1] = new_view

    async def _safe_call(label: str, coro):
        """
        Универсальная защита: любая ошибка в функции/модуле не рушит UI.
        """
        try:
            return await coro
        except Exception as err:
            logger.exception(f"❌ Ошибка в '{label}': {err}")
            # Показать аккуратный экран ошибки на ТЕКУЩЕМ route (без серого экрана)
            page.views.append(
                _make_view(
                    route=(page.route or "/"),
                    controls=[
                        ft.Text("❌ Ошибка"),
                        ft.Text(label),
                        ft.Text(str(err)),
                    ],
                )
            )
            return None

    async def route_change(e=None):
        try:
            ensure_user_data_structure()

            # Flet-роутинг: чистим и всегда строим корневое меню
            page.views.clear()
            await _safe_call("main_menu_program", main_menu_program(page))

            current_route = page.route or "/"

            # --- routing ---
            if current_route == "/":
                pass

            # INVITING
            elif current_route == "/inviting":
                await _safe_call("inviting_menu", inviting_menu(page))
            elif current_route == "/inviting_without_limits":
                await _safe_call("check_before_inviting", cp.check_before_inviting(page=page))
                await _safe_call("inviting_without_limits", InvitingToAGroup().inviting_without_limits(page=page))
            elif current_route == "/inviting_1_time_per_hour":
                await _safe_call("check_before_inviting", cp.check_before_inviting(page=page))
                await _safe_call("launching_an_invite_once_an_hour", InvitingToAGroup().launching_an_invite_once_an_hour(page=page))
            elif current_route == "/inviting_certain_time":
                await _safe_call("check_before_inviting", cp.check_before_inviting(page=page))
                await _safe_call("schedule_invite", InvitingToAGroup().schedule_invite(page=page))
            elif current_route == "/inviting_every_day":
                await _safe_call("check_before_inviting", cp.check_before_inviting(page=page))
                await _safe_call("launching_invite_every_day", InvitingToAGroup().launching_invite_every_day_certain_time(page=page))

            # CHECKING ACCOUNTS
            elif current_route == "/account_verification_menu":
                await _safe_call("account_verification_menu", account_verification_menu(page))
            elif current_route == "/validation_check":
                await _safe_call("validation_check", TGChek().validation_check(page=page))
            elif current_route == "/checking_for_spam_bots":
                await _safe_call("checking_for_spam_bots", TGChek().checking_for_spam_bots(page=page))
            elif current_route == "/renaming_accounts":
                await _safe_call("renaming_accounts", TGChek().renaming_accounts(page=page))
            elif current_route == "/full_verification":
                await _safe_call("full_verification", TGChek().full_verification(page=page))

            # SUB / UNSUB
            elif current_route in ("/subscription_unsubscribe_menu", "/subscribe_unsubscribe"):
                await _safe_call("subscribe_and_unsubscribe_menu", subscribe_and_unsubscribe_menu(page))
            elif current_route == "/subscription_all":
                await _safe_call("checking_for_subscription_account", cp.checking_for_subscription_account(page=page))
                await _safe_call("subscribe_telegram", SubscribeUnsubscribeTelegram().subscribe_telegram(page=page))
            elif current_route == "/unsubscribe_all":
                await _safe_call("checking_for_unsubscribe_all", cp.checking_for_unsubscribe_all(page=page))
                start = datetime.datetime.now()
                logger.info("▶️ Начало Отписка")
                await _safe_call("unsubscribe_all", SubscribeUnsubscribeTelegram().unsubscribe_all(page=page))
                logger.info("🔚 Конец Отписки")
                finish = datetime.datetime.now()
                logger.info(f"Время работы: {finish - start}")

            # REACTIONS
            elif current_route in ("/reactions_menu", "/working_with_reactions"):
                await _safe_call("reactions_menu", reactions_menu(page))
            elif current_route == "/setting_reactions":
                await _safe_call("checking_for_setting_reactions", cp.checking_for_setting_reactions(page=page))
                start = datetime.datetime.now()
                logger.info("▶️ Начало Проставления реакций")
                await _safe_call("send_reaction_request", WorkingWithReactions().send_reaction_request(page))
                logger.info("🔚 Конец Проставления реакций")
                finish = datetime.datetime.now()
                logger.info(f"Время работы: {finish - start}")
            elif current_route == "/automatic_setting_of_reactions":
                await _safe_call("checking_for_setting_reactions", cp.checking_for_setting_reactions(page=page))
                start = datetime.datetime.now()
                logger.info("▶️ Начало Автоматического выставления реакций")
                await _safe_call("setting_reactions", WorkingWithReactions().setting_reactions(page=page))
                logger.info("🔚 Конец Проставления реакций")
                finish = datetime.datetime.now()
                logger.info(f"Время работы: {finish - start}")

            # VIEWING POSTS
            elif current_route == "/viewing_posts_menu":
                await _safe_call("viewing_posts_menu", viewing_posts_menu(page))
            elif current_route == "/we_are_winding_up_post_views":
                await _safe_call("checking_for_viewing_posts_menu", cp.checking_for_viewing_posts_menu(page=page))
                start = datetime.datetime.now()
                logger.info("▶️ Начало Накрутки просмотров постов")
                await _safe_call("viewing_posts_request", ViewingPosts().viewing_posts_request(page))
                logger.info("🔚 Конец Накрутки просмотров постов")
                finish = datetime.datetime.now()
                logger.info(f"Время работы: {finish - start}")

            # PARSING
            elif current_route == "/parsing":
                await _safe_call("menu_parsing", menu_parsing(page))
            elif current_route == "/parsing_single_groups":
                await _safe_call("checking_for_parsing_single_groups", cp.checking_for_parsing_single_groups(page=page))
                await _safe_call("parse_groups", ParsingGroupMembers().parse_groups(page))
            elif current_route == "/parsing_selected_group_user_subscribed":
                await _safe_call("checking_for_parsing_single_groups", cp.checking_for_parsing_single_groups(page=page))
                await _safe_call("choose_and_parse_group", ParsingGroupMembers().choose_and_parse_group(page))
            elif current_route == "/parsing_active_group_members":
                await _safe_call("checking_for_parsing_single_groups", cp.checking_for_parsing_single_groups(page=page))
                await _safe_call("entering_data_for_parsing_active", ParsingGroupMembers().entering_data_for_parsing_active(page))
            elif current_route == "/importing_a_list_of_parsed_data":
                await _safe_call(
                    "write_data_to_excel",
                    ReceivingAndRecording().write_data_to_excel(file_name="user_data/parsed_chat_participants.xlsx"),
                )
                await _safe_call("show_notification", show_notification(page, "✅ Excel сохранён: user_data/parsed_chat_participants.xlsx"))
                page.go("/parsing")
                return

            # CONTACTS
            elif current_route == "/working_with_contacts":
                await _safe_call("working_with_contacts_menu", working_with_contacts_menu(page))
            elif current_route == "/creating_contact_list":
                await _safe_call("checking_creating_contact_list", cp.checking_creating_contact_list(page=page))
                await _safe_call("open_and_read_data(contact)", DatabaseHandler().open_and_read_data("contact"))
                await _safe_call(
                    "output_the_input_field(contact)",
                    SettingPage().output_the_input_field(
                        page,
                        "Введите список номеров телефонов",
                        "contact",
                        "contact",
                        "/working_with_contacts",
                        "contact",
                        "contact",
                    ),
                )
            elif current_route == "/show_list_contacts":
                await _safe_call("checking_creating_contact_list", cp.checking_creating_contact_list(page=page))
                await _safe_call("show_account_contact_list", TGContact().show_account_contact_list(page=page))
            elif current_route == "/deleting_contacts":
                await _safe_call("checking_creating_contact_list", cp.checking_creating_contact_list(page=page))
                await _safe_call("delete_contact", TGContact().delete_contact(page=page))
            elif current_route == "/adding_contacts":
                await _safe_call("checking_creating_contact_list", cp.checking_creating_contact_list(page=page))
                await _safe_call("inviting_contact", TGContact().inviting_contact(page=page))

            # CONNECTING ACCOUNTS (menus)
            elif current_route == "/connecting_accounts":
                await _safe_call("account_connection_menu", account_connection_menu(page))
            elif current_route == "/connecting_accounts_by_number":
                await _safe_call("connecting_accounts_by_number_menu", connecting_accounts_by_number_menu(page))
            elif current_route == "/connecting_accounts_by_session":
                await _safe_call("connecting_accounts_by_session_menu", connecting_accounts_by_session_menu(page))

            # CONNECTING ACCOUNTS (dynamic routes from menu)
            elif current_route.startswith("/account_connection_number_"):
                purpose = current_route.replace("/account_connection_number_", "", 1).strip()
                if not purpose:
                    purpose = "default"
                account_dir = Path("user_data") / "accounts" / purpose
                account_dir.mkdir(parents=True, exist_ok=True)
                await _safe_call(
                    f"connecting_number_accounts({purpose})",
                    TGConnect().connecting_number_accounts(page=page, account_directory=str(account_dir), appointment=purpose),
                )

            elif current_route.startswith("/account_connection_session_"):
                purpose = current_route.replace("/account_connection_session_", "", 1).strip()
                if not purpose:
                    purpose = "default"
                account_dir = Path("user_data") / "accounts" / purpose
                account_dir.mkdir(parents=True, exist_ok=True)
                await _safe_call(
                    f"connecting_session_accounts({purpose})",
                    TGConnect.connecting_session_accounts(page=page, account_directory=str(account_dir), appointment=purpose),
                )

            # CREATING GROUPS / CHATS
            elif current_route == "/creating_groups_and_chats_menu":
                await _safe_call("creating_groups_and_chats_menu", creating_groups_and_chats_menu(page))
            elif current_route == "/creating_groups":
                await _safe_call("checking_creating_groups", cp.checking_creating_groups(page=page))
                await _safe_call("creating_groups_and_chats", CreatingGroupsAndChats().creating_groups_and_chats(page=page))

            # SENDING MESSAGES
            elif current_route in ("/sending_messages_files_via_chats", "/sending_messages_via_chats_menu"):
                await _safe_call("check_before_sending_messages_via_chats", cp.check_before_sending_messages_via_chats(page=page))
                await _safe_call("sending_messages_files_via_chats", SendTelegramMessages().sending_messages_files_via_chats(page=page))
            elif current_route == "/sending_files_to_personal_account_with_limits":
                await _safe_call("checking_sending_to_personal", cp.checking_sending_to_personal(page=page))
                await _safe_call("send_files_to_personal_chats", SendTelegramMessages().send_files_to_personal_chats(page=page))

            # BIO
            elif current_route in ("/bio_menu", "/bio_editing"):
                await _safe_call("bio_editing_menu", bio_editing_menu(page))
            elif current_route == "/edit_description":
                await _safe_call("checking_for_bio", cp.checking_for_bio(page=page))
                await _safe_call("change_bio_profile_gui", AccountBIO().change_bio_profile_gui(page))
            elif current_route == "/name_change":
                await _safe_call("checking_for_bio", cp.checking_for_bio(page=page))
                await _safe_call("change_name_profile_gui", AccountBIO().change_name_profile_gui(page))
            elif current_route == "/change_surname":
                await _safe_call("checking_for_bio", cp.checking_for_bio(page=page))
                await _safe_call("change_last_name_profile_gui", AccountBIO().change_last_name_profile_gui(page))
            elif current_route == "/edit_photo":
                await _safe_call("checking_for_bio", cp.checking_for_bio(page=page))
                await _safe_call("change_photo_profile_gui", AccountBIO().change_photo_profile_gui(page))
                await _safe_call("show_notification(photo)", show_notification(page, "🔚 Фото изменено"))
                page.go("/bio_menu")
                return
            elif current_route == "/changing_username":
                await _safe_call("checking_for_bio", cp.checking_for_bio(page=page))
                await _safe_call("change_username_profile_gui", AccountBIO().change_username_profile_gui(page))

            # SETTINGS
            elif current_route == "/settings":
                await _safe_call("settings_menu", settings_menu(page))
            elif current_route == "/recording_api_id_api_hash":
                await _safe_call("writing_api_id_api_hash", SettingPage().writing_api_id_api_hash(page))
            elif current_route == "/message_limits":
                await _safe_call("record_setting(message_limits)", SettingPage().record_setting(page, "message_limits", "Введите лимит на сообщения"))
            elif current_route == "/account_limits":
                await _safe_call("record_setting(account_limits)", SettingPage().record_setting(page, "account_limits", "Введите лимит на аккаунт"))
            elif current_route == "/proxy_entry":
                await _safe_call("creating_proxy_window", SettingPage().creating_the_main_window_for_proxy_data_entry(page))

            elif current_route == "/choice_of_reactions":
                await _safe_call("reaction_gui", reaction_gui(page))

            elif current_route in ("/time_between_subscriptions", "/time_between_subscriptionss"):
                await _safe_call("create_main_window(time_subscription)", SettingPage().create_main_window(page, variable="time_subscription", time_range=["time_subscription"]))

            elif current_route == "/changing_accounts":
                await _safe_call("create_main_window(time_changing_accounts)", SettingPage().create_main_window(page, variable="time_changing_accounts", time_range=["time_changing_accounts"]))

            elif current_route == "/recording_the_time_between_messages":
                await _safe_call("create_main_window(time_sending_messages)", SettingPage().create_main_window(page, variable="time_sending_messages", time_range=["time_sending_messages"]))

            elif current_route == "/time_between_invites_sending_messages":
                await _safe_call("create_main_window(time_inviting)", SettingPage().create_main_window(page, variable="time_inviting", time_range=["time_inviting"]))

            elif current_route == "/message_recording":
                Path("user_data/message").mkdir(parents=True, exist_ok=True)
                await _safe_call(
                    "recording_text_for_sending_messages",
                    SettingPage().recording_text_for_sending_messages(
                        page,
                        label="Введите текст сообщений (можно несколько строк)",
                        unique_filename=get_unique_filename("user_data/message/message"),
                    ),
                )

            elif current_route == "/link_entry":
                await _safe_call(
                    "output_the_input_field(links_inviting)",
                    SettingPage().output_the_input_field(
                        page,
                        label="Введите ссылки для инвайтинга (каждая с новой строки)",
                        table_name="links_inviting",
                        column_name="links_inviting",
                        route="/settings",
                        name_file="links_inviting",
                        into_columns="links_inviting",
                    ),
                )

            elif current_route == "/forming_list_of_chats_channels":
                await _safe_call(
                    "output_the_input_field(writing_group_links)",
                    SettingPage().output_the_input_field(
                        page,
                        label="Введите ссылки на чаты/каналы (каждая с новой строки)",
                        table_name="writing_group_links",
                        column_name="writing_group_links",
                        route="/settings",
                        name_file="writing_group_links",
                        into_columns="writing_group_links",
                    ),
                )

            elif current_route == "/recording_reaction_link":
                Path("user_data/reactions").mkdir(parents=True, exist_ok=True)
                await _safe_call(
                    "recording_text_for_sending_messages(reaction_link)",
                    SettingPage().recording_text_for_sending_messages(
                        page,
                        label="Введите ссылку на канал/чат для реакций (одна строка)",
                        unique_filename="user_data/reactions/link_channel.json",
                    ),
                )

            # OPTIONAL: username list route (часто встречается в меню)
            elif current_route == "/creating_username_list":
                await _safe_call(
                    "output_the_input_field(usernames)",
                    SettingPage().output_the_input_field(
                        page,
                        label="Введите список username (по одному в строке)",
                        table_name="usernames",
                        column_name="username",
                        route="/settings",
                        name_file="usernames",
                        into_columns="username",
                    ),
                )

            # DOCUMENTATION
            elif current_route == "/documentation":
                page.views.append(_make_view(route=current_route, controls=[ft.Text("Открываю документацию...")]))
                page.update()
                try:
                    start_app()
                except Exception as err:
                    logger.exception(f"❌ Ошибка открытия документации: {err}")
                page.go("/")
                return

            else:
                # Явный экран неизвестного маршрута (не серый)
                page.views.append(
                    _make_view(
                        route=current_route,
                        controls=[
                            ft.Text("⚠️ Неизвестный маршрут"),
                            ft.Text(f"route = {current_route}"),
                            ft.Text("Проверь: on_click -> page.go('/...') в меню и наличие обработчика route в main.py."),
                        ],
                    )
                )

            _ensure_top_view_matches(current_route)
            page.update()

        except Exception as error:
            logger.exception(f"❌ Ошибка UI/Route: {error}")
            page.views.clear()
            page.views.append(
                _make_view(
                    route=(page.route or "/"),
                    controls=[ft.Text("❌ Ошибка UI/Route"), ft.Text(str(error))],
                )
            )
            page.update()

    def view_pop(view):
        try:
            if page.views:
                page.views.pop()
            if not page.views:
                page.go("/")
                return
            top_view = page.views[-1]
            target_route = getattr(top_view, "route", None) or "/"
            page.go(str(target_route))
        except Exception as err:
            logger.exception(f"❌ Ошибка view_pop: {err}")
            page.go("/")

    def _on_route_change(e):
        asyncio.create_task(route_change(e))

    page.on_route_change = _on_route_change
    page.on_view_pop = view_pop

    # Первый рендер
    await route_change(None)


if __name__ == "__main__":
    # Правильный запуск на Flet 0.70+
    try:
        ft.run(main)
    except Exception:
        # на всякий случай (старые окружения)
        ft.app(target=main)
