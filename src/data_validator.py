import sys

import pandas as pd


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _display_row_name(row: pd.Series) -> str:
    name = row.get("name")
    if pd.isna(name) or str(name).strip() == "":
        return "[missing name]"
    return str(name)


def validate(df: pd.DataFrame) -> pd.DataFrame:
    input_rows = len(df)
    print(f"[Validator] Starting validation. Input rows: {input_rows}")

    required_columns = {"name", "phone_e164"}
    if not required_columns.issubset(df.columns):
        print(
            "ERROR: Required columns missing from DataFrame. Expected 'name' and "
            "'phone_e164'. Run Modules 1-3 first before calling validate()."
        )
        raise KeyError("name and phone_e164")

    dropped_log = []
    clean_df = df

    missing_name_mask = clean_df["name"].isna() | (
        clean_df["name"].astype(str).str.strip() == ""
    )
    for _, row in clean_df[missing_name_mask].iterrows():
        dropped_log.append((_display_row_name(row), "missing business name"))
    clean_df = clean_df[~missing_name_mask]

    missing_phone_mask = clean_df["phone_e164"].isna() | (
        clean_df["phone_e164"].astype(str) == ""
    )
    for _, row in clean_df[missing_phone_mask].iterrows():
        dropped_log.append((_display_row_name(row), "no phone number after formatting"))
    clean_df = clean_df[~missing_phone_mask]

    phone_text = clean_df["phone_e164"].astype(str)
    invalid_phone_mask = (~phone_text.str.startswith("+")) | (phone_text.str.len() < 10)
    for _, row in clean_df[invalid_phone_mask].iterrows():
        dropped_log.append((_display_row_name(row), "phone number failed format check"))
    clean_df = clean_df[~invalid_phone_mask]

    clean_df = clean_df.reset_index(drop=True)

    print("[Validator] ── Validation Summary ──")
    print(f"[Validator] Input rows:  {input_rows}")
    print(f"[Validator] Rows passed: {len(clean_df)}")
    print(f"[Validator] Rows dropped: {len(dropped_log)}")

    for row_name, reason in dropped_log:
        print(f"[Validator]   ✗ {row_name} — {reason}")

    if not dropped_log:
        print("[Validator] All rows passed validation. No data dropped.")

    if len(clean_df) == 0:
        print(
            "WARNING: All rows were dropped during validation. Check input data "
            "quality — phone numbers may be in an unexpected format."
        )

    return clean_df
