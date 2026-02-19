"""
generate_report.py — генерация PDF-отчёта о тестировании ZennoBrowser Public API.

Читает JSON-результаты pytest и формирует PDF с разделами:
  1. Окружение тестирования
  2. Подготовленный скрипт (перечень тест-кейсов)
  3. Отчёт о тестировании (таблица результатов + итог)

Запуск ПОСЛЕ тестов:
    python generate_report.py
"""

import json
import os
import platform
import re
import sys
import subprocess
from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos


# ─── Пути ──────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
RESULTS_JSON = BASE_DIR / "reports" / "results.json"
OUTPUT_PDF = BASE_DIR / "reports" / "report.pdf"
FONT_DIR = BASE_DIR / "fonts"

# ─── Цвета ─────────────────────────────────────────────────────────────────────
COLOR_HEADER = (41, 128, 185)       # синий
COLOR_PASS = (39, 174, 96)          # зелёный
COLOR_FAIL = (192, 57, 43)          # красный
COLOR_SKIP = (243, 156, 18)         # оранжевый
COLOR_ROW_ODD = (245, 247, 250)     # светло-серый
COLOR_ROW_EVEN = (255, 255, 255)    # белый
COLOR_BORDER = (189, 195, 199)      # серый


class ReportPDF(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self._setup_fonts()
        self.set_auto_page_break(auto=True, margin=15)
        self.set_margins(15, 15, 15)

    def _setup_fonts(self):
        """Регистрируем DejaVu (поддержка кириллицы)."""
        font_path = FONT_DIR / "DejaVuSans.ttf"
        bold_path = FONT_DIR / "DejaVuSans-Bold.ttf"
        if font_path.exists() and bold_path.exists():
            self.add_font("DejaVu", "", str(font_path))
            self.add_font("DejaVu", "B", str(bold_path))
            self._font = "DejaVu"
        else:
            # Фоллбэк — встроенный Helvetica (без кириллицы)
            self._font = "Helvetica"

    def header(self):
        self.set_font(self._font, "B", 9)
        self.set_text_color(*COLOR_HEADER)
        self.cell(0, 8, "Отчёт о тестировании ZennoBrowser Public API", align="C",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*COLOR_BORDER)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(3)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-12)
        self.set_font(self._font, "", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 8, f"Страница {self.page_no()} | Сгенерировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                  align="C")

    def section_title(self, text: str, level: int = 1):
        """Заголовок раздела."""
        self.ln(4)
        if level == 1:
            self.set_font(self._font, "B", 14)
            self.set_text_color(*COLOR_HEADER)
            self.cell(0, 10, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_draw_color(*COLOR_HEADER)
            self.line(15, self.get_y(), 195, self.get_y())
        else:
            self.set_font(self._font, "B", 11)
            self.set_text_color(60, 60, 60)
            self.cell(0, 8, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def kv_row(self, key: str, value: str):
        """Строка ключ-значение."""
        self.set_font(self._font, "B", 10)
        self.cell(55, 7, key + ":", new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font(self._font, "", 10)
        self.multi_cell(0, 7, str(value), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def para(self, text: str, size: int = 10):
        """Обычный абзац."""
        self.set_font(self._font, "", size)
        self.multi_cell(0, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def colored_cell(self, w, h, txt, fill_color, text_color=(255, 255, 255), bold=False, border=1):
        self.set_fill_color(*fill_color)
        self.set_text_color(*text_color)
        self.set_font(self._font, "B" if bold else "", 8)
        self.cell(w, h, txt, border=border, fill=True, align="C",
                  new_x=XPos.RIGHT, new_y=YPos.TOP)


# ─── Данные об окружении ────────────────────────────────────────────────────────

def get_environment_info() -> dict:
    venv_python = BASE_DIR / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        try:
            result = subprocess.run(
                [str(venv_python), "--version"], capture_output=True, text=True
            )
            py_ver = result.stdout.strip() or result.stderr.strip()
        except Exception:
            py_ver = sys.version.split()[0]
    else:
        py_ver = sys.version.split()[0]

    try:
        pip_result = subprocess.run(
            [str(venv_python), "-m", "pip", "show", "pytest"],
            capture_output=True, text=True
        )
        pytest_ver = "н/д"
        for line in pip_result.stdout.splitlines():
            if line.startswith("Version:"):
                pytest_ver = line.split(":")[1].strip()
    except Exception:
        pytest_ver = "н/д"

    try:
        import pydantic
        pydantic_ver = pydantic.__version__
    except Exception:
        pydantic_ver = "н/д"

    return {
        "ОС": f"{platform.system()} {platform.release()} ({platform.version()[:50]})",
        "Архитектура": platform.machine(),
        "Python": py_ver,
        "Виртуальное окружение": str(BASE_DIR / "venv"),
        "HTTP-клиент": "httpx 0.28.1",
        "Тестовый фреймворк": f"pytest {pytest_ver}",
        "Валидация схем": f"pydantic {pydantic_ver}",
        "Генератор отчётов": "fpdf2 2.8.6",
        "Base URL API": "http://localhost:8160",
        "Версия API": "v1",
        "Дата тестирования": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
    }


# ─── Список тест-кейсов (описание) ─────────────────────────────────────────────

TEST_CASES_DESCRIPTION = [
    # ── WorkSpaces (5 тестов) ──────────────────────────────────────────────────
    ("WorkSpaces", "GET", "/v1/workspaces", "Получение списка рабочих областей — успешный ответ 200"),
    ("WorkSpaces", "GET", "/v1/workspaces", "Запрос без токена — ожидается ошибка авторизации"),
    ("WorkSpaces", "GET", "/v1/workspaces", "Фильтрация по несуществующему имени — totalCount=0"),
    ("WorkSpaces", "GET", "/v1/workspaces", "Пагинация: total=1 возвращает не более 1 элемента"),
    ("WorkSpaces", "GET", "/v1/workspaces", "Pydantic: валидация workspaceId (int), role (str)"),

    # ── Profile Folders (10 тестов) ───────────────────────────────────────────
    ("Profile Folders", "POST",   "/v1/profile_folders",      "Создание папки (location=Local) — возвращает UUID"),
    ("Profile Folders", "POST",   "/v1/profile_folders",      "Создание с пустым именем — ожидается ошибка"),
    ("Profile Folders", "GET",    "/v1/profile_folders",      "Список содержит только что созданную папку"),
    ("Profile Folders", "GET",    "/v1/profile_folders",      "Фильтрация по id — возвращает ровно 1 элемент"),
    ("Profile Folders", "GET",    "/v1/profile_folders",      "Сортировка по Name не ломает запрос"),
    ("Profile Folders", "PUT",    "/v1/profile_folders/{id}", "Переименование — статус 200"),
    ("Profile Folders", "PUT",    "/v1/profile_folders/{id}", "Round-trip: имя реально изменилось после PUT"),
    ("Profile Folders", "DELETE", "/v1/profile_folders/{id}", "Удаление — статус 200"),
    ("Profile Folders", "POST",   "/v1/profile_folders",      "location=Cloud принимается или явно отклоняется (200/500)"),
    ("Profile Folders", "GET",    "/v1/profile_folders",      "Pydantic: валидация id (UUID), location (str)"),

    # ── Profiles — CRUD (11 тестов) ───────────────────────────────────────────
    ("Profiles", "POST",   "/v1/profiles/create",      "Создание профиля — возвращает UUID"),
    ("Profiles", "POST",   "/v1/profiles/create",      "Создание с параметрами (screen=auto, language=auto, webRtc=Emulate)"),
    ("Profiles", "POST",   "/v1/profiles/create_bulk", "Массовое создание 2 профилей — массив UUID"),
    ("Profiles", "POST",   "/v1/profiles/create",      "Создание в указанной папке — folderId"),
    ("Profiles", "POST",   "/v1/profiles/create",      "Создание с привязкой прокси — proxyServerId"),
    ("Profiles", "GET",    "/v1/profiles",             "Список содержит созданный профиль"),
    ("Profiles", "GET",    "/v1/profiles",             "Фильтрация по имени"),
    ("Profiles", "GET",    "/v1/profiles",             "Фильтрация по тегу"),
    ("Profiles", "GET",    "/v1/profiles",             "Сортировка по Name"),
    ("Profiles", "GET",    "/v1/profiles",             "Пагинация: start=0 и start=1 возвращают разные элементы"),
    ("Profiles", "GET",    "/v1/profiles",             "Структура ответа: id, name, creationTime, user, browser, status"),
    ("Profiles", "PUT",    "/v1/profiles/{id}",        "Обновление имени, заметок, тегов — статус 200"),
    ("Profiles", "PUT",    "/v1/profiles/{id}",        "Round-trip: name и notes реально изменились после PUT"),
    ("Profiles", "DELETE", "/v1/profiles/{id}",        "Удаление профиля — статус 200"),
    ("Profiles", "DELETE", "/v1/profiles/delete_bulk", "Массовое удаление профилей"),
    ("Profiles", "GET",    "/v1/profiles",             "Pydantic: id (UUID), creationTime (datetime), tags (list)"),

    # ── Profiles — screen (parametrize, 9 значений) ───────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "screen=auto (parametrize)"),
    ("Profiles", "POST", "/v1/profiles/create", "screen=ignore (parametrize)"),
    ("Profiles", "POST", "/v1/profiles/create", "screen: SVGA/XGA/WXGA+/SXGA/WQHD/4K/5K (7 значений)"),
    ("Profiles", "POST", "/v1/profiles/create", "screen=FHD (1920×1080) — отдельный тест"),
    ("Profiles", "POST", "/v1/profiles/create", "screen=HD (1280×720) — отдельный тест"),

    # ── Profiles — cpu (parametrize, 12 значений) ─────────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "cpu: auto/ignore/2x4..64x128 (parametrize, 12 значений)"),

    # ── Profiles — memory (parametrize, 9 значений) ───────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "memory=auto/ignore/2/4/8/16/32/64/128 (parametrize, 9 значений)"),

    # ── Profiles — webRtc (parametrize, 3 значения) ───────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "webRtc=Emulate/Real/Hide (parametrize, 3 значения)"),

    # ── Profiles — language (parametrize, 8 значений) ─────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "language: auto/ru/en-US/de/fr/es/en-GB/ignore (8 значений)"),

    # ── Profiles — geoLocation (parametrize, 3 значения) ─────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "geoLocation: auto/ignore/координаты (3 значения)"),

    # ── Profiles — бинарные параметры (2 набора) ──────────────────────────────
    ("Profiles", "POST", "/v1/profiles/create", "Бинарные параметры набор 1: on-значения (webGpu, audio, fonts, plugins, domRect=Noise)"),
    ("Profiles", "POST", "/v1/profiles/create", "Бинарные параметры набор 2: off-значения (webGpu, audio, fonts, plugins, domRect=Ignore)"),

    # ── Proxies (9 тестов) ────────────────────────────────────────────────────
    ("Proxies", "POST",   "/v1/proxies/create", "Создание прокси — UUID (дефект: документ=массив, факт=строка)"),
    ("Proxies", "POST",   "/v1/proxies/create", "Создание с ipChangeUrl"),
    ("Proxies", "GET",    "/v1/proxies",        "Список содержит созданный прокси"),
    ("Proxies", "GET",    "/v1/proxies",        "Фильтрация по имени"),
    ("Proxies", "PUT",    "/v1/proxies/{id}",   "Обновление имени и URI — статус 200"),
    ("Proxies", "PUT",    "/v1/proxies/{id}",   "Round-trip: name и proxyUri реально изменились после PUT"),
    ("Proxies", "DELETE", "/v1/proxies/{id}",   "Удаление прокси — статус 200"),
    ("Proxies", "DELETE", "/v1/proxies/delete_bulk", "Массовое удаление прокси"),
    ("Proxies", "GET",    "/v1/proxies",        "Pydantic: id (UUID), checkStatus (str)"),

    # ── Proxy Folders (7 тестов) ──────────────────────────────────────────────
    ("Proxy Folders", "POST",   "/v1/proxy_folders",      "Создание папки прокси — UUID"),
    ("Proxy Folders", "GET",    "/v1/proxy_folders",      "Список содержит созданную папку"),
    ("Proxy Folders", "GET",    "/v1/proxy_folders",      "Фильтрация по id — ровно 1 элемент"),
    ("Proxy Folders", "PUT",    "/v1/proxy_folders/{id}", "Переименование — статус 200"),
    ("Proxy Folders", "PUT",    "/v1/proxy_folders/{id}", "Round-trip: имя реально изменилось после PUT"),
    ("Proxy Folders", "DELETE", "/v1/proxy_folders/{id}", "Удаление — статус 200"),
    ("Proxy Folders", "GET",    "/v1/proxy_folders",      "Pydantic: id (UUID), location (str)"),

    # ── Browser Instances (7 тестов) ──────────────────────────────────────────
    ("Browser Inst.", "GET",    "/v1/browser_instances",           "Структура ответа: items, totalCount"),
    ("Browser Inst.", "POST",   "/v1/browser_instances/{id}",      "Запуск браузера — статус 200"),
    ("Browser Inst.", "GET",    "/v1/browser_instances",           "Запущенный браузер отображается в списке"),
    ("Browser Inst.", "DELETE", "/v1/browser_instances/{id}",      "Остановка браузера — статус 200"),
    ("Browser Inst.", "DELETE", "/v1/browser_instances/delete_bulk","Массовая остановка браузеров"),
    ("Browser Inst.", "GET",    "/v1/browser_instances",           "Фильтрация по profileId"),
    ("Browser Inst.", "GET",    "/v1/browser_instances",           "Pydantic: profileId (UUID), workspaceId (int)"),

    # ── Threads (10 тестов) ───────────────────────────────────────────────────
    ("Threads", "POST",   "/v1/threads/create",        "Создание потока — возвращает threadToken"),
    ("Threads", "POST",   "/v1/threads/create",        "Ответ содержит поля: workspaceId, threadToken, type, createdAt"),
    ("Threads", "POST",   "/v1/threads/create_bulk",   "Массовое создание потоков (может быть xfail при лимите)"),
    ("Threads", "GET",    "/v1/threads",               "Список потоков: items, totalCount"),
    ("Threads", "GET",    "/v1/threads",               "Фильтрация type=Manual — только ручные потоки"),
    ("Threads", "PUT",    "/v1/threads/use/{token}",   "Обновление (продление) потока — статус 200"),
    ("Threads", "PUT",    "/v1/threads/use_bulk",      "Массовое продление потоков"),
    ("Threads", "DELETE", "/v1/threads/{token}",       "Удаление потока — статус 200"),
    ("Threads", "DELETE", "/v1/threads/delete_bulk",   "Массовое удаление потоков"),
    ("Threads", "GET",    "/v1/threads",               "Pydantic: threadToken (str), type (str), createdAt (datetime)"),

    # ── Negative Tests (13 тестов) ────────────────────────────────────────────
    ("Negative", "DELETE", "/v1/profile_folders/{id}", "Удаление несуществующей папки профилей — ошибка"),
    ("Negative", "PUT",    "/v1/profile_folders/{id}", "Обновление несуществующей папки профилей — ошибка"),
    ("Negative", "DELETE", "/v1/profiles/{id}",        "Несуществующий профиль — ДЕФЕКТ: API возвращает 200"),
    ("Negative", "PUT",    "/v1/proxies/{id}",         "Обновление несуществующего прокси — ожидается 4xx"),
    ("Negative", "DELETE", "/v1/proxies/{id}",         "Несуществующий прокси — ДЕФЕКТ: API возвращает 200"),
    ("Negative", "PUT",    "/v1/proxy_folders/{id}",   "Обновление несуществующей папки прокси — 4xx"),
    ("Negative", "DELETE", "/v1/threads/{token}",      "Несуществующий токен — ДЕФЕКТ: API возвращает 200"),
    ("Negative", "POST",   "/v1/profiles/create",      "webRtc=INVALID_VALUE — ошибка валидации"),
    ("Negative", "POST",   "/v1/profile_folders",      "Создание папки с пустым именем — ошибка"),
    ("Negative", "POST",   "/v1/proxy_folders",        "Создание папки прокси с пустым именем — ошибка"),
    ("Negative", "DELETE", "/v1/profiles/delete_bulk", "Bulk DELETE с пустым массивом [] — ожидается 200 или 400"),
    ("Negative", "DELETE", "/v1/proxies/delete_bulk",  "Bulk DELETE с пустым массивом [] — ДЕФЕКТ: возвращает 500"),
    ("Negative", "DELETE", "/v1/threads/delete_bulk",  "Bulk DELETE с пустым массивом [] — ожидается 200 или 400"),
    ("Negative", "DELETE", "/v1/browser_instances/delete_bulk", "Bulk DELETE с пустым массивом [] — ожидается 200 или 400"),
]


# ─── Парсинг результатов ────────────────────────────────────────────────────────

def extract_error_lines(longrepr) -> tuple[str, str]:
    """Извлекает читаемое сообщение об ошибке из pytest longrepr.

    Returns:
        (error_msg, location) — строка с ошибкой и файл:строка.
    """
    if isinstance(longrepr, dict):
        msg = longrepr.get("reprcrash", {}).get("message", "")
        return msg, ""

    lines = str(longrepr).splitlines()
    error_lines = []
    location = ""
    for line in lines:
        if line.startswith("E       ") or line.startswith("E      "):
            cleaned = line.lstrip("E").strip()
            if cleaned:
                error_lines.append(cleaned)
        # последняя строка вида "test_api.py:897: AssertionError"
        if line and ": AssertionError" in line and not line.startswith(" "):
            location = line.strip()

    if error_lines:
        return "\n".join(error_lines[:4]), location
    # fallback — берём последние 3 строки без пустых
    tail = [l for l in lines[-5:] if l.strip()]
    return "\n".join(tail[:3]), location


def clean_table_message(raw: str) -> str:
    """Преобразует сырое сообщение об ошибке в читаемую строку для таблицы.

    Убирает префикс 'AssertionError:', если тело ответа — JSON, извлекает поле 'message'.
    Пример: 'AssertionError: language=\\'ignore\\': {"message":"Validation failed"}'
         → 'language=\\'ignore\\': Validation failed'
    """
    if not raw:
        return ""
    msg = raw.strip()
    # Убираем префикс AssertionError:
    if msg.startswith("AssertionError:"):
        msg = msg[len("AssertionError:"):].strip()
    # Если есть JSON-тело ответа — вытаскиваем поле message
    m = re.search(r'\{.*\}', msg, re.DOTALL)
    if m:
        prefix = msg[:m.start()].rstrip(": ").strip()
        try:
            body = json.loads(m.group())
            api_msg = body.get("message", "")
            if api_msg:
                return f"{prefix}: {api_msg}" if prefix else api_msg
            # Нет поля message — оставляем только prefix
            return prefix if prefix else msg[:80]
        except Exception:
            # Невалидный JSON — обрезаем до фигурной скобки
            return prefix if prefix else msg[:80]
    return msg


def load_results(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    tests = data.get("tests", [])
    results = []
    for t in tests:
        name = t.get("nodeid", "").split("::")[-1]
        outcome = t.get("outcome", "unknown")
        duration = t.get("call", {}).get("duration", 0) or 0
        error_msg, location = "", ""
        if outcome == "failed":
            longrepr = (t.get("call", {}) or {}).get("longrepr", "")
            error_msg, location = extract_error_lines(longrepr)
        results.append({
            "name": name,
            "outcome": outcome,
            "duration": round(duration, 3),
            "message": clean_table_message(error_msg.replace("\n", " ")) if error_msg else "",
            "error_detail": error_msg,                        # для секции деталей
            "location": location,
        })
    return results


# ─── Сборка PDF ─────────────────────────────────────────────────────────────────

def build_pdf(results: list[dict]):
    pdf = ReportPDF()
    font = pdf._font

    # ── Титульная страница ──────────────────────────────────────────────────────
    pdf.add_page()
    pdf.ln(20)
    pdf.set_font(font, "B", 22)
    pdf.set_text_color(*COLOR_HEADER)
    pdf.cell(0, 14, "Отчёт о тестировании API", align="C",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font(font, "", 14)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 10, "ZennoBrowser Public API v1", align="C",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)
    pdf.set_font(font, "", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, datetime.now().strftime("Дата: %d.%m.%Y    Время: %H:%M"), align="C",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)

    # Итоговый блок на титуле
    if results:
        passed = sum(1 for r in results if r["outcome"] == "passed")
        failed = sum(1 for r in results if r["outcome"] == "failed")
        skipped = sum(1 for r in results if r["outcome"] == "skipped")
        total = len(results)
        pdf.ln(20)
        cols = [("Всего", str(total), COLOR_HEADER),
                ("Пройдено", str(passed), COLOR_PASS),
                ("Провалено", str(failed), COLOR_FAIL),
                ("Пропущено", str(skipped), COLOR_SKIP)]
        col_w = 40
        start_x = (210 - col_w * 4) / 2
        pdf.set_x(start_x)
        for label, val, color in cols:
            pdf.set_fill_color(*color)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font(font, "B", 18)
            pdf.cell(col_w, 16, val, border=0, fill=True, align="C",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.ln(16)
        pdf.set_x(start_x)
        for label, _, color in cols:
            pdf.set_font(font, "", 9)
            pdf.set_text_color(*color)
            pdf.cell(col_w, 7, label, border=0, fill=False, align="C",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.ln(7)
        pdf.set_text_color(0, 0, 0)

    # ── Раздел 1: Окружение ─────────────────────────────────────────────────────
    pdf.add_page()
    pdf.section_title("1. Окружение тестирования")
    env = get_environment_info()
    for k, v in env.items():
        pdf.kv_row(k, v)

    pdf.ln(4)
    pdf.section_title("Описание инструментов", level=2)
    tools_text = (
        "pytest + httpx — выбранный стек для REST API тестирования (2025-2026 согласно Perplexity).\n"
        "pytest обеспечивает структуру тестов, фикстуры и плагины (включая @pytest.mark.parametrize\n"
        "для перебора enum-значений параметров API). "
        "httpx — современный HTTP-клиент. "
        "pydantic — валидация типов и форматов в JSON-ответах (UUID, datetime, enum).\n"
        "fpdf2 — генерация PDF с поддержкой Unicode/кириллицы.\n\n"
        "Структура проекта:\n"
        "  .env               — токен API и базовый URL\n"
        "  conftest.py        — фикстуры (сессионный клиент, workspace_id, создание/удаление ресурсов)\n"
        "  schemas.py         — Pydantic-модели: WorkspacesResponse, ProfileFoldersResponse,\n"
        "                       ProfilesResponse, ProxiesResponse, ProxyFoldersResponse,\n"
        "                       BrowserInstancesResponse, ThreadsResponse\n"
        "  test_api.py        — все тест-кейсы (8 модулей, 124 теста)\n"
        "  generate_report.py — генерация данного PDF-отчёта"
    )
    pdf.para(tools_text)

    # ── Раздел 2: Скрипт ───────────────────────────────────────────────────────
    pdf.add_page()
    pdf.section_title("2. Подготовленный скрипт")
    pdf.para(
        "Скрипт реализован на языке Python с использованием фреймворка pytest и HTTP-клиента httpx. "
        "Тесты организованы в 8 классов по модулям API. Покрыты все 31 задокументированный эндпоинт. "
        "Фикстуры в conftest.py обеспечивают автоматическое создание и удаление тестовых данных. "
        "Enum-параметры (screen, cpu, memory, language, webRtc, geoLocation) проверяются через "
        "@pytest.mark.parametrize — каждое допустимое значение тестируется отдельным кейсом."
    )

    # Таблица тест-кейсов
    pdf.section_title("Перечень тест-кейсов", level=2)
    headers = ["№", "Модуль", "Метод", "Эндпоинт", "Описание"]
    widths = [8, 28, 14, 52, 73]

    # Заголовок таблицы
    pdf.set_font(font, "B", 8)
    pdf.set_fill_color(*COLOR_HEADER)
    pdf.set_text_color(255, 255, 255)
    for h, w in zip(headers, widths):
        pdf.cell(w, 7, h, border=1, fill=True, align="C",
                 new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.ln(7)

    line_h = 5  # высота одной строки, мм
    method_colors = {
        "GET": (52, 152, 219),
        "POST": (39, 174, 96),
        "PUT": (230, 126, 34),
        "DELETE": (192, 57, 43),
    }

    def count_lines(pdf_obj, text, col_w):
        """Считает количество строк при переносе текста в колонке col_w мм."""
        pdf_obj.set_font(font, "", 7.5)
        inner_w = col_w - 2  # отступ 1 мм с каждой стороны
        words = text.split(" ")
        lines = 1
        current_w = 0.0
        space_w = pdf_obj.get_string_width(" ")
        for word in words:
            word_w = pdf_obj.get_string_width(word)
            if current_w == 0.0:
                current_w = word_w
            elif current_w + space_w + word_w <= inner_w:
                current_w += space_w + word_w
            else:
                lines += 1
                current_w = word_w
        return lines

    # Строки
    for i, (module, method, url, desc) in enumerate(TEST_CASES_DESCRIPTION, 1):
        pdf.set_font(font, "", 7.5)
        n_lines = count_lines(pdf, desc, widths[4])
        row_h = max(line_h, n_lines * line_h)

        if pdf.get_y() + row_h > 268:
            pdf.add_page()
            pdf.set_font(font, "B", 8)
            pdf.set_fill_color(*COLOR_HEADER)
            pdf.set_text_color(255, 255, 255)
            for h, w in zip(headers, widths):
                pdf.cell(w, 7, h, border=1, fill=True, align="C",
                         new_x=XPos.RIGHT, new_y=YPos.TOP)
            pdf.ln(7)

        row_color = COLOR_ROW_ODD if i % 2 else COLOR_ROW_EVEN
        pdf.set_fill_color(*row_color)
        pdf.set_text_color(40, 40, 40)
        pdf.set_font(font, "", 7.5)

        # Колонки 0–3 (№, Модуль, Метод, Эндпоинт) — фиксированная высота row_h
        row_data_fixed = [str(i), module, method, url]
        for j, (val, w) in enumerate(zip(row_data_fixed, widths[:4])):
            if j == 2:  # метод — цветная заливка
                pdf.set_fill_color(*method_colors.get(val, (100, 100, 100)))
                pdf.set_text_color(255, 255, 255)
                pdf.cell(w, row_h, val, border=1, fill=True, align="C",
                         new_x=XPos.RIGHT, new_y=YPos.TOP)
                pdf.set_fill_color(*row_color)
                pdf.set_text_color(40, 40, 40)
            else:
                pdf.cell(w, row_h, val, border=1, fill=True, align="L",
                         new_x=XPos.RIGHT, new_y=YPos.TOP)

        # Колонка 5 (Описание) — перенос строк через multi_cell
        pdf.multi_cell(widths[4], line_h, desc, border=1, fill=True, align="L",
                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ── Раздел 3: Результаты ────────────────────────────────────────────────────
    pdf.add_page()
    pdf.section_title("3. Отчёт о проведённом тестировании")

    if not results:
        pdf.para("ВНИМАНИЕ: Файл результатов не найден. Запустите:\n"
                 "  pytest test_api.py -v --json-report --json-report-file=reports/results.json")
    else:
        passed = sum(1 for r in results if r["outcome"] == "passed")
        failed = sum(1 for r in results if r["outcome"] == "failed")
        skipped = sum(1 for r in results if r["outcome"] == "skipped")
        total = len(results)
        total_time = sum(r["duration"] for r in results)

        # Итог
        pdf.section_title("Сводка результатов", level=2)
        summary = [
            ("Всего тестов", str(total)),
            ("Пройдено (PASSED)", str(passed)),
            ("Провалено (FAILED)", str(failed)),
            ("Пропущено (SKIPPED)", str(skipped)),
            ("Общее время выполнения", f"{total_time:.2f} сек"),
            ("Процент успешных", f"{passed/total*100:.1f}%" if total else "—"),
        ]
        for k, v in summary:
            pdf.kv_row(k, v)

        # Таблица результатов
        pdf.ln(4)
        pdf.section_title("Детализация по тестам", level=2)
        res_headers = ["№", "Тест", "Статус", "Время (с)", "Сообщение"]
        res_widths = [8, 80, 22, 18, 47]

        pdf.set_font(font, "B", 8)
        pdf.set_fill_color(*COLOR_HEADER)
        pdf.set_text_color(255, 255, 255)
        for h, w in zip(res_headers, res_widths):
            pdf.cell(w, 7, h, border=1, fill=True, align="C",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.ln(7)

        status_colors = {
            "passed":  (COLOR_PASS, (255, 255, 255), "PASSED"),
            "failed":  (COLOR_FAIL, (255, 255, 255), "FAILED"),
            "skipped": (COLOR_SKIP, (255, 255, 255), "SKIPPED"),
        }

        res_line_h = 5
        for i, r in enumerate(results, 1):
            sc, tc, label = status_colors.get(r["outcome"], ((128,128,128),(255,255,255), r["outcome"].upper()))
            short_msg = r["message"] if r["outcome"] == "failed" else ""

            pdf.set_font(font, "", 7.5)
            n_lines_name = count_lines(pdf, r["name"], res_widths[1])
            n_lines_msg = count_lines(pdf, short_msg, res_widths[4]) if short_msg else 1
            row_h = max(res_line_h, max(n_lines_name, n_lines_msg) * res_line_h)

            if pdf.get_y() + row_h > 268:
                pdf.add_page()
                pdf.set_font(font, "B", 8)
                pdf.set_fill_color(*COLOR_HEADER)
                pdf.set_text_color(255, 255, 255)
                for h, w in zip(res_headers, res_widths):
                    pdf.cell(w, 7, h, border=1, fill=True, align="C",
                             new_x=XPos.RIGHT, new_y=YPos.TOP)
                pdf.ln(7)

            row_color = COLOR_ROW_ODD if i % 2 else COLOR_ROW_EVEN
            pdf.set_fill_color(*row_color)
            pdf.set_text_color(40, 40, 40)
            pdf.set_font(font, "", 7.5)
            y_row = pdf.get_y()

            # Колонка 0: №
            pdf.cell(res_widths[0], row_h, str(i), border=1, fill=True, align="L",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
            # Колонка 1: Тест (перенос строк)
            pdf.multi_cell(res_widths[1], res_line_h, r["name"], border=1, fill=True, align="L",
                           new_x=XPos.RIGHT, new_y=YPos.TOP)
            # Колонка 2: Статус (цвет)
            pdf.set_fill_color(*sc)
            pdf.set_text_color(*tc)
            pdf.cell(res_widths[2], row_h, label, border=1, fill=True, align="C",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
            # Колонка 3: Время
            pdf.set_fill_color(*row_color)
            pdf.set_text_color(40, 40, 40)
            pdf.cell(res_widths[3], row_h, f"{r['duration']:.3f}", border=1, fill=True, align="L",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
            # Колонка 4: Сообщение (перенос строк, последняя колонка)
            pdf.multi_cell(res_widths[4], res_line_h, short_msg, border=1, fill=True, align="L",
                           new_x=XPos.LMARGIN, new_y=YPos.TOP)
            # Принудительно двигаем Y на следующую строку (единая высота ряда)
            pdf.set_y(y_row + row_h)

        # Вывод ошибок
        failed_tests = [r for r in results if r["outcome"] == "failed"]
        if failed_tests:
            pdf.add_page()
            pdf.section_title("Детали провалившихся тестов", level=2)
            pdf.para(
                "Каждый провал — задокументированное отклонение поведения API от ожидаемого. "
                "Приведены: название теста, фактический результат, ожидаемый результат."
            )
            for r in failed_tests:
                if pdf.get_y() > 240:
                    pdf.add_page()
                # Заголовок
                pdf.set_font(font, "B", 9)
                pdf.set_fill_color(*COLOR_FAIL)
                pdf.set_text_color(255, 255, 255)
                pdf.cell(0, 7, f"  FAILED: {r['name']}", border=0, fill=True,
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_text_color(40, 40, 40)

                # Разбираем строки ошибки
                detail = r.get("error_detail", "") or r.get("message", "") or "(нет сообщения)"
                lines = detail.splitlines()

                # Ищем AssertionError и строку assert
                assertion_msg = ""
                assert_line = ""
                where_line = ""
                for line in lines:
                    if line.startswith("AssertionError:"):
                        assertion_msg = line[len("AssertionError:"):].strip()
                    elif line.startswith("assert "):
                        assert_line = line.strip()
                    elif line.startswith("+  where ") or line.startswith("where "):
                        where_line = line.strip()

                # Если не удалось разобрать — показываем как есть
                if not assertion_msg and not assert_line:
                    pdf.set_font(font, "", 8)
                    pdf.set_fill_color(255, 245, 245)
                    pdf.multi_cell(0, 5.5, detail,
                                   border=1, fill=True,
                                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                else:
                    pdf.set_fill_color(255, 245, 245)
                    # Начало блока
                    y_start = pdf.get_y()
                    pdf.set_font(font, "", 8.5)

                    if assertion_msg:
                        pdf.set_font(font, "B", 8.5)
                        pdf.set_fill_color(255, 245, 245)
                        pdf.cell(35, 6, "Фактически:", border="LT", fill=True,
                                 new_x=XPos.RIGHT, new_y=YPos.TOP)
                        pdf.set_font(font, "", 8.5)
                        pdf.multi_cell(0, 6, assertion_msg, border="RT", fill=True,
                                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)

                    if assert_line:
                        pdf.set_font(font, "B", 8.5)
                        pdf.set_fill_color(255, 245, 245)
                        pdf.cell(35, 6, "Проверка:", border="LR", fill=True,
                                 new_x=XPos.RIGHT, new_y=YPos.TOP)
                        pdf.set_font(font, "", 8.5)
                        pdf.multi_cell(0, 6, assert_line, border="R", fill=True,
                                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)

                    if where_line:
                        pdf.set_font(font, "", 8)
                        pdf.set_fill_color(255, 245, 245)
                        pdf.set_text_color(100, 100, 100)
                        pdf.multi_cell(0, 5, where_line, border="LRB", fill=True,
                                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                        pdf.set_text_color(40, 40, 40)
                    else:
                        # Закрываем нижний бордер
                        pdf.set_fill_color(255, 245, 245)
                        pdf.cell(0, 0, "", border="B", fill=False,
                                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)

                if r.get("location"):
                    pdf.set_font(font, "", 7.5)
                    pdf.set_text_color(120, 120, 120)
                    pdf.cell(0, 5, r["location"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                    pdf.set_text_color(40, 40, 40)
                pdf.ln(4)

        # Заключение
        pdf.ln(6)
        pdf.section_title("Заключение", level=2)
        if failed == 0:
            conclusion = (
                f"Все {total} тестов успешно пройдены. API ZennoBrowser функционирует "
                f"в соответствии с документацией. Все модули (WorkSpaces, Profile Folders, "
                f"Profiles, Proxies, Proxy Folders, Threads) работают корректно."
            )
        else:
            conclusion = (
                f"Из {total} тестов пройдено: {passed}, провалено: {failed}, пропущено: {skipped}. "
                f"Обнаружены отклонения от ожидаемого поведения в {failed} тест(ах). "
                f"Требуется дополнительное исследование провалившихся тест-кейсов."
            )
        pdf.set_text_color(40, 40, 40)
        pdf.para(conclusion)

    # Сохранение
    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUTPUT_PDF))
    print(f"PDF отчёт сохранён: {OUTPUT_PDF}")


# ─── Загрузка шрифтов ───────────────────────────────────────────────────────────

def download_fonts():
    """Скачиваем DejaVu шрифты если их нет."""
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    regular = FONT_DIR / "DejaVuSans.ttf"
    bold = FONT_DIR / "DejaVuSans-Bold.ttf"

    if regular.exists() and bold.exists():
        return

    import urllib.request

    # Актуальные ссылки на DejaVu через SourceForge releases
    urls = {
        "DejaVuSans.ttf": (
            "https://sourceforge.net/projects/dejavu/files/dejavu/2.37/dejavu-fonts-ttf-2.37.tar.bz2/download",
            None,  # в архиве
        ),
    }

    # Альтернативный прямой источник через jsDelivr CDN
    cdn = "https://cdn.jsdelivr.net/npm/dejavu-fonts-ttf@2.37.3/ttf/"
    for name, path in [("DejaVuSans.ttf", regular), ("DejaVuSans-Bold.ttf", bold)]:
        if not path.exists():
            print(f"Загрузка шрифта {name}...")
            try:
                urllib.request.urlretrieve(cdn + name, path)
                print(f"  Сохранён: {path}")
            except Exception as e:
                print(f"  Ошибка загрузки {name}: {e}")
                print(f"  Шрифт не найден, будет использован встроенный (без кириллицы)")


if __name__ == "__main__":
    download_fonts()
    results = load_results(RESULTS_JSON)
    if not results:
        print(f"Файл результатов не найден: {RESULTS_JSON}")
        print("Генерирую PDF без данных о тестах (только окружение и скрипт)...")
    build_pdf(results)
