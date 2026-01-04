# -*- coding: utf-8 -*-
"""Flet compatibility layer.

This project is used on machines with different Flet versions.
Flet changed a few APIs across releases, for example:

- `ft.colors` (old) vs `ft.Colors` (new)
- `ft.icons`  (old) vs `ft.Icons`  (new)
- Buttons: some versions accept `text=...`, others accept `content=...`
- Navigation: `page.go()` may forward to async `page.push_route()`
- View: signature/positional args changed across versions, e.g.
    ft.View("/route", [...])  or  ft.View("/route", controls=[...])

We keep application code mostly intact and patch Flet at runtime.
"""

from __future__ import annotations
import importlib

import asyncio
import inspect
from typing import Any, Iterable


def _ensure_alias(ft: Any, old_name: str, new_name: str) -> None:
    """Alias attribute names between old and new Flet APIs."""
    if not hasattr(ft, old_name) and hasattr(ft, new_name):
        setattr(ft, old_name, getattr(ft, new_name))
    if not hasattr(ft, new_name) and hasattr(ft, old_name):
        setattr(ft, new_name, getattr(ft, old_name))


def _set_missing_attr(obj: Any, name: str, candidates: Iterable[str]) -> None:
    """If obj has no attribute `name`, set it from the first existing candidate."""
    if obj is None or hasattr(obj, name):
        return
    for cand in candidates:
        if hasattr(obj, cand):
            try:
                setattr(obj, name, getattr(obj, cand))
                return
            except Exception:
                continue


def _patch_button_class(ft: Any, cls: Any) -> None:
    """Make button constructors accept both `text` and `content` kwargs."""
    orig_init = getattr(cls, "__init__", None)
    if orig_init is None:
        return
    try:
        sig = inspect.signature(orig_init)
    except Exception:
        return

    params = sig.parameters
    supports_text = "text" in params
    supports_content = "content" in params

    # Already supports both (or neither) - do nothing
    if supports_text and supports_content:
        return

    # If Flet expects content, translate text -> content
    if (not supports_text) and supports_content:
        if getattr(orig_init, "__tm_patched__", False):
            return

        def new_init(self, *args, **kwargs):
            if "text" in kwargs and "content" not in kwargs:
                txt = kwargs.pop("text")
                kwargs["content"] = ft.Text(str(txt))
            return orig_init(self, *args, **kwargs)

        new_init.__tm_patched__ = True  # type: ignore[attr-defined]
        cls.__init__ = new_init  # type: ignore[assignment]
        return

    # If Flet expects text, translate content -> text
    if supports_text and (not supports_content):
        if getattr(orig_init, "__tm_patched__", False):
            return

        def _content_to_text(c: Any) -> str:
            if c is None:
                return ""
            for attr in ("value", "text"):
                if hasattr(c, attr):
                    try:
                        v = getattr(c, attr)
                        if v is not None:
                            return str(v)
                    except Exception:
                        pass
            return str(c)

        def new_init(self, *args, **kwargs):
            if "content" in kwargs and "text" not in kwargs:
                kwargs["text"] = _content_to_text(kwargs.pop("content"))
            return orig_init(self, *args, **kwargs)

        new_init.__tm_patched__ = True  # type: ignore[attr-defined]
        cls.__init__ = new_init  # type: ignore[assignment]


