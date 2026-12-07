import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask, jsonify
from controllers import report_controller
from models.services.user_report_service import ReportError, UserReportService


OPTION = {
    "establishmentID": "E024", "name": "Tim Hortons", "location": "Dahdaleh Building",
    "estimatedWaitTime": 2.0, "walkingTime": 2.0
}


class TestUserReports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = 100000.0
        self.service = UserReportService(
            Path(self.tmp.name) / "reports.sqlite3", clock=lambda: self.now
        )

    def report(self, sid, answer="longer", option=None):
        visit = self.service.start(sid, option or OPTION)
        self.now = visit["readyAt"]
        self.service.submit(sid, visit["visitID"], answer)
        return visit

    def test_arrival_gate(self):
        visit = self.service.start("A", OPTION)
        with self.assertRaises(ReportError):
            self.service.submit("A", visit["visitID"], "longer")
        self.now = visit["readyAt"]
        self.service.submit("A", visit["visitID"], "longer")
        self.assertIsNone(self.service.pending("A"))

    def test_one_active_visit(self):
        self.service.start("A", OPTION)
        with self.assertRaises(ReportError):
            self.service.start("A", OPTION)

    def test_duplicate_and_cooldown(self):
        visit = self.report("A")
        with self.assertRaises(ReportError):
            self.service.submit("A", visit["visitID"], "shorter")
        with self.assertRaises(ReportError) as error:
            self.service.start("A", OPTION)
        self.assertEqual(error.exception.status, 429)
        self.now += 1800
        self.assertIsNotNone(self.service.start("A", OPTION))

    def test_expired_visit(self):
        visit = self.service.start("A", OPTION)
        self.now = visit["expiresAt"]
        with self.assertRaises(ReportError):
            self.service.submit("A", visit["visitID"], "longer")
        self.assertIsNone(self.service.pending("A"))

    def test_cancel(self):
        visit = self.service.start("A", OPTION)
        self.service.cancel("A", visit["visitID"])
        self.assertIsNone(self.service.pending("A"))
        self.assertIsNotNone(self.service.start("A", OPTION))

    def test_invalid_answer_and_wrong_session(self):
        visit = self.service.start("A", OPTION)
        self.now = visit["readyAt"]
        for sid, answer in [("A", "invalid"), ("B", "longer")]:
            with self.assertRaises(ReportError):
                self.service.submit(sid, visit["visitID"], answer)
        self.assertIsNotNone(self.service.pending("A"))

    def test_review_threshold(self):
        self.report("A")
        self.report("B")
        self.assertEqual(self.service.review_queue(), [])
        self.report("C")
        flags = self.service.review_queue()
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["session_count"], 3)
        self.assertEqual(flags[0]["direction"], "longer")
        self.report("D")
        self.assertEqual(len(self.service.review_queue()), 1)

    def test_agreement_does_not_flag(self):
        for sid in ["A", "B", "C"]:
            self.report(sid, "about_right")
        self.assertEqual(self.service.review_queue(), [])

    def test_distinct_sessions_and_time_window(self):
        self.report("A")
        self.now += 1800
        self.report("A")
        self.report("B")
        self.assertEqual(self.service.review_queue(), [])
        self.now += 3601
        self.report("C")
        self.assertEqual(self.service.review_queue(), [])

    def test_api_session_and_demo_tokens(self):
        # A minimal Flask harness tests the actual report Blueprint.
        app = Flask(__name__)
        app.config.update(TESTING=True, SECRET_KEY="testing-only")
        app.register_blueprint(report_controller.report_bp)

        @app.get("/test-search")
        def search():
            return jsonify(report_controller.attach_report_tokens({
                "diningOptions": [OPTION.copy()]
            }))

        with patch.object(report_controller, "service", self.service):
            a, b = app.test_client(), app.test_client()
            demo = a.get("/test-search?searchTime=2026-12-07T12:30").get_json()
            self.assertNotIn("reportToken", demo["diningOptions"][0])
            token = a.get("/test-search").get_json()["diningOptions"][0]["reportToken"]
            b.get("/test-search")
            self.assertEqual(b.post("/api/visit", json={"token": token}).status_code, 403)
            self.assertEqual(a.post("/api/visit", json={"token": token + "x"}).status_code, 409)
            start = a.post("/api/visit", json={"token": token})
            self.assertEqual(start.status_code, 201)
            visit = start.get_json()["visit"]
            self.assertEqual(a.get("/api/visit").get_json()["visit"], visit)
            self.now = visit["readyAt"]
            data = {"visitID": visit["visitID"], "answer": "longer"}
            self.assertEqual(a.post("/api/report", json=data).status_code, 201)
            self.assertEqual(a.post("/api/report", json=data).status_code, 409)


if __name__ == "__main__":
    unittest.main(verbosity=2)
