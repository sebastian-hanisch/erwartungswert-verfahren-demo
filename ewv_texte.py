"""Zahlen in deutscher Schreibweise (Dezimalkomma, Tausender mit geschütztem Leerzeichen)."""

import math


def fmt(x, digits: int = 1) -> str:
    text = f"{float(x):.{digits}f}"
    if text.startswith("-") and set(text) <= set("-0."):
        text = text[1:]
    return text.replace(".", ",")


def fmt_signed(x, digits: int = 1) -> str:
    text = fmt(x, digits)
    return text if text.startswith("-") else ("±" + text if float(text.replace(",", ".")) == 0 else "+" + text)


def fmt_int(x: int) -> str:
    return f"{int(x):,}".replace(",", " ")


def fmt_half(doubled: int) -> str:
    """Halbzahlige Werte aus dem doppelten Wert: 3 -> 1,5 und 4 -> 2."""
    return str(doubled // 2) if doubled % 2 == 0 else f"{doubled // 2},5"


def fmt_ceil(x, digits: int = 1) -> str:
    """Aufgerundet, damit „höchstens x“ auch nach dem Runden stimmt."""
    scale = 10 ** digits
    return fmt(math.ceil(float(x) * scale - 1e-9) / scale, digits)


def percent(part, whole, digits: int = 1) -> str:
    return f"{fmt(100 * part / whole, digits)} %" if whole else "–"
