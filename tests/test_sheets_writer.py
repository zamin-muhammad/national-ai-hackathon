import unittest

import pandas as pd

from src.sheets_writer import build_sheet_rows


class SheetsWriterTests(unittest.TestCase):
    def test_build_sheet_rows_keeps_all_leads_when_results_are_shorter(self):
        df = pd.DataFrame(
            [
                {"name": "Lead 1", "phone_e164": "+966500000001"},
                {"name": "Lead 2", "phone_e164": "+966500000002"},
            ]
        )
        results = [{"message": "Hello Lead 1", "status": "OK"}]

        rows = build_sheet_rows(df, results)

        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1], ["Lead 1", "+966500000001", "Hello Lead 1", "PENDING"])
        self.assertEqual(rows[2], ["Lead 2", "+966500000002", "", "ERROR"])

    def test_build_sheet_rows_marks_rejected_variation(self):
        df = pd.DataFrame([{"name": "Lead 1", "phone_e164": "+966500000001"}])
        results = [{"message": "Similar draft", "status": "VARIATION_REJECTED"}]

        rows = build_sheet_rows(df, results)

        self.assertEqual(
            rows[1],
            ["Lead 1", "+966500000001", "Similar draft", "VARIATION_REJECTED"],
        )


if __name__ == "__main__":
    unittest.main()
