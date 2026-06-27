import pandas as pd


def read_csv(file_path: str) -> pd.DataFrame:
    print(f"[CSV Reader] Loading file: {file_path}")

    try:
        df = pd.read_csv(file_path, dtype={"phone": str})
    except FileNotFoundError:
        print(
            f"ERROR: Could not find the file at {file_path}. Check that the CSV "
            "is in the correct folder."
        )
        raise

    df.columns = df.columns.str.strip()

    row_count, column_count = df.shape
    print(f"[CSV Reader] Loaded {row_count} rows and {column_count} columns.")
    print(f"[CSV Reader] Columns found: {list(df.columns)}")

    if row_count == 0:
        print("WARNING: File loaded but contains zero data rows. Check scraper output.")

    return df
