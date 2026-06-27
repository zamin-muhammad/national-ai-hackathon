import pandas as pd


def _safe_string(row: pd.Series, key: str) -> str:
    value = row.get(key, "")
    if pd.isna(value):
        return ""
    return str(value).strip()


def _safe_float(row: pd.Series, key: str) -> float:
    value = row.get(key)
    return float(value) if pd.notna(value) else 0.0


def _safe_int(row: pd.Series, key: str) -> int:
    value = row.get(key)
    return int(value) if pd.notna(value) else 0


def build_profiles(row: pd.Series) -> dict:
    if pd.isna(row.get("name")):
        return {
            "name": "Unknown Business",
            "category": "",
            "location": "",
            "star_rating": 0.0,
            "review_count": 0,
            "phone": "",
        }

    return {
        "name": _safe_string(row, "name"),
        "category": _safe_string(row, "category"),
        "location": _safe_string(row, "address"),
        "star_rating": _safe_float(row, "rating"),
        "review_count": _safe_int(row, "reviews"),
        "phone": _safe_string(row, "phone_e164"),
    }
