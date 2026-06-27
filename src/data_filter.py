import pandas as pd


def filter_no_website(df: pd.DataFrame) -> pd.DataFrame:
    print(f"[Filter] Starting filter. Input rows: {len(df)}")

    if "website" not in df.columns:
        print(
            "ERROR: The 'website' column was not found in the data. Check that "
            "the CSV is from the gosom scraper and has not been reformatted."
        )
        raise KeyError("website")

    no_website_mask = df["website"].isna() | (df["website"].str.strip() == "")
    filtered_df = df[no_website_mask]

    rows_with_no_website = len(filtered_df)
    rows_removed = len(df) - rows_with_no_website
    print(f"[Filter] Rows with no website (our targets): {rows_with_no_website}")
    print(f"[Filter] Rows removed (have a website): {rows_removed}")

    filtered_df = filtered_df.reset_index(drop=True)

    if rows_with_no_website == 0:
        print(
            "WARNING: No businesses without a website were found. All rows had "
            "a website value. Check your input data."
        )

    return filtered_df
