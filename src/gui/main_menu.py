# -*- coding: utf-8 -*-
import flet as ft

from src.core.configs import BUTTON_HEIGHT, small_button_width, line_width_button, program_name
from src.core.localization import (
    inviting_ru,
    we_are_winding_up_post_views_ru,
    editing_bio,
    working_with_contacts_menu_ru,
    subscribe_unsubscribe,
    checking_accounts,
    connecting_accounts,
    working_with_reactions,
    parsing,
    settings,
    main_menu,
    creating_groups_chats,
    text_1,
    text_link_1,
    text_2,
    text_link_2,
    documentation,
    sending_personal_messages_with_limits_ru,
    sending_messages_via_chats_ru,
)


async def main_menu_program(page: ft.Page):
    """Главное меню программы (совместимо с Flet 0.70+)."""

    header = ft.Text(
        program_name,
        size=26,
        weight=ft.FontWeight.BOLD,
    )

    links = ft.Column(
        [
            ft.Text(
                spans=[
                    ft.TextSpan(text_1),
                    ft.TextSpan(
                        text_link_1,
                        ft.TextStyle(decoration=ft.TextDecoration.UNDERLINE),
                        url=text_link_1,
                    ),
                ]
            ),
            ft.Text(
                spans=[
                    ft.TextSpan(text_2),
                    ft.TextSpan(
                        text_link_2,
                        ft.TextStyle(decoration=ft.TextDecoration.UNDERLINE),
                        url=text_link_2,
                    ),
                ]
            ),
        ],
        spacing=6,
    )

    buttons = ft.Column(
        [
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=inviting_ru,  # <-- ВАЖНО: content вместо text
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/inviting"),
                    ),
                    ft.ElevatedButton(
                        content=parsing,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/parsing"),
                    ),
                ]
            ),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=working_with_contacts_menu_ru,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/working_with_contacts"),
                    ),
                    ft.ElevatedButton(
                        content=subscribe_unsubscribe,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/subscription_unsubscribe_menu"),
                    ),
                ]
            ),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=working_with_reactions,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/reactions_menu"),
                    ),
                    ft.ElevatedButton(
                        content=editing_bio,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/bio_menu"),
                    ),
                ]
            ),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=connecting_accounts,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/connecting_accounts"),
                    ),
                    ft.ElevatedButton(
                        content=checking_accounts,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/account_verification_menu"),
                    ),
                ]
            ),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=creating_groups_chats,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/creating_groups_and_chats_menu"),
                    ),
                    ft.ElevatedButton(
                        content=sending_personal_messages_with_limits_ru,
                        width=small_button_width,
                        height=BUTTON_HEIGHT,
                        on_click=lambda _: page.go("/sending_files_to_personal_account_with_limits"),
                    ),
                ]
            ),
            ft.ElevatedButton(
                content=we_are_winding_up_post_views_ru,
                width=line_width_button,
                height=BUTTON_HEIGHT,
                on_click=lambda _: page.go("/viewing_posts_menu"),
            ),
            ft.ElevatedButton(
                content=settings,
                width=line_width_button,
                height=BUTTON_HEIGHT,
                on_click=lambda _: page.go("/settings"),
            ),
            ft.ElevatedButton(
                content=documentation,
                width=line_width_button,
                height=BUTTON_HEIGHT,
                on_click=lambda _: page.go("/documentation"),
            ),
            ft.ElevatedButton(
                content=sending_messages_via_chats_ru,
                width=line_width_button,
                height=BUTTON_HEIGHT,
                on_click=lambda _: page.go("/sending_messages_files_via_chats"),
            ),
        ],
        spacing=10,
    )

    content = ft.Column(
        [
            header,
            links,
            ft.Divider(height=12),
            buttons,
        ],
        spacing=10,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    # Root view
    page.views.append(
        ft.View(route="/", controls=[
                ft.AppBar(title=ft.Text(main_menu), bgcolor=ft.colors.SURFACE_VARIANT),
                ft.Container(content=content, padding=14),
            ],
        )
    )
