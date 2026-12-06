import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import aggregator

FIXTURES = Path(__file__).resolve().parent / "fixtures"
HEADER = "campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA"


def run_aggregator(csv_path):
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir) / "results"
        previous = os.getcwd()
        os.chdir(temp_dir)
        try:
            sys.argv = [
                "aggregator.py",
                "--input",
                str(csv_path),
                "--output",
                str(output_dir),
            ]
            exit_code = aggregator.main()
            ctr_text = (output_dir / "top10_ctr.csv").read_text()
            cpa_text = (output_dir / "top10_cpa.csv").read_text()
        finally:
            os.chdir(previous)
    return exit_code, ctr_text, cpa_text


class AggregatorTests(unittest.TestCase):
    # Sums rows for one campaign and checks rounded CTR, CPA, and spend.
    def test_basic_sums_and_rounding(self):
        exit_code, ctr_text, cpa_text = run_aggregator(FIXTURES / "test_basic.csv")
        self.assertEqual(exit_code, 0)
        self.assertEqual(
            ctr_text,
            "\n".join(
                [
                    HEADER,
                    "CMP042,125000,6250,12500.50,625,0.0500,20.00",
                    "CMP007,450000,13500,13500.00,1350,0.0300,10.00",
                    "",
                ]
            ),
        )
        self.assertEqual(
            cpa_text,
            "\n".join(
                [
                    HEADER,
                    "CMP007,450000,13500,13500.00,1350,0.0300,10.00",
                    "CMP042,125000,6250,12500.50,625,0.0500,20.00",
                    "",
                ]
            ),
        )

    # Checks zero conversions, zero impressions, a skipped bad row, and a CTR tie.
    def test_edges(self):
        exit_code, ctr_text, cpa_text = run_aggregator(FIXTURES / "test_edges.csv")
        self.assertEqual(exit_code, 0)
        self.assertEqual(
            ctr_text,
            "\n".join(
                [
                    HEADER,
                    "CMP_ZERO_CONV,1000,250,50.00,0,0.2500,",
                    "CMP_A,200,20,40.00,2,0.1000,20.00",
                    "CMP_B,100,10,30.00,3,0.1000,10.00",
                    "",
                ]
            ),
        )
        self.assertEqual(
            cpa_text,
            "\n".join(
                [
                    HEADER,
                    "CMP_ZERO_IMP,0,0,10.00,5,,2.00",
                    "CMP_B,100,10,30.00,3,0.1000,10.00",
                    "CMP_A,200,20,40.00,2,0.1000,20.00",
                    "",
                ]
            ),
        )
        self.assertNotIn("CMP_BAD", ctr_text)
        self.assertNotIn("CMP_BAD", cpa_text)
        self.assertNotIn("CMP_ZERO_IMP", ctr_text)
        self.assertNotIn("CMP_ZERO_CONV", cpa_text)

    # Keeps only the 10 highest CTR campaigns and the 10 lowest CPA campaigns.
    def test_many_keeps_top_ten(self):
        exit_code, ctr_text, cpa_text = run_aggregator(FIXTURES / "test_many.csv")
        self.assertEqual(exit_code, 0)
        ctr_rows = ctr_text.strip().splitlines()
        cpa_rows = cpa_text.strip().splitlines()
        self.assertEqual(ctr_rows[0], HEADER)
        self.assertEqual(cpa_rows[0], HEADER)
        self.assertEqual(len(ctr_rows), 11)
        self.assertEqual(len(cpa_rows), 11)
        self.assertEqual(
            [row.split(",")[0] for row in ctr_rows[1:]],
            ["CMP12", "CMP11", "CMP10", "CMP09", "CMP08", "CMP07", "CMP06", "CMP05", "CMP04", "CMP03"],
        )
        self.assertEqual(
            [row.split(",")[0] for row in cpa_rows[1:]],
            ["CMP01", "CMP02", "CMP03", "CMP04", "CMP05", "CMP06", "CMP07", "CMP08", "CMP09", "CMP10"],
        )
        for row in cpa_rows[1:]:
            conversions = int(row.split(",")[4])
            self.assertGreater(conversions, 0)


if __name__ == "__main__":
    unittest.main()