def _patch_view_class(ft: Any) -> None:
    """
    Normalize View constructor across Flet versions.

    Old code may use:
        ft.View("/route", [...])
        ft.View("/route", controls=[...])
        ft.View(route="/route", controls=[...])

    Newer versions may change positional args order and will throw:
        TypeError: View.__init__() got multiple values for argument 'controls'
    """
    View = getattr(ft, "View", None)
    if View is None:
        return

    orig_init = getattr(View, "__init__", None)
    if orig_init is None:
        return

    if getattr(orig_init, "__tm_patched_view__", False):
        return

    def patched_init(self, *args, **kwargs):
        try:
            # If someone passed `controls=` and also 2nd positional list -> drop duplicate
            if "controls" in kwargs and len(args) >= 2 and isinstance(args[1], (list, tuple)):
                # common pattern: View("/r", controls=[...])  -> args[1] is accidental duplicate
                args = (args[0],) + args[2:]

            # Handle first positional string as route
            if args and isinstance(args[0], str):
                if "route" not in kwargs:
                    kwargs["route"] = args[0]

                # If second positional is controls list/tuple
                if len(args) >= 2 and "controls" not in kwargs and isinstance(args[1], (list, tuple)):
                    kwargs["controls"] = list(args[1])
                    args = args[2:]
                else:
                    args = args[1:]

            # Handle first positional list/tuple as controls (rare)
            if args and isinstance(args[0], (list, tuple)) and "controls" not in kwargs:
                kwargs["controls"] = list(args[0])
                args = args[1:]

            # Ensure controls is list if passed as tuple
            if "controls" in kwargs and isinstance(kwargs["controls"], tuple):
                kwargs["controls"] = list(kwargs["controls"])

        except Exception:
            # never block app due to compat helper
            pass

        return orig_init(self, *args, **kwargs)

    patched_init.__tm_patched_view__ = True  # type: ignore[attr-defined]
    View.__init__ = patched_init  # type: ignore[assignment]


def _patch_page_go(ft: Any) -> None:
    """Ensure page.go() works even if it returns/uses awaitables."""
    Page = getattr(ft, "Page", None)
    if Page is None:
        return
    orig_go = getattr(Page, "go", None)

    # If go() was removed but push_route() exists, implement a go() helper
    if orig_go is None:
        pr = getattr(Page, "push_route", None)
        if pr is None or getattr(pr, "__tm_patched__", False):
            return

        def go(self, route: str, *args, **kwargs):
            res = getattr(self, "push_route")(route)
            if inspect.isawaitable(res):
                try:
                    asyncio.create_task(res)
                except RuntimeError:
                    loop = asyncio.get_event_loop()
                    loop.create_task(res)
                return None
            return res

        go.__tm_patched__ = True  # type: ignore[attr-defined]
        Page.go = go  # type: ignore[assignment]
        return

    if getattr(orig_go, "__tm_patched__", False):
        return

    def go(self, route: str, *args, **kwargs):
        try:
            res = orig_go(self, route, *args, **kwargs)
        except TypeError:
            pr = getattr(self, "push_route", None)
            if pr is None:
                raise
            res = pr(route)

        if inspect.isawaitable(res):
            try:
                asyncio.create_task(res)  # fire & forget for on_click callbacks
            except RuntimeError:
                loop = asyncio.get_event_loop()
                loop.create_task(res)
            return None
        return res

    go.__tm_patched__ = True  # type: ignore[attr-defined]
    Page.go = go  # type: ignore[assignment]


def patch_flet(ft: Any) -> Any:
    """Apply all compatibility patches. Safe to call multiple times."""
    _ensure_alias(ft, "colors", "Colors")
    _ensure_alias(ft, "icons", "Icons")

    # FilePicker event name drift across Flet versions
    if not hasattr(ft, "FilePickerResultEvent"):
        _ev = None
        for _mod in ("flet.core.file_picker", "flet.file_picker", "flet.core.control_event"):
            try:
                _m = importlib.import_module(_mod)
                _ev = getattr(_m, "FilePickerResultEvent", None)
                if _ev is not None:
                    break
            except Exception:
                continue
        if _ev is None:
            class FilePickerResultEvent:  # minimal shim for type hints
                def __init__(self, files=None, path=None):
                    self.files = files
                    self.path = path
            _ev = FilePickerResultEvent
        setattr(ft, "FilePickerResultEvent", _ev)

    # Some color constants were introduced later; provide safe fallbacks
    colors = getattr(ft, "colors", None)
    _set_missing_attr(colors, "SURFACE_VARIANT", ("GREY_200", "BLUE_GREY_100", "GREY_100", "WHITE"))
    _set_missing_attr(colors, "ON_SURFACE_VARIANT", ("BLACK", "BLACK87", "BLACK54"))

    # Patch common buttons used in this repo
    for name in ("ElevatedButton", "TextButton", "FilledButton", "OutlinedButton"):
        cls = getattr(ft, name, None)
        if cls is not None:
            _patch_button_class(ft, cls)

    # Patch View constructor compatibility (critical for Flet 0.80+)
    _patch_view_class(ft)

    # Patch navigation
    _patch_page_go(ft)
    return ft
