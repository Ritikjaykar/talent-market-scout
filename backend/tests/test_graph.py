import os
import unittest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.tools import countries_for_location, country_for_location, location_variants


client = TestClient(app)


class TalentMarketScoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_mode = os.environ.get("DEMO_MODE")
        os.environ["DEMO_MODE"] = "true"

    @classmethod
    def tearDownClass(cls):
        if cls.old_mode is None:
            os.environ.pop("DEMO_MODE", None)
        else:
            os.environ["DEMO_MODE"] = cls.old_mode

    def test_health_identifies_talent_service(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["service"], "talent-market-scout")

    def test_country_is_inferred_from_location(self):
        self.assertEqual(country_for_location("Austin, Texas"), "us")
        self.assertEqual(country_for_location("Bangalore, India"), "in")
        self.assertEqual(country_for_location("Tokyo, Japan"), "jp")
        self.assertEqual(country_for_location("Berlin, DE"), "de")
        self.assertEqual(countries_for_location("Global"), ["us", "gb", "ca", "au", "in", "sg"])

    def test_indian_city_variants_match_provider_names(self):
        self.assertEqual(location_variants("Gurugram, India"), ["Gurgaon", "Gurugram", "Gurugram, India"])
        self.assertEqual(location_variants("Pune, India"), ["Pune", "Pune, India"])

    def test_clear_request_generates_talent_brief(self):
        response = client.post("/api/v1/research", json={"role": "Data Analyst", "location": "Bangalore, India", "target_postings": 20})
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["status"], "completed")
        report = client.get(f"/api/v1/reports/{body['report_id']}").json()
        self.assertEqual(report["request_summary"]["role"], "Data Analyst")
        self.assertGreaterEqual(report["demand"]["relevant_postings"], 20)
        self.assertIn(report["hiring_outlook"]["label"], ["Favourable", "Competitive", "Hard to fill"])
        self.assertTrue(report["skills"])
        self.assertEqual(report["run_notes"]["postings_analysed"], report["demand"]["relevant_postings"])

    def test_single_word_city_is_not_repeated_as_clarification(self):
        response = client.post("/api/v1/research", json={"role": "Data Analyst", "location": "Bangalore", "target_postings": 10})
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.json()["status"], "needs_clarification")

    def test_ambiguous_request_pauses_and_resumes_same_thread(self):
        response = client.post("/api/v1/research", json={"role": "Engineer", "location": "Texas"})
        paused = response.json()
        self.assertEqual(paused["status"], "needs_clarification")
        self.assertGreaterEqual(len(paused["pending_questions"]), 1)
        resumed = client.post(f"/api/v1/research/{paused['research_id']}/resume", json={"answers": {"role": "Software Engineer", "location": "Austin, Texas", "seniority": "mid-level"}})
        self.assertEqual(resumed.status_code, 200)
        self.assertEqual(resumed.json()["status"], "completed")
        self.assertEqual(resumed.json()["thread_id"], paused["thread_id"])

    def test_plan_approval_pause(self):
        response = client.post("/api/v1/research", json={"role": "Product Designer", "location": "Toronto, Canada", "approve_plan": True})
        self.assertEqual(response.json()["status"], "needs_approval")
        resumed = client.post(f"/api/v1/research/{response.json()['research_id']}/resume", json={"approved": True})
        self.assertEqual(resumed.json()["status"], "completed")

    def test_markdown_export_and_history(self):
        body = client.post("/api/v1/research", json={"role": "Backend Engineer", "location": "London, UK"}).json()
        markdown = client.get(f"/api/v1/reports/{body['report_id']}/export?format=markdown")
        self.assertEqual(markdown.status_code, 200)
        self.assertIn("# Talent Market Scout brief", markdown.text)
        self.assertGreaterEqual(len(client.get("/api/v1/research").json()["items"]), 1)


if __name__ == "__main__":
    unittest.main()
