import os
import traceback

import gspread
import pandas as pd
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials


load_dotenv()


def _sheet_status(result: dict) -> str:
    status = result.get("status", "ERROR")
    message = str(result.get("message", "")).strip()
    if status == "OK" and message:
        return "PENDING"
    return status


def build_sheet_rows(df: pd.DataFrame, results: list) -> list:
    rows = [["Business Name", "Phone (E164)", "Generated Message", "Status"]]

    if len(results) != len(df):
        print(
            "[Sheets Writer] WARNING: Row/result count mismatch. "
            f"Rows: {len(df)}, results: {len(results)}"
        )

    for i, (_, row) in enumerate(df.iterrows()):
        result = results[i] if i < len(results) else {}
        rows.append(
            [
                row["name"],
                row["phone_e164"],
                result.get("message", ""),
                _sheet_status(result),
            ]
        )

    return rows


def write_to_sheets(df: pd.DataFrame, results: list) -> None:
    sheet_name = os.getenv("GOOGLE_SHEET_NAME")
    credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")

    print("[Sheets Writer] Authenticating")

    try:
        if not credentials_file or not os.path.exists(credentials_file):
            raise FileNotFoundError(credentials_file or "GOOGLE_CREDENTIALS_FILE")

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        credentials = Credentials.from_service_account_file(
            credentials_file,
            scopes=scopes,
        )
        client = gspread.authorize(credentials)

        print(f"[Sheets Writer] Opening sheet: {sheet_name}")
        spreadsheet = client.open(sheet_name)
        worksheet = spreadsheet.get_worksheet(0)

        print("[Sheets Writer] Clearing existing data")
        worksheet.clear()

        rows = build_sheet_rows(df, results)

        row_count = len(rows) - 1
        print(f"[Sheets Writer] Writing {row_count} rows")
        worksheet.update(values=rows, range_name="A1")
        print(f"[Sheets Writer] Done — wrote {row_count} rows to Google Sheets")
    except FileNotFoundError:
        print(
            f"[Sheets Writer] ERROR: Could not find Google credentials file "
            f"'{credentials_file}'. Set GOOGLE_CREDENTIALS_FILE to a valid "
            "service account JSON file path."
        )
        print(traceback.format_exc())
        return
    except gspread.exceptions.SpreadsheetNotFound:
        print(
            f"[Sheets Writer] ERROR: Could not find a Google Sheet named "
            f"'{sheet_name}'. Make sure it exists and is shared with the "
            "service account email."
        )
        print(traceback.format_exc())
        raise
    except Exception:
        print(
            "[Sheets Writer] ERROR: Could not write to Google Sheets. Check "
            "the credentials file, sheet name, and service account access."
        )
        print(traceback.format_exc())
        raise
