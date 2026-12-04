import tempfile
from pathlib import Path
import unittest

from csv_processing import ProcessCSV  # change 'csv_loader' to your file name (without .py)


class TestProcessCSVValidation(unittest.TestCase):
    def setUp(self):
        # Give each test an isolated temporary folder for its CSV fixture.
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name)

    def tearDown(self):
        # Remove the temporary folder created by setUp.
        self.tmp_dir.cleanup()

    def write_csv(self, name: str, content: str) -> Path:
        # Write a fixture file and return its path for ProcessCSV to load.
        path = self.base_path / name
        path.write_text(content.strip() + "\n", encoding="utf-8")
        return path

    def test_valid_ascending_iso_dates(self):
        # Check that ISO dates in ascending order locate all five required columns.
        csv_file = self.write_csv(
            "valid_asc.csv",
            """
            Date,Open,High,Low,Close
            2024-01-02,100.0,105.0,99.0,103.0
            2024-01-15,103.0,108.0,102.0,107.0
            2024-02-01,107.0,110.0,105.0,106.0
            """,
        )
        proc = ProcessCSV(csv_file)
        self.assertIs(proc.fatalerror, False)
        self.assertIs(proc.descendingcsv, False)
        self.assertEqual(
            (proc.date_loc, proc.opens_loc, proc.highs_loc, proc.lows_loc, proc.closes_loc),
            (0, 1, 2, 3, 4),
        )

    def test_valid_descending_slash_dates(self):
        # Check that descending day/month/year dates are accepted and detected.
        rows = ["Date,Open,High,Low,Close"]
        for day in range(25, 0, -1):
            rows.append(f"{day:02d}/03/2024,50.0,52.0,49.0,51.0")
        csv_file = self.write_csv("valid_desc.csv", "\n".join(rows))

        proc = ProcessCSV(csv_file)
        self.assertIs(proc.fatalerror, False)
        self.assertIs(proc.descendingcsv, True)

    def test_reordered_and_aliased_columns(self):
        # Check that alternate headers and a nonstandard column order are recognized.
        csv_file = self.write_csv(
            "aliases.csv",
            """
            Volume,Adj Close,OpenPrice,Timestamp,LowPrice,HighPrice
            1000,201.5,198.0,2024-05-14,197.0,203.0
            1200,204.0,201.5,2024-05-15,200.0,205.0
            """,
        )
        proc = ProcessCSV(csv_file)
        self.assertEqual(proc.date_loc, 3)
        self.assertEqual(proc.opens_loc, 2)
        self.assertEqual(proc.highs_loc, 5)
        self.assertEqual(proc.lows_loc, 4)
        self.assertEqual(proc.closes_loc, 1)

    def test_missing_column_raises(self):
        # Check that validation rejects a CSV without the required Close column.
        csv_file = self.write_csv(
            "missing_close.csv",
            """
            Date,Open,High,Low
            2024-01-15,100.0,105.0,99.0
            """,
        )
        with self.assertRaises(Exception):
            ProcessCSV(csv_file)

    def test_no_day_over_13_hits_eof_value_error(self):
        # Check the current error path when date-format detection finds no unambiguous day.
        csv_file = self.write_csv(
            "small_days.csv",
            """
            Date,Open,High,Low,Close
            2024-01-01,10.0,11.0,9.0,10.5
            2024-01-02,10.5,12.0,10.0,11.5
            """,
        )
        with self.assertRaises(ValueError):
            ProcessCSV(csv_file)

    def test_short_csv_fewer_than_10_rows_unbound_error(self):
        # Check the current short-file error path during date-order detection.
        csv_file = self.write_csv(
            "short.csv",
            """
            Date,Open,High,Low,Close
            2024-01-15,10.0,11.0,9.0,10.5
            2024-01-16,10.5,12.0,10.0,11.5
            """,
        )
        with self.assertRaises(UnboundLocalError):
            ProcessCSV(csv_file)


if __name__ == "__main__":
    unittest.main(verbosity=2)