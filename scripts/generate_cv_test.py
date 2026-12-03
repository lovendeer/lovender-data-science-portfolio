"""Focused tests for evidence handling; no frontend or project files are changed."""
import unittest

from generate_cv import build_content, measured_sentence


class EvidenceTests(unittest.TestCase):
    def test_pending_projects_do_not_claim_results(self):
        projects = build_content({})["projects"]
        self.assertTrue(all("In development" in item["status"] for item in projects))
        self.assertTrue(all("no measured performance claim" in item["bullets"][1] for item in projects))

    def test_churn_uses_only_frozen_test_not_validation(self):
        payload = {"models": [
            {"name": "Logistic regression — frozen test", "metrics": {"rocAuc": 0.8324059}},
            {"name": "Random forest", "metrics": {"rocAuc": 0.99}},
        ]}
        sentence = measured_sentence("churn", payload)
        self.assertIn("0.832", sentence)
        self.assertNotIn("0.990", sentence)

    def test_nonfinite_metrics_are_not_used(self):
        payload = {"models": [{"name": "Logistic regression — frozen test", "metrics": {"rocAuc": float('nan')}}]}
        self.assertNotIn("nan", measured_sentence("churn", payload).lower())

    def test_retail_count_comes_from_cleaned_records(self):
        sentence = measured_sentence("retail", {"overview": {"rows": 999, "cleanRows": 123}})
        self.assertIn("123", sentence)
        self.assertNotIn("999", sentence)

    def test_freelance_dates_remain_unsupplied(self):
        job = build_content({})["experience"][1]
        self.assertEqual(job["title"], "Freelance Data Analyst")
        self.assertEqual(job["date"], "")

    def test_mobility_uses_cv_selected_model_and_mae_not_last_model_rmse(self):
        payload = {"evidence": {"selected_model": "Ridge regression"}, "models": [
            {"name": "Ridge regression", "metrics": {"MAE": 908.448, "RMSE": 1267.51}},
            {"name": "Gradient-boosted trees", "metrics": {"MAE": 1161.61, "RMSE": 1625.19}},
        ]}
        sentence = measured_sentence("mobility", payload)
        self.assertIn("Ridge regression", sentence)
        self.assertIn("908.4", sentence)
        self.assertNotIn("1,625", sentence)


if __name__ == "__main__":
    unittest.main()
