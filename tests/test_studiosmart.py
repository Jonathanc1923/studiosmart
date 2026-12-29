"""Pruebas de seguridad, concurrencia anti-hack, pool multi-clave, failover y flujo completo."""

from __future__ import annotations

import io
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import replicate
from fastapi.testclient import TestClient
from PIL import Image

from app import app
from key_pool import CodedGenerationError, ReplicateKeyPool, discover_keys
from replicate_service import key_pool
from themes import THEMES, build_collage_prompt


def _make_png(w: int, h: int, color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format="PNG")
    return buf.getvalue()


SELFIE_BYTES = _make_png(600, 600, (190, 150, 120))
FAKE_COLLAGE_BYTES = _make_png(1200, 800, (240, 245, 250))


class FakeFileOutput:
    def read(self) -> bytes:
        return FAKE_COLLAGE_BYTES


class FakeProviderError(Exception):
    def __init__(self, msg: str, status: int | None = None):
        super().__init__(msg)
        self.status = status


def test_public_pages_no_admin_link_no_technical_leaks_and_healthz():
    anon = TestClient(app)

    r_health = anon.get("/healthz")
    assert r_health.status_code == 200 and r_health.json()["status"] == "ok"

    r_home = anon.get("/")
    assert r_home.status_code == 200
    low = r_home.text.lower()
    assert "studiosmart" in low
    assert "sesión familiar" in low
    assert "recuerdo familiar" in low
    assert "6 fotografías" not in low
    assert 'href="/admin"' not in low  # Admin solo accesible por barra URL
    assert 'id="planes"' not in low  # Sin info de créditos en el inicio público
    assert 'id="progressFill"' in r_home.text  # Barra de progreso 60s
    for forbidden in ("replicate", "gpt", "sunburst", "openai", "api_token"):
        assert forbidden not in low

    r_pub = anon.get("/api/public/info")
    assert r_pub.status_code == 200
    pub = r_pub.json()
    assert len(pub["themes"]) == 80
    assert pub["max_credits"] == 100
    assert pub["max_selfies"] == 7
    for forbidden in ("replicate", "gpt", "sunburst", "openai", "prompt"):
        assert forbidden not in r_pub.text.lower()

    assert Path("static/assets/logo.jpg").exists()
    assert Path("static/assets/logo-icon.jpg").exists()
    for t in THEMES:
        assert Path(t["preview"].lstrip("/")).exists()


def test_all_people_prompt_enforces_complete_group_in_every_frame():
    _, prompt = build_collage_prompt("playa-hora-dorada", 4)
    assert "ALL 4 PEOPLE MUST APPEAR TOGETHER IN EVERY SINGLE ONE OF THE 6 PHOTOGRAPHIC FRAMES" in prompt
    assert "DO NOT create solo portraits" in prompt
    assert "NEVER omit" in prompt


