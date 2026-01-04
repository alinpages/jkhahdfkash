# doctor.py
import sys
import importlib
from pathlib import Path

NEEDED = [
    "flet",
    "telethon",
    "fastapi",
    "uvicorn",
    "loguru",
    "openpyxl",
    "requests",
    "peewee",
    "phonenumbers",
]

print("=== PYTHON INFO ===")
print("sys.executable:", sys.executable)
print("version:", sys.version)
print("cwd:", Path().resolve())
print()

print("=== IMPORT CHECK ===")
bad = []
for m in NEEDED:
    try:
        importlib.import_module(m)
        print(f"[OK] {m}")
    except Exception as e:
        bad.append((m, repr(e)))
        print(f"[FAIL] {m} -> {e}")

print()
if bad:
    print("=== MISSING/BROKEN MODULES ===")
    for m, e in bad:
        print("-", m, e)
    raise SystemExit("\n❌ Есть проблемы с установкой зависимостей (см. выше).")
else:
    print("\n✅ Зависимости выглядят установленными. Тогда проблема не в установке.")
