"""Locale-aware normalization helpers for imported values."""

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, DecimalException, InvalidOperation
from math import isnan
from typing import Final

from municipaldata.core.domain_limits import MONEY_MAX, MONEY_QUANTUM

COLUMN_ALIASES: Final[dict[str, str]] = {
    "id_externo": "external_id",
    "identificador_externo": "external_id",
    "external_id": "external_id",
    "codigo_ibge": "municipality_ibge_code",
    "cod_ibge": "municipality_ibge_code",
    "municipality_ibge_code": "municipality_ibge_code",
    "municipio": "municipality_name",
    "nome_municipio": "municipality_name",
    "nome_do_municipio": "municipality_name",
    "municipality_name": "municipality_name",
    "orgao": "agency",
    "agency": "agency",
    "numero_convenio": "agreement_number",
    "numero_do_convenio": "agreement_number",
    "n_convenio": "agreement_number",
    "no_convenio": "agreement_number",
    "agreement_number": "agreement_number",
    "objeto": "description",
    "descricao": "description",
    "description": "description",
    "valor_total": "total_amount",
    "valor": "total_amount",
    "total_amount": "total_amount",
    "data_inicio": "start_date",
    "inicio": "start_date",
    "start_date": "start_date",
    "data_fim": "end_date",
    "fim": "end_date",
    "end_date": "end_date",
    "situacao": "status",
    "status": "status",
}

REQUIRED_COLUMNS: Final[frozenset[str]] = frozenset(
    {
        "municipality_ibge_code",
        "municipality_name",
        "agency",
        "agreement_number",
        "description",
        "total_amount",
        "start_date",
        "end_date",
        "status",
    }
)

STATUS_ALIASES: Final[dict[str, str]] = {
    "PLANEJADO": "PLANNED",
    "PLANNED": "PLANNED",
    "ATIVO": "ACTIVE",
    "ACTIVE": "ACTIVE",
    "CONCLUIDO": "COMPLETED",
    "COMPLETED": "COMPLETED",
    "CANCELADO": "CANCELLED",
    "CANCELLED": "CANCELLED",
    "SUSPENSO": "SUSPENDED",
    "SUSPENDED": "SUSPENDED",
}

_SC_IBGE_PATTERN = re.compile(r"^42\d{5}$")
_NEGATIVE_NUMBER_PATTERN = re.compile(r"^-\s*(?:R\$\s*)?[\d.,]+$")


def normalize_header(value: object) -> str:
    """Convert a header to an accent-free snake-case lookup key."""
    text = strip_accents(str(value)).casefold().strip()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def canonical_column(value: object) -> str:
    normalized = normalize_header(value)
    return COLUMN_ALIASES.get(normalized, normalized)


def normalize_text(value: object, *, field: str, max_length: int | None = None) -> str:
    if _is_missing(value):
        raise ValueError(f"{field} is required.")
    normalized = " ".join(str(value).split())
    if not normalized:
        raise ValueError(f"{field} is required.")
    if max_length is not None and len(normalized) > max_length:
        raise ValueError(f"{field} exceeds the {max_length} character limit.")
    return normalized


def normalize_optional_text(
    value: object, *, field: str = "value", max_length: int | None = None
) -> str | None:
    if _is_missing(value):
        return None
    normalized = " ".join(str(value).split())
    if max_length is not None and len(normalized) > max_length:
        raise ValueError(f"{field} exceeds the {max_length} character limit.")
    return normalized or None


def normalize_ibge_code(value: object) -> str:
    code = normalize_text(value, field="municipality_ibge_code")
    if not _SC_IBGE_PATTERN.fullmatch(code):
        raise ValueError("IBGE code must contain seven digits and start with 42.")
    return code


def normalize_status(value: object) -> str:
    text = strip_accents(normalize_text(value, field="status")).upper()
    try:
        return STATUS_ALIASES[text]
    except KeyError as error:
        allowed = ", ".join(sorted(set(STATUS_ALIASES.values())))
        raise ValueError(f"Unsupported status. Allowed values: {allowed}.") from error


def parse_brazilian_money(value: object) -> Decimal:
    """Parse Brazilian or invariant money text without passing through float."""
    if isinstance(value, float):
        raise ValueError("Floating-point money input is not accepted.")
    if isinstance(value, Decimal):
        if value.as_tuple().exponent > 0:
            raise ValueError("Scientific-notation money input is not accepted.")
        amount = value
    else:
        text = normalize_text(value, field="total_amount")
        if "e" in text.casefold():
            raise ValueError("Scientific-notation money input is not accepted.")
        text = text.replace("\u00a0", "").replace(" ", "").replace("R$", "")
        negative_parentheses = text.startswith("(") and text.endswith(")")
        if negative_parentheses:
            text = f"-{text[1:-1]}"

        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        elif "," in text:
            text = text.replace(".", "").replace(",", ".")
        elif text.count(".") > 1:
            text = text.replace(".", "")

        try:
            amount = Decimal(text)
        except InvalidOperation as error:
            raise ValueError("Invalid monetary value.") from error

    if not amount.is_finite():
        raise ValueError("Monetary value must be finite.")
    if amount < 0:
        raise ValueError("Monetary value cannot be negative.")
    if amount > MONEY_MAX:
        raise ValueError("Monetary value exceeds NUMERIC(16,2).")
    try:
        quantized = amount.quantize(MONEY_QUANTUM)
    except DecimalException as error:
        raise ValueError("Monetary value exceeds NUMERIC(16,2).") from error
    if amount != quantized:
        raise ValueError("Monetary value cannot have more than two decimal places.")
    if quantized > MONEY_MAX:
        raise ValueError("Monetary value exceeds NUMERIC(16,2).")
    return quantized


def parse_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = normalize_text(value, field="date")
    for date_format in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue
    raise ValueError("Date must use DD/MM/YYYY, DD-MM-YYYY, or YYYY-MM-DD.")


def looks_like_formula(value: object) -> bool:
    if not isinstance(value, str):
        return False
    text = value.lstrip()
    if not text:
        return False
    if text[0] in {"=", "+", "@"}:
        return True
    return text.startswith("-") and not _NEGATIVE_NUMBER_PATTERN.fullmatch(text)


def strip_accents(value: str) -> str:
    return "".join(
        character
        for character in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(character)
    )


def _is_missing(value: object) -> bool:
    return value is None or (isinstance(value, float) and isnan(value))
