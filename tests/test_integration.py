import tempfile
import unittest
from pathlib import Path

from ab_testing.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]


class PipelineIntegrationTests(unittest.TestCase):
    def test_pipeline_creates_decision_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = run_pipeline(
                ROOT / "config" / "experiment_config.json",
                ROOT / "data" / "ab_testing_kpis_10000.csv",
                directory,
            )
            self.assertTrue((Path(directory) / "analysis_results.json").exists())
            self.assertTrue((Path(directory) / "decision_memo.md").exists())
            self.assertEqual(result["data_audit"]["rows"], 10000)
            self.assertEqual(len(result["results"]), 4)


if __name__ == "__main__":
    unittest.main()