def test_key_pool_unlimited_discovery_exclusive_concurrency_queue_and_failover():
    env_override = {
        "REPLICATE_API_TOKENS": "r8_key_a, r8_key_b",
        "REPLICATE_API_TOKEN_1": "r8_key_c",
        "REPLICATE_API_TOKEN_10": "r8_key_d",
    }
    with patch.dict(os.environ, env_override, clear=False):
        found = [tok for tok, _ in discover_keys("r8_key_e\nr8_key_a")]
        for k in ("r8_key_a", "r8_key_b", "r8_key_c", "r8_key_d", "r8_key_e"):
            assert k in found
        assert found.count("r8_key_a") == 1  # deduplicado

    # Test 1: Exclusive 1-job-per-key + FIFO queueing across 2 keys and 4 concurrent jobs
    with patch.dict(
        os.environ,
        {"REPLICATE_API_TOKENS": "r8_pool_1,r8_pool_2", "REPLICATE_API_TOKEN": ""},
        clear=False,
    ):
        # Asegura que no se mezclen claves con prefijo REPLICATE_API_TOKEN_* del entorno
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("REPLICATE_API_TOKEN", "REPLICATE_API_KEY", "REPLICATE_KEY"))
        }
        clean_env["REPLICATE_API_TOKENS"] = "r8_pool_1,r8_pool_2"
        with patch.dict(os.environ, clean_env, clear=True):
            pool = ReplicateKeyPool(queue_timeout_seconds=10.0)
            active_per_key: dict[str, int] = {}
            max_active_per_key: dict[str, int] = {}
            max_global_parallel = 0
            cur_global = 0
            lock = threading.Lock()
            used_keys: list[str] = []

            def worker(_i):
                def job(tok, _label):
                    nonlocal cur_global, max_global_parallel
                    with lock:
                        active_per_key[tok] = active_per_key.get(tok, 0) + 1
                        max_active_per_key[tok] = max(max_active_per_key.get(tok, 0), active_per_key[tok])
                        cur_global += 1
                        max_global_parallel = max(max_global_parallel, cur_global)
                        used_keys.append(tok)
                    time.sleep(0.18)
                    with lock:
                        active_per_key[tok] -= 1
                        cur_global -= 1
                    return tok

                return pool.execute_with_failover(job)

            with ThreadPoolExecutor(max_workers=4) as ex:
                results = list(ex.map(worker, range(4)))

            assert len(results) == 4
            assert set(used_keys) == {"r8_pool_1", "r8_pool_2"}
            assert max_active_per_key["r8_pool_1"] == 1
            assert max_active_per_key["r8_pool_2"] == 1
            assert max_global_parallel == 2  # 2 en paralelo, 2 esperaron en cola

    # Test 2: Automatic failover when Key 1 reports insufficient credits (402)
    clean_env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("REPLICATE_API_TOKEN", "REPLICATE_API_KEY", "REPLICATE_KEY"))
    }
    clean_env["REPLICATE_API_TOKENS"] = "r8_no_credit,r8_healthy_key"
    with patch.dict(os.environ, clean_env, clear=True):
        pool = ReplicateKeyPool(queue_timeout_seconds=5.0)
        incidents = []

        def failover_job(tok, _label):
            if tok == "r8_no_credit":
                raise FakeProviderError("Insufficient credit / billing required", status=402)
            return f"ok:{tok}"

        res = pool.execute_with_failover(
            failover_job,
            on_key_incident=lambda code, lbl, detail: incidents.append((code, lbl, detail)),
        )
        assert res == "ok:r8_healthy_key"
        assert len(incidents) == 1 and incidents[0][0] == "ERR-SRV-03"
        status = pool.get_status()
        assert status["counts"]["exhausted"] == 1
        assert status["counts"]["idle"] == 1

        # If healthy key ALSO runs out of credits -> CodedGenerationError ERR-SRV-03
        try:
            pool.execute_with_failover(
                lambda tok, lbl: (_ for _ in ()).throw(FakeProviderError("Payment required", status=402))
            )
            assert False, "Expected CodedGenerationError"
        except CodedGenerationError as exc:
            assert exc.code == "ERR-SRV-03"

        # Reset reactivates both keys
        assert pool.reset_key_states() == 2


