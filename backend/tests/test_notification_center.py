"""Real API regression coverage, using synthetic accounts and disposable stores."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import database
from backend.main import app
from backend.storage import auth_store, json_store


class NotificationCenterTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        auth_dir = root / "auth"
        auth_dir.mkdir()
        data_dir = root / "users"
        data_dir.mkdir()
        stack.enter_context(patch.dict(os.environ, {"UNSW_ENABLE_DEV_AUTH": "0"}))
        stack.enter_context(patch.object(auth_store, "USERS_FILE", auth_dir / "users.json"))
        stack.enter_context(patch.object(auth_store, "TOKENS_FILE", auth_dir / "tokens.json"))
        stack.enter_context(patch.object(json_store, "DATA_ROOT", data_dir))
        engine = create_engine(f"sqlite:///{root / 'temporary.db'}", connect_args={"check_same_thread": False})
        stack.callback(engine.dispose)
        stack.enter_context(patch.object(database, "engine", engine))
        stack.enter_context(patch.object(database, "SessionLocal", sessionmaker(bind=engine)))
        self.client = stack.enter_context(TestClient(app))
        self.alice = self.register("learner-alice")
        self.bob = self.register("learner-bob")

    def register(self, username):
        payload = {"username": username, "password": "synthetic-password-123"}
        self.assertEqual(self.client.post("/user/register", json=payload).status_code, 200)
        response = self.client.post("/user/token", json=payload)
        self.assertEqual(response.status_code, 200)
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def get(self, path, headers=None, **kw):
        response = self.client.get(path, headers=headers or self.alice, **kw)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def create(self, title, kind="course", meta=None, headers=None):
        result = self.client.post("/notification/create", headers=headers or self.alice,
                                  json={"title": title, "type": kind, "meta": meta or {}})
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def test_filtered_paginated_inbox_counts_and_stable_order(self):
        for index in range(12):
            self.create(f"Unique material {index}", meta={"course_code": "TEST123"})
        first = self.get("/notification/inbox", params={
            "q": "test123", "state": "unread", "kind": "course", "limit": 5,
        })
        second = self.get("/notification/inbox", params={
            "q": "TEST123", "state": "unread", "kind": "COURSE", "limit": 5, "offset": 5,
        })
        self.assertEqual(first["total"], 12)
        self.assertEqual(first["counts"], {"all": 16, "unread": 14, "read": 2})
        self.assertIn("course", first["types"])
        ids = [item["id"] for item in first["items"] + second["items"]]
        self.assertEqual(ids, sorted(ids, reverse=True))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(self.get("/notification/inbox", params={"q": "does-not-exist"})["items"], [])
        self.assertEqual(self.client.get("/notification/inbox", headers=self.alice,
                                         params={"state": "bad"}).status_code, 422)

    def test_read_unread_idempotent_mark_all_and_isolation(self):
        new = self.create("Only Alice's notification")
        before_bob = self.get("/notification/inbox", headers=self.bob)
        self.assertEqual(self.client.post("/notification/mark-read", headers=self.alice,
                                          json={"id": new["id"]}).status_code, 200)
        self.assertEqual(self.get("/notification/inbox", params={"state": "read", "q":"Only Alice"})["total"], 1)
        self.assertEqual(self.client.post("/notification/mark-read", headers=self.alice,
                                          json={"id": new["id"], "read": False}).status_code, 200)
        self.assertEqual(self.get("/notification/inbox", params={"state": "unread", "q":"Only Alice"})["total"], 1)
        self.assertEqual(self.client.post("/notification/mark-all-read", headers=self.alice).json()["count"], 3)
        self.assertEqual(self.client.post("/notification/mark-all-read", headers=self.alice).json()["count"], 0)
        self.assertEqual(self.get("/notification/unread"), [])
        self.assertEqual(self.get("/notification/inbox", headers=self.bob), before_bob)
        self.assertEqual(self.client.post("/notification/mark-read", headers=self.bob,
                                          json={"id": new["id"]}).status_code, 404)
        spoofed = self.get("/notification/inbox", headers={**self.bob, "X-User-ID": "learner-alice"})
        self.assertEqual(spoofed, before_bob)

    def test_notification_validation_and_non_reused_identifiers(self):
        for body in ({"title": " "}, {"title": "x", "meta": {"oversized": "x"*4001}}):
            self.assertEqual(self.client.post("/notification/create", headers=self.alice, json=body).status_code, 422)
        n = self.create("Will be deleted")
        self.assertEqual(self.client.delete(f"/notification/{n['id']}", headers=self.alice).status_code, 200)
        self.assertGreater(self.create("Replacement")["id"], n["id"])
        self.assertEqual(self.client.post("/notification/mark-read", headers=self.alice,
                                          json={"id": True}).status_code, 422)
        self.assertEqual(self.client.get("/notification/inbox").status_code, 401)

    def test_support_records_receipt_and_notification_without_external_delivery(self):
        code = self.get("/course")[0]["course_code"]
        response = self.client.post("/notification/feedback", headers=self.alice,
                                    json={"message": "  Synthetic query  ", "category": "course", "course_code": code.lower()})
        self.assertEqual(response.status_code, 200, response.text)
        receipt = response.json()["receipt"]
        self.assertEqual(receipt["message"], "Synthetic query")
        self.assertEqual(receipt["course_code"], code)
        self.assertEqual(receipt["status"], "recorded")
        self.assertEqual(self.get("/notification/support/history")["items"], [receipt])
        notice = self.get("/notification/inbox", params={"kind": "feedback"})["items"][0]
        self.assertEqual(notice["meta"]["support_id"], receipt["id"])
        self.assertNotIn("message", notice["meta"])
        legacy = self.client.post("/notification/feedback", headers=self.alice, data={"feedback": "Legacy synthetic message"})
        self.assertEqual(legacy.status_code, 200, legacy.text)
        paginated = self.get("/notification/support/history", params={"limit": 1, "offset": 1})
        self.assertEqual(paginated["items"], [receipt])
        self.assertEqual(paginated["total"], 2)
        self.assertEqual(self.get("/notification/support/history", headers=self.bob)["total"], 0)
        self.assertEqual(self.client.get("/notification/support/history").status_code, 401)

    def test_support_validation_does_not_record_invalid_requests(self):
        for body in ({"message": " "}, {"message": "x"*2001}, {"message": "Test", "category": "invalid"},
                     {"message": "Test", "course_code": "UNENROLLED"}, []):
            response = self.client.post("/notification/feedback", headers=self.alice, json=body)
            self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.get("/notification/support/history")["total"], 0)
        self.assertEqual(self.get("/notification/inbox")["counts"]["all"], 4)

    def test_deadlines_are_real_pending_payment_records_sorted_and_scoped(self):
        now = datetime.now(timezone.utc)
        def payment(id, due, status="Pending"):
            return {"id": id, "status": status, "due_date": due, "course_code": "TEST123", "amount": 100, "currency": "AUD"}
        with json_store.edit_user("learner-alice") as data:
            data["payments"] = [
                payment(101, (now + timedelta(days=1)).date().isoformat()),
                payment(102, (now - timedelta(days=2)).isoformat()),
                payment(103, (now + timedelta(days=3)).isoformat(), "Completed"),
                payment(104, (now + timedelta(days=70)).isoformat()),
                payment(105, "not a timestamp"),
                payment(106, (now + timedelta(hours=2)).replace(tzinfo=None).isoformat()),
            ]
        reminders = self.get("/notification/deadlines")
        self.assertEqual([r["payment_id"] for r in reminders], [102, 106, 101])
        self.assertEqual([r["status"] for r in reminders], ["overdue", "upcoming", "upcoming"])
        self.assertEqual([r["payment_id"] for r in self.get("/notification/upcoming-deadlines")], [106, 101])
        self.assertFalse({101, 102, 106} & {r["payment_id"] for r in self.get(
            "/notification/deadlines", headers=self.bob)})
        self.assertTrue(reminders[-1]["due_at"].endswith("+00:00"))

    def test_concurrent_mutations_preserve_all_ids_and_other_bundle_sections(self):
        def notification_job(i):
            return self.create(f"Parallel notification {i}")["id"]
        def payment_job():
            response = self.client.post("/payment", headers=self.alice, json={
                "amount": 99, "payment_method": "Demo", "status": "Pending", "description": "Synthetic parallel payment",
            })
            self.assertEqual(response.status_code, 200, response.text)
            return response.json()["id"]
        with ThreadPoolExecutor(max_workers=8) as pool:
            tasks = [pool.submit(notification_job, i) for i in range(20)]
            payment = pool.submit(payment_job)
            ids = [task.result() for task in tasks]
            pid = payment.result()
        self.assertEqual(len(set(ids)), 20)
        self.assertEqual(self.get("/notification/inbox", params={"q":"Parallel"})["total"], 20)
        self.assertEqual(self.get(f"/payment/{pid}")["description"], "Synthetic parallel payment")
        self.assertEqual(len(self.get("/course")), 6)

    def test_atomic_edit_rolls_back_if_operation_fails(self):
        before = self.get("/notification/inbox")
        with self.assertRaises(ValueError):
            with json_store.edit_user("learner-alice") as data:
                data["notifications"].clear()
                raise ValueError("simulated failure")
        self.assertEqual(self.get("/notification/inbox"), before)


if __name__ == "__main__":
    unittest.main()
