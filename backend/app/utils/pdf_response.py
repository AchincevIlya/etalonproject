"""
Утилита для создания PDF-ответа FastAPI с корректным Content-Disposition.

По RFC 6266 для не-ASCII имён файлов используется параметр filename*=UTF-8''...
"""
from urllib.parse import quote

from fastapi.responses import Response


def make_pdf_response(pdf_bytes: bytes, filename: str) -> Response:
    """
    Сформировать Response с PDF и корректным Content-Disposition.

    Содержит как fallback ASCII-имя (для старых клиентов),
    так и UTF-8-кодированное имя для современных браузеров (RFC 6266).
    """
    # ASCII-fallback: транслитерируем кириллицу заменой на латиницу
    ascii_name = _to_ascii(filename)
    utf8_quoted = quote(filename, safe="")
    cd_header = (
        f'inline; filename="{ascii_name}"; '
        f"filename*=UTF-8''{utf8_quoted}"
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": cd_header},
    )


# Простая ASCII-транслитерация для fallback-имени
_TRANSLIT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def _to_ascii(s: str) -> str:
    """Грубая транслитерация для ASCII-fallback в Content-Disposition."""
    result = []
    for ch in s:
        lower = ch.lower()
        if lower in _TRANSLIT:
            translit = _TRANSLIT[lower]
            result.append(translit.upper() if ch.isupper() else translit)
        elif ord(ch) < 128:
            result.append(ch)
        else:
            result.append('_')
    return ''.join(result) or "document.pdf"


__all__ = ["make_pdf_response"]
