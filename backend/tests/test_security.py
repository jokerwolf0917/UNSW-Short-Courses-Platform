"""Regression tests for the demo application's deployment boundary."""
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import database
from backend.routers import credentials
from backend.storage import auth_store, json_store

with patch.dict(os.environ, {"UNSW_CORS_ORIGINS": "http://localhost:5173"}):
    from backend.main import app


class SecurityBoundaryTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        base = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        auth_dir = base / "static" / "data" / "auth"
        auth_dir.mkdir(parents=True)
        user_dir = base / "static" / "data" / "users"
        user_dir.mkdir(parents=True)
        files_dir = base / "static" / "files"
        files_dir.mkdir(parents=True)

        # Never touch checked-in demo data or a user's DATABASE_URL.
        stack.enter_context(patch.dict(os.environ, {}))
        os.environ.pop("UNSW_ENABLE_DEV_AUTH", None)
        stack.enter_context(patch.object(auth_store, "USERS_FILE", auth_dir / "users.json"))
        stack.enter_context(patch.object(auth_store, "TOKENS_FILE", auth_dir / "tokens.json"))
        stack.enter_context(patch.object(json_store, "DATA_ROOT", user_dir))
        stack.enter_context(patch.object(credentials, "BASE_DIR", base))
        stack.enter_context(patch.object(credentials, "FILES_DIR", files_dir))
        self.files_dir = files_dir

        engine = create_engine(f"sqlite:///{base / 'test.db'}", connect_args={"check_same_thread": False})
        stack.callback(engine.dispose)
        stack.enter_context(patch.object(database, "engine", engine))
        stack.enter_context(patch.object(
            database, "SessionLocal", sessionmaker(autocommit=False, autoflush=False, bind=engine)
        ))
        self.client = stack.enter_context(TestClient(app))

    def register_and_login(self, username):
        payload = {"username": username, "password": "synthetic-pass-123"}
        self.assertEqual(self.client.post("/user/register", json=payload).status_code, 200)
        response = self.client.post("/user/token", json=payload)
        self.assertEqual(response.status_code, 200)
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})

    def test_bearer_required_and_identity_cannot_be_overridden(self):
        alice = self.register_and_login("alice")
        self.register_and_login("bob")
        for headers in (
            {},
            {"X-User-ID": "alice"},
            {"Authorization": "Bearer devtoken:alice"},
            {"Authorization": "Bearer "},
        ):
            with self.subTest(headers=headers):
                self.assertEqual(self.client.get("/user/me", headers=headers).status_code, 401)
        response = self.client.get("/user/me", headers={**alice, "X-User-ID": "bob"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "alice")

    def test_developer_shortcut_requires_explicit_opt_in_and_existing_user(self):
        self.register_and_login("alice")
        with patch.dict(os.environ, {"UNSW_ENABLE_DEV_AUTH": "1"}):
            self.assertEqual(self.client.get("/user/me", headers={"X-User-ID": "alice"}).status_code, 200)
            self.assertEqual(
                self.client.get("/user/me", headers={"Authorization": "Bearer devtoken:alice"}).status_code, 200
            )
            self.assertEqual(
                self.client.get(
                    "/user/me", headers={"X-User-ID": "alice", "Authorization": "Bearer invalid"}
                ).status_code,
                401,
            )
            self.assertEqual(self.client.get("/course", headers={"X-User-ID": "unknown"}).status_code, 401)

    def test_logout_revokes_case_insensitive_bearer_token(self):
        alice = self.register_and_login("alice")
        lower_case_auth = {"Authorization": alice["Authorization"].replace("Bearer", "bearer", 1)}
        self.assertEqual(self.client.post("/user/logout", headers=lower_case_auth).status_code, 200)
        self.assertEqual(self.client.get("/user/me", headers=alice).status_code, 401)

    def test_static_storage_has_no_public_route(self):
        self.register_and_login("alice")
        self.assertNotIn("/static", {route.path for route in app.routes})
        self.assertEqual(self.client.get("/static/data/auth/isolated.json").status_code, 404)

    def test_cors_only_allows_configured_origins(self):
        request_headers = {"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "Authorization"}
        local = self.client.options("/user/me", headers={**request_headers, "Origin": "http://localhost:5173"})
        self.assertEqual(local.status_code, 200)
        self.assertEqual(local.headers.get("Access-Control-Allow-Origin"), "http://localhost:5173")
        self.assertNotIn("Access-Control-Allow-Credentials", local.headers)
        other = self.client.options("/user/me", headers={**request_headers, "Origin": "https://untrusted.example"})
        self.assertEqual(other.status_code, 400)
        self.assertNotIn("Access-Control-Allow-Origin", other.headers)

    def test_dev_seed_endpoints_are_disabled_by_default(self):
        alice = self.register_and_login("alice")
        for path in ("/course/dev/seed", "/payment/dev/seed", "/notification/dev/seed", "/credentials/dev/seed"):
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, headers=alice).status_code, 404)

    def test_credential_pdf_is_generated_and_accessible_only_to_owner(self):
        alice = self.register_and_login("alice")
        bob = self.register_and_login("bob")
        created = self.client.post("/credentials/generate", headers=alice, data={"title": "Synthetic <Course>"})
        self.assertEqual(created.status_code, 200, created.text)
        cred_id = created.json()["credential_id"]
        listed = self.client.get("/credentials/", headers=alice)
        self.assertEqual(listed.status_code, 200, listed.text)
        url = listed.json()[0]["pdfUrl"]
        self.assertEqual(url, f"/credentials/{cred_id}/pdf")
        downloaded = self.client.get(url, headers=alice)
        self.assertEqual(downloaded.status_code, 200)
        self.assertTrue(downloaded.content.startswith(b"%PDF"))
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get(url, headers=bob).status_code, 404)

    def test_upload_and_download_certificate(self):
        alice = self.register_and_login("alice")
        uploaded_bytes = b"%PDF-synthetic-file"
        response = self.client.post(
            "/credentials/upload", headers=alice, data={"title": "Synthetic upload"},
            files={"file": ("course.pdf", uploaded_bytes, "application/pdf")},
        )
        self.assertEqual(response.status_code, 200, response.text)
        url = f"/credentials/{response.json()['credential_id']}/pdf"
        self.assertEqual(self.client.get(url, headers=alice).content, uploaded_bytes)
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_development_seed_requires_own_user_and_allowed_pdf_path(self):
        alice = self.register_and_login("alice")
        self.register_and_login("bob")
        sample = self.files_dir / "example.pdf"
        sample.write_bytes(b"%PDF-synthetic-sample")
        with patch.dict(os.environ, {"UNSW_ENABLE_DEV_AUTH": "1"}):
            params = {"username": "alice", "title": "Synthetic", "pdf_path": "static/files/example.pdf"}
            self.assertEqual(self.client.post("/credentials/dev/seed", params=params).status_code, 401)
            self.assertEqual(
                self.client.post("/credentials/dev/seed", headers=alice, params={**params, "username": "bob"}).status_code, 403
            )
            self.assertEqual(
                self.client.post("/credentials/dev/seed", headers=alice, params={**params, "pdf_path": "static/data/auth/isolated.pdf"}).status_code, 404
            )
            self.assertEqual(
                self.client.post("/credentials/dev/seed", headers=alice, params=params).status_code, 200
            )

    def test_registration_and_credential_filename_validation(self):
        self.assertEqual(
            self.client.post("/user/register", json={"username": "../unsafe", "password": "synthetic-pass-123"}).status_code,
            400,
        )
        alice = self.register_and_login("alice")
        for filename in ("../unsafe.pdf", "folder/doc.pdf", "folder\\doc.pdf", "not_pdf.txt"):
            with self.subTest(filename=filename):
                response = self.client.post(
                    "/credentials/generate", headers=alice, data={"title": "Synthetic", "filename": filename}
                )
                self.assertEqual(response.status_code, 400)
        self.assertFalse((self.files_dir / "unsafe.pdf").exists())


if __name__ == "__main__":
    unittest.main()