def test_security_credits_concurrency_coded_errors_and_admin_reports():
    anon = TestClient(app)
    admin = TestClient(app)
    alice = TestClient(app)
    bob = TestClient(app)

    assert admin.get("/api/admin/dashboard").status_code == 401
    assert admin.post("/api/admin/login", json={"password": "wrong"}).status_code == 401
    r_adm = admin.post("/api/admin/login", json={"password": "Dosmil123#"})
    assert r_adm.status_code == 200
    assert "ss_admin_session" in r_adm.cookies

    assert admin.post(
        "/api/admin/users",
        json={"username": "bad101", "full_name": "Bad", "password": "abcd", "credits": 101},
    ).status_code == 422

    u_a = admin.post(
        "/api/admin/users",
        json={"username": "test_alice", "full_name": "Alice Familia", "password": "pass1234", "credits": 6},
    ).json()["user"]
    u_b = admin.post(
        "/api/admin/users",
        json={"username": "test_bob", "full_name": "Bob Race", "password": "pass1234", "credits": 1},
    ).json()["user"]

    ua_id = u_a["id"]
    ub_id = u_b["id"]

    clean_env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("REPLICATE_API_TOKEN", "REPLICATE_API_KEY", "REPLICATE_KEY"))
    }
    clean_env["REPLICATE_API_TOKENS"] = "r8_test_k1,r8_test_k2"

    try:
        with patch.dict(os.environ, clean_env, clear=True):
            key_pool.sync_keys()
            key_pool.reset_key_states()

            assert alice.post("/api/auth/login", json={"username": "test_alice", "password": "pass1234"}).status_code == 200
            assert bob.post("/api/auth/login", json={"username": "test_bob", "password": "pass1234"}).status_code == 200

            files_2 = [
                ("files", ("p1.png", SELFIE_BYTES, "image/png")),
                ("files", ("p2.png", SELFIE_BYTES, "image/png")),
            ]

            # Quality tampering -> coded ERR-IMG-02
            r_tamper = alice.post("/api/generate", files=files_2, data={"theme_id": "hoja-familiar-estudio", "quality_tier": "free"})
            assert r_tamper.status_code == 400
            assert r_tamper.json()["error_code"] == "ERR-IMG-02"

            # Corrupted image input -> coded ERR-IMG-02
            r_corrupt = alice.post(
                "/api/generate",
                files=[("files", ("bad.jpg", b"not-an-image", "image/jpeg"))],
                data={"theme_id": "hoja-familiar-estudio", "quality_tier": "normal"},
            )
            assert r_corrupt.status_code == 400
            assert r_corrupt.json()["error_code"] == "ERR-IMG-02"

            # Exceeding max 7 selfies -> coded ERR-IMG-02
            files_8 = [("files", (f"p{i}.png", SELFIE_BYTES, "image/png")) for i in range(8)]
            r_too_many = alice.post(
                "/api/generate",
                files=files_8,
                data={"theme_id": "hoja-familiar-estudio", "quality_tier": "normal"},
            )
            assert r_too_many.status_code == 400
            assert r_too_many.json()["error_code"] == "ERR-IMG-02"

            captured_calls = []

            def fake_run(self, model_id, input):
                time.sleep(0.12)
                captured_calls.append({"quality": input["quality"], "n_imgs": len(input["input_images"])})
                return [FakeFileOutput()]

            with patch.object(replicate.Client, "run", fake_run):
                # Alice: Alta costs 5 -> medium
                r1 = alice.post(
                    "/api/generate",
                    files=files_2,
                    data={"theme_id": "hollywood-bn", "quality_tier": "alta", "aspect_ratio": "3:2", "cost": "0"},
                )
                assert r1.status_code == 200, r1.text
                d1 = r1.json()
                assert d1["credits"] == 1
                assert captured_calls[-1]["quality"] == "medium"
                alice_photo_id = d1["photo"]["id"]

                # Insufficient credits -> coded ERR-CRED-01
                r2 = alice.post("/api/generate", files=files_2, data={"theme_id": "hollywood-bn", "quality_tier": "alta"})
                assert r2.status_code == 402
                assert r2.json()["error_code"] == "ERR-CRED-01"

                # Normal costs 1 -> low
                r3 = alice.post("/api/generate", files=files_2, data={"theme_id": "playa-hora-dorada", "quality_tier": "normal"})
                assert r3.status_code == 200 and r3.json()["credits"] == 0
                assert captured_calls[-1]["quality"] == "low"

                # Concurrency double-spend attack on Bob (1 credit, 8 parallel threads)
                bob_cookies = dict(bob.cookies)

                def attack_bob(_):
                    c = TestClient(app)
                    c.cookies.update(bob_cookies)
                    return c.post(
                        "/api/generate",
                        files=[("files", ("s1.png", SELFIE_BYTES, "image/png"))],
                        data={"theme_id": "hoja-familiar-estudio", "quality_tier": "normal"},
                    ).status_code

                with ThreadPoolExecutor(max_workers=8) as ex:
                    statuses = list(ex.map(attack_bob, range(8)))
                assert statuses.count(200) == 1, statuses
                assert statuses.count(402) == 7, statuses
                assert bob.get("/api/auth/me").json()["user"]["credits"] == 0

            # Input rejected by provider -> ERR-IMG-02 + refund
            assert admin.patch(f"/api/admin/users/{ua_id}/credits", json={"delta": 5}).status_code == 200

            def safety_reject(self, model_id, input):
                raise FakeProviderError("Input rejected by moderation / safety filter", status=422)

            with patch.object(replicate.Client, "run", safety_reject):
                r_rej = alice.post("/api/generate", files=files_2, data={"theme_id": "hollywood-bn", "quality_tier": "alta"})
                assert r_rej.status_code == 400
                assert r_rej.json()["error_code"] == "ERR-IMG-02"
                assert "replicate" not in r_rej.text.lower()
                assert alice.get("/api/auth/me").json()["user"]["credits"] == 5

            # Unexpected provider failure -> ERR-GEN-05 + refund + Admin error report logged
            def failing_run(self, model_id, input):
                raise RuntimeError("Simulated upstream crash")

            with patch.object(replicate.Client, "run", failing_run):
                rf = alice.post("/api/generate", files=files_2, data={"theme_id": "hollywood-bn", "quality_tier": "alta"})
                assert rf.status_code == 503
                assert rf.json()["error_code"] == "ERR-GEN-05"
                assert "replicate" not in rf.text.lower()
                assert "simulated upstream crash" not in rf.text.lower()
                assert alice.get("/api/auth/me").json()["user"]["credits"] == 5

            # Admin dashboard sees error reports and key pool
            dash = admin.get("/api/admin/dashboard").json()
            codes_logged = {e["code"] for e in dash["error_reports"]}
            assert {"ERR-CRED-01", "ERR-IMG-02", "ERR-GEN-05"}.issubset(codes_logged)
            assert dash["key_pool"]["total"] == 2

            # Private photo isolation (IDOR)
            assert anon.get(f"/api/photos/{alice_photo_id}/file").status_code == 401
            assert bob.get(f"/api/photos/{alice_photo_id}/file").status_code == 403
            assert alice.get(f"/api/photos/{alice_photo_id}/file").status_code == 200
            assert admin.get(f"/api/photos/{alice_photo_id}/file").status_code == 200

            # Immediate access revocation
            assert admin.patch(f"/api/admin/users/{ua_id}/access", json={"is_active": False}).status_code == 200
            assert alice.get("/api/my/photos").status_code == 401
            assert alice.post("/api/auth/login", json={"username": "test_alice", "password": "pass1234"}).status_code == 403
    finally:
        # Clean up test users & error reports generated during test
        admin.delete(f"/api/admin/users/{ua_id}")
        admin.delete(f"/api/admin/users/{ub_id}")
        dash_after = admin.get("/api/admin/dashboard").json()
        for err in dash_after.get("error_reports", []):
            admin.patch(f"/api/admin/errors/{err['id']}", json={"resolved": True})
        admin.delete("/api/admin/errors/resolved")


