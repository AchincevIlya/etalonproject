"""
Сервис рендеринга печатных форм Г.1–Г.4 в PDF.

Использует Jinja2 для шаблонов и WeasyPrint для конвертации HTML → PDF.
Шаблоны расположены в backend/templates/print/.
"""
from datetime import date, datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape


# Корень шаблонов — templates/ рядом с модулем app/
TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"


# --- Кастомные фильтры Jinja2 -------------------------------------------------

def _fmt_date(value: Any) -> str:
    """ISO-дата либо date/datetime -> DD.MM.YYYY."""
    if value is None or value == "":
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, str):
        s = value[:10]
        parts = s.split("-")
        if len(parts) == 3:
            return f"{parts[2]}.{parts[1]}.{parts[0]}"
        return value
    return str(value)


def _or_dash(value: Any) -> str:
    """Пустые значения заменяем тире. Для шаблонов выходных форм."""
    if value is None or value == "" or value == "None":
        return "—"
    return str(value)


_COMMENT_SOURCE_LABELS = {
    "internal_check": "Внутренняя проверка",
    "customer": "Заказчик",
    "expert": "Экспертиза",
}


def _comment_source(value: Any) -> str:
    """Локализация источника замечания."""
    if value is None:
        return ""
    return _COMMENT_SOURCE_LABELS.get(str(value), str(value))


# --- Jinja2 environment -------------------------------------------------------

_env: Environment | None = None


def _get_env() -> Environment:
    """Lazy-init Jinja2 окружения."""
    global _env
    if _env is None:
        _env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=select_autoescape(["html"]),
        )
        _env.filters["fmt_date"] = _fmt_date
        _env.filters["or_dash"] = _or_dash
        _env.filters["comment_source"] = _comment_source
    return _env


# --- Рендеринг ---------------------------------------------------------------

def render_html(template_name: str, context: dict[str, Any]) -> str:
    """Срендерить HTML через Jinja2."""
    env = _get_env()
    template = env.get_template(template_name)
    return template.render(**context)


def render_pdf(template_name: str, context: dict[str, Any]) -> bytes:
    """
    Срендерить шаблон в PDF через WeasyPrint.

    Возвращает байты PDF (с magic-bytes %PDF-...).
    """
    # WeasyPrint импортируем тут, чтобы избежать ошибки при импорте app.main
    # на машинах без системных библиотек Cairo/Pango.
    from weasyprint import HTML  # type: ignore

    html = render_html(template_name, context)
    pdf_bytes = HTML(string=html, base_url=str(TEMPLATES_DIR)).write_pdf()
    return pdf_bytes


__all__ = ["render_html", "render_pdf"]
