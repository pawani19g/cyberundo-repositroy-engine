"""
CyberUndo Backend Modules - Unit & Integration Test Suite
---------------------------------------------------------
Tests all three modules (Risk Engine, Blast Radius, Activity Tracker)
and Flask API Blueprint endpoints.
"""

import os
import unittest
import tempfile
import json
from flask import Flask

# Import from my_module
from my_module.risk_engine import analyze_risk, get_risk_level
from my_module.blast_radius import calculate_blast_radius
from my_module.activity_tracker import log_activity, get_file_activity, VALID_EVENT_TYPES
from my_module.database import init_db
from my_module.routes import cyberundo_bp


class TestRiskEngine(unittest.TestCase):
    """Unit tests for Module 1: Risk Engine"""

    def test_example_scenario_score_80(self):
        """
        Tests Confidential (50) + 3 recipients (15) + Download allowed (15) + 1 Hour (0) = 80 (HIGH)
        """
        result = analyze_risk(
            file_id="123",
            file_name="Project_Final.pdf",
            sensitivity="Confidential",
            recipient_count=3,
            download_allowed=True,
            expiry="1 Hour"
        )
        self.assertEqual(result["file_id"], "123")
        self.assertEqual(result["file_name"], "Project_Final.pdf")
        self.assertEqual(result["risk_score"], 80)
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertIsInstance(result["risk_factors"], list)
        self.assertIsInstance(result["recommendations"], list)
        self.assertTrue(any("confidential" in f.lower() for f in result["risk_factors"]))
        self.assertTrue(any("recipients" in r.lower() for r in result["recommendations"]))

    def test_max_score_cap_at_100(self):
        """
        Sensitive (70) + 10 recipients (25) + Download allowed (15) + Never (20) = 130 -> Capped at 100 (CRITICAL)
        """
        result = analyze_risk(
            file_id="999",
            file_name="Master_Keys.pem",
            sensitivity="Sensitive",
            recipient_count=10,
            download_allowed=True,
            expiry="Never"
        )
        self.assertEqual(result["risk_score"], 100)
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_low_risk_scenario(self):
        """
        Public (10) + 1 recipient (5) + Download disabled (0) + 1 Hour (0) = 15 (LOW)
        """
        result = analyze_risk(
            file_id="101",
            file_name="Public_Flyer.png",
            sensitivity="Public",
            recipient_count=1,
            download_allowed=False,
            expiry="1 Hour"
        )
        self.assertEqual(result["risk_score"], 15)
        self.assertEqual(result["risk_level"], "LOW")

    def test_medium_risk_scenario(self):
        """
        Internal (25) + 3 recipients (15) + Download disabled (0) + 1 Day (5) = 45 (MEDIUM)
        """
        result = analyze_risk(
            file_id="202",
            file_name="Team_Notes.docx",
            sensitivity="Internal",
            recipient_count=3,
            download_allowed=False,
            expiry="1 Day"
        )
        self.assertEqual(result["risk_score"], 45)
        self.assertEqual(result["risk_level"], "MEDIUM")


class TestBlastRadius(unittest.TestCase):
    """Unit tests for Module 2: Blast Radius"""

    def test_blast_radius_structure(self):
        result = calculate_blast_radius(
            file_id="123",
            file_name="Project_Final.pdf",
            sensitivity="Confidential",
            recipient_count=3,
            download_allowed=True,
            expiry="Never"
        )
        self.assertIn("risk_level", result)
        self.assertIn("estimated_exposure", result)
        self.assertEqual(result["direct_recipients"], 3)
        self.assertEqual(result["download_risk"], "ENABLED")
        self.assertEqual(result["forwarding_risk"], "POSSIBLE")
        self.assertEqual(result["link_expiry_risk"], "UNLIMITED")
        self.assertIsInstance(result["blast_radius_summary"], str)
        self.assertIsInstance(result["exposure_chain"], list)
        
        # Verify chain elements
        self.assertEqual(result["exposure_chain"][0], "Owner")
        self.assertEqual(result["exposure_chain"][1], "3 Recipients")
        self.assertEqual(result["exposure_chain"][2], "File Access")
        self.assertEqual(result["exposure_chain"][3], "Download Enabled")

    def test_blast_radius_view_only_low_risk(self):
        result = calculate_blast_radius(
            file_id="101",
            file_name="Brochure.pdf",
            sensitivity="Public",
            recipient_count=1,
            download_allowed=False,
            expiry="1 Hour"
        )
        self.assertEqual(result["direct_recipients"], 1)
        self.assertEqual(result["download_risk"], "DISABLED")
        self.assertEqual(result["link_expiry_risk"], "LOW")
        self.assertIn("View Only", result["exposure_chain"])