def test_free_trial_easy_credentials_single_normal_photo_and_upgrade():
    admin = TestClient(app)
    trial_client = TestClient(app)

    assert admin.post("/api/admin/login", json={"password": "Dosmil123#"}).status_code == 200

    res = admin.post("/api/admin/users/trial", json={"full_name": "Sofía López"})
    assert res.status_code == 200, res.text
    payload = res.json()
    username = payload["username"]
    code = payload["code"]
    trial_user = payload["user"]
    tid = trial_user["id"]

    # Easy credentials check: lowercase letters + digits, 4-digit numeric code, 1 credit, is_trial=True
    assert username.startswith("sofia") and username.isalnum() and username.islower()
    assert len(code) == 4 and code.isdigit()
    assert trial_user["credits"] == 1
    assert trial_user["is_trial"] is True

    clean_env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("REPLICATE_API_TOKEN", "REPLICATE_API_KEY", "REPLICATE_KEY"))
    }
    clean_env["REPLICATE_API_TOKENS"] = "r8_trial_k1"

    try:
        with patch.dict(os.environ, clean_env, clear=True):
            key_pool.sync_keys()
            key_pool.reset_key_states()

            r_login = trial_client.post("/api/auth/login", json={"username": username, "password": code})
            assert r_login.status_code == 200
            assert r_login.json()["user"]["is_trial"] is True
            assert r_login.json()["user"]["credits"] == 1

            files_1 = [("files", ("p1.png", SELFIE_BYTES, "image/png"))]

            # Trial account MUST be blocked from Calidad Alta (403)
            r_alta = trial_client.post(
                "/api/generate",
                files=files_1,
                data={"theme_id": "hoja-familiar-estudio", "quality_tier": "alta"},
            )
            assert r_alta.status_code == 403

            used_qualities = []

            def fake_run(self, model_id, input):
                used_qualities.append(input["quality"])
                return [FakeFileOutput()]

            with patch.object(replicate.Client, "run", fake_run):
                # 1st image in Calidad Normal succeeds -> watermarked & non-downloadable for trial user
                r_ok = trial_client.post(
                    "/api/generate",
                    files=files_1,
                    data={"theme_id": "hoja-familiar-estudio", "quality_tier": "normal"},
                )
                assert r_ok.status_code == 200, r_ok.text
                d_ok = r_ok.json()
                assert d_ok["credits"] == 0
                assert used_qualities[-1] == "low"
                trial_photo = d_ok["photo"]
                trial_photo_id = trial_photo["id"]
                assert trial_photo["is_watermarked"] is True
                assert trial_photo["downloadable"] is False
                assert trial_photo["download_url"] is None

                # Trial user receives watermarked JPEG preview, NOT clean PNG, and download is strictly 403
                r_wm = trial_client.get(f"/api/photos/{trial_photo_id}/file")
                assert r_wm.status_code == 200
                assert r_wm.headers["content-type"].startswith("image/jpeg")
                assert r_wm.content != FAKE_COLLAGE_BYTES
                assert trial_client.get(f"/api/photos/{trial_photo_id}/download").status_code == 403

                # Admin still has full access to clean original PNG and download
                r_adm_file = admin.get(f"/api/photos/{trial_photo_id}/file")
                assert r_adm_file.status_code == 200 and r_adm_file.headers["content-type"].startswith("image/png")
                assert admin.get(f"/api/photos/{trial_photo_id}/download").status_code == 200

                # 2nd image MUST be rejected (only 1 photo allowed)
                r_second = trial_client.post(
                    "/api/generate",
                    files=files_1,
                    data={"theme_id": "hoja-familiar-estudio", "quality_tier": "normal"},
                )
                assert r_second.status_code == 402

                # Admin upgrades trial user to full account + 5 credits -> now Alta works & photo is clean/downloadable
                assert admin.patch(f"/api/admin/users/{tid}/trial", json={"is_trial": False}).status_code == 200
                assert admin.patch(f"/api/admin/users/{tid}/credits", json={"delta": 5}).status_code == 200
                r_alta_ok = trial_client.post(
                    "/api/generate",
                    files=files_1,
                    data={"theme_id": "hollywood-bn", "quality_tier": "alta"},
                )
                assert r_alta_ok.status_code == 200
                assert used_qualities[-1] == "medium"
                paid_photo = r_alta_ok.json()["photo"]
                assert paid_photo["is_watermarked"] is False
                assert paid_photo["downloadable"] is True
                assert trial_client.get(f"/api/photos/{paid_photo['id']}/download").status_code == 200

                # Verify no prices leaked in index.html / app.js / admin.js
                for asset_path in ("static/index.html", "static/app.js", "static/admin.js"):
                    txt = Path(asset_path).read_text(encoding="utf-8").lower()
                    assert "12.90" not in txt and "12,90" not in txt and "s/ " not in txt

                # Verify re-running init_db() preserves existing users & photos (Render deploy safety)
                from database import init_db, get_user_by_id
                init_db()
                persisted = get_user_by_id(tid)
                assert persisted is not None and persisted["username"] == username and persisted["photo_count"] == 2
    finally:
        admin.delete(f"/api/admin/users/{tid}")
        dash_after = admin.get("/api/admin/dashboard").json()
        for err in dash_after.get("error_reports", []):
            admin.patch(f"/api/admin/errors/{err['id']}", json={"resolved": True})
        admin.delete("/api/admin/errors/resolved")
