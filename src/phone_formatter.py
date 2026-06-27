import json
import os
import re

import pandas as pd


COUNTRY_DIALING_CODES = {
    "AE": "971",
    "SA": "966",
    "QA": "974",
    "KW": "965",
    "BH": "973",
    "OM": "968",
}

COUNTRY_NAME_CODES = {
    "united arab emirates": "971",
    "uae": "971",
    "dubai": "971",
    "abu dhabi": "971",
    "sharjah": "971",
    "saudi arabia": "966",
    "saudi": "966",
    "riyadh": "966",
    "jeddah": "966",
    "dammam": "966",
    "qatar": "974",
    "kuwait": "965",
    "bahrain": "973",
    "oman": "968",
}


def _normalise_default_country_code(value: str | None) -> str:
    if value is None or str(value).strip() == "":
        return "971"
    digits = re.sub(r"\D", "", str(value))
    return digits or "971"


def _is_plausible_e164_digits(digits: str) -> bool:
    return 8 <= len(digits) <= 15


def _country_code_from_text(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).lower()
    for marker, code in COUNTRY_NAME_CODES.items():
        if marker in text:
            return code
    return ""


def _country_code_from_complete_address(value: object) -> str:
    if pd.isna(value) or str(value).strip() == "":
        return ""

    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return _country_code_from_text(value)

    country = str(parsed.get("country", "")).upper()
    return COUNTRY_DIALING_CODES.get(country, "") or _country_code_from_text(value)


def _infer_country_code(row: pd.Series, fallback_country_code: str) -> str:
    for column in ("complete_address", "address", "timezone", "plus_code"):
        if column not in row:
            continue
        code = (
            _country_code_from_complete_address(row[column])
            if column == "complete_address"
            else _country_code_from_text(row[column])
        )
        if code:
            return code

    return fallback_country_code


def _format_single_phone(raw: str, default_country_code: str | None = None) -> str:
    if pd.isna(raw) or str(raw).strip() == "":
        return ""

    default_country_code = _normalise_default_country_code(default_country_code)
    raw_text = str(raw).strip()
    digits_only = re.sub(r"\D", "", str(raw))

    if not digits_only:
        return ""

    if raw_text.startswith("+") and _is_plausible_e164_digits(digits_only):
        return f"+{digits_only}"

    if digits_only.startswith("00") and _is_plausible_e164_digits(digits_only[2:]):
        return f"+{digits_only[2:]}"

    known_country_codes = set(COUNTRY_DIALING_CODES.values())
    if any(digits_only.startswith(code) for code in known_country_codes):
        if _is_plausible_e164_digits(digits_only):
            return f"+{digits_only}"

    if digits_only.startswith("0") and len(digits_only) >= 8:
        local_digits = digits_only[1:]
        result_digits = f"{default_country_code}{local_digits}"
        if _is_plausible_e164_digits(result_digits):
            return f"+{result_digits}"

    result_digits = f"{default_country_code}{digits_only}"
    if _is_plausible_e164_digits(result_digits):
        return f"+{result_digits}"

    return ""


def format_phones(df: pd.DataFrame) -> pd.DataFrame:
    print(f"[Phone Formatter] Formatting {len(df)} phone numbers...")

    if "phone" not in df.columns:
        print("ERROR: 'phone' column not found. Cannot format phone numbers.")
        raise KeyError("phone")

    fallback_country_code = _normalise_default_country_code(
        os.getenv("PHONE_DEFAULT_COUNTRY_CODE")
    )
    df["phone_e164"] = df.apply(
        lambda row: _format_single_phone(
            row["phone"],
            default_country_code=_infer_country_code(row, fallback_country_code),
        ),
        axis=1,
    )

    successfully_formatted = (df["phone_e164"] != "").sum()
    could_not_format = len(df) - successfully_formatted

    print(f"[Phone Formatter] Successfully formatted: {successfully_formatted}")
    print(
        "[Phone Formatter] Could not format (will be dropped in validation): "
        f"{could_not_format}"
    )

    return df