class TestActivityTracker(unittest.TestCase):
    """Unit tests for Module 3: Activity Tracker & SQLite Database"""

    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db_path = self.temp_db.name
        self.temp_db.close()
        init_db(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except Exception:
                pass

    def test_log_and_retrieve_activities(self):
        file_id = "test_file_456"
        file_name = "Quarterly_Report.xlsx"

        # 1. FILE_SHARED
        event1 = log_activity(
            file_id=file_id,
            file_name=file_name,
            actor="owner@example.com",
            event_type="FILE_SHARED",
            details="Shared with alice@example.com",
            db_path=self.db_path
        )
        self.assertEqual(event1["event_type"], "FILE_SHARED")
        self.assertEqual(event1["actor"], "owner@example.com")

        # 2. LINK_OPENED
        event2 = log_activity(
            file_id=file_id,
            file_name=file_name,
            actor="alice@example.com",
            event_type="LINK_OPENED",
            details="Opened share link from IP 192.168.1.5",
            db_path=self.db_path
        )
        self.assertEqual(event2["event_type"], "LINK_OPENED")

        # 3. FILE_VIEWED
        event3 = log_activity(
            file_id=file_id,
            file_name=file_name,
            actor="alice@example.com",
            event_type="FILE_VIEWED",
            details="Viewed pages 1-5",
            db_path=self.db_path
        )
        self.assertEqual(event3["event_type"], "FILE_VIEWED")

        # 4. FILE_DOWNLOADED
        event4 = log_activity(
            file_id=file_id,
            file_name=file_name,
            actor="alice@example.com",
            event_type="FILE_DOWNLOADED",
            details="Downloaded raw XLSX file",
            db_path=self.db_path
        )
        self.assertEqual(event4["event_type"], "FILE_DOWNLOADED")

        # 5. ACCESS_REVOKED
        event5 = log_activity(
            file_id=file_id,
            file_name=file_name,
            actor="owner@example.com",
            event_type="ACCESS_REVOKED",
            details="CyberUndo revocation triggered",
            db_path=self.db_path
        )
        self.assertEqual(event5["event_type"], "ACCESS_REVOKED")

        # Retrieve all activities
        history = get_file_activity(file_id=file_id, db_path=self.db_path)
        self.assertEqual(history["file_id"], file_id)
        self.assertEqual(history["total_events"], 5)
        self.assertEqual(len(history["activities"]), 5)
        self.assertEqual(history["latest_event"]["event_type"], "ACCESS_REVOKED")

        # Check chronological order (oldest to newest)
        event_types = [a["event_type"] for a in history["activities"]]
        expected_types = ["FILE_SHARED", "LINK_OPENED", "FILE_VIEWED", "FILE_DOWNLOADED", "ACCESS_REVOKED"]
        self.assertEqual(event_types, expected_types)

    def test_invalid_event_type_raises(self):
        with self.assertRaises(ValueError):
            log_activity(
                file_id="123",
                file_name="test.txt",
                actor="user@example.com",
                event_type="INVALID_EVENT",
                db_path=self.db_path
            )


class TestFlaskBlueprintRoutes(unittest.TestCase):
    """Integration tests for Flask Blueprint REST API endpoints"""

    def setUp(self):
        self.app = Flask(__name__)
        self.app.register_blueprint(cyberundo_bp)
        self.client = self.app.test_client()

    def test_api_risk_analyze_endpoint(self):
        payload = {
            "file_id": "123",
            "file_name": "Project_Final.pdf",
            "sensitivity": "Confidential",
            "recipient_count": 3,
            "download_allowed": True,
            "expiry": "Never"
        }
        response = self.client.post(
            "/api/risk/analyze",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["file_id"], "123")
        self.assertEqual(data["risk_score"], 100)
        self.assertEqual(data["risk_level"], "CRITICAL")
        self.assertIn("risk_factors", data)
        self.assertIn("recommendations", data)

    def test_api_blast_radius_endpoint(self):
        payload = {
            "file_id": "123",
            "file_name": "Project_Final.pdf",
            "sensitivity": "Confidential",
            "recipient_count": 3,
            "download_allowed": True,
            "expiry": "Never"
        }
        response = self.client.post(
            "/api/blast-radius/analyze",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["direct_recipients"], 3)
        self.assertEqual(data["download_risk"], "ENABLED")
        self.assertIn("exposure_chain", data)

    def test_api_activity_log_and_get(self):
        log_payload = {
            "file_id": "route_test_789",
            "file_name": "Budget.pdf",
            "actor": "cfo@company.com",
            "event_type": "FILE_VIEWED",
            "details": "Reviewed financial estimates"
        }
        post_res = self.client.post(
            "/api/activity/log",
            data=json.dumps(log_payload),
            content_type="application/json"
        )
        self.assertEqual(post_res.status_code, 201)
        created_data = post_res.get_json()
        self.assertEqual(created_data["file_id"], "route_test_789")
        self.assertEqual(created_data["event_type"], "FILE_VIEWED")

        # Fetch activity
        get_res = self.client.get("/api/activity/route_test_789")
        self.assertEqual(get_res.status_code, 200)
        hist_data = get_res.get_json()
        self.assertEqual(hist_data["file_id"], "route_test_789")
        self.assertGreaterEqual(hist_data["total_events"], 1)

    def test_api_activity_log_invalid_event(self):
        log_payload = {
            "file_id": "route_test_789",
            "file_name": "Budget.pdf",
            "actor": "cfo@company.com",
            "event_type": "MALICIOUS_HACK",
            "details": "Should fail validation"
        }
        post_res = self.client.post(
            "/api/activity/log",
            data=json.dumps(log_payload),
            content_type="application/json"
        )
        self.assertEqual(post_res.status_code, 400)
        self.assertIn("error", post_res.get_json())


if __name__ == "__main__":
    unittest.main(verbosity=2)
