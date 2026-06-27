import unittest

import pandas as pd

from src.phone_formatter import _format_single_phone, format_phones


class PhoneFormatterTests(unittest.TestCase):
    def test_preserves_explicit_saudi_number(self):
        self.assertEqual(_format_single_phone("+966 53 822 2254"), "+966538222254")

    def test_preserves_00_prefixed_saudi_number(self):
        self.assertEqual(_format_single_phone("00966 53 822 2254"), "+966538222254")

    def test_formats_uae_local_number_by_default(self):
        self.assertEqual(_format_single_phone("0555123456"), "+971555123456")

    def test_formats_saudi_local_number_from_row_country(self):
        df = pd.DataFrame(
            [
                {
                    "name": "Riyadh Garage",
                    "phone": "053 822 2254",
                    "complete_address": '{"country": "SA"}',
                    "address": "Riyadh, Saudi Arabia",
                }
            ]
        )

        result = format_phones(df)

        self.assertEqual(result.loc[0, "phone_e164"], "+966538222254")


if __name__ == "__main__":
    unittest.main()
