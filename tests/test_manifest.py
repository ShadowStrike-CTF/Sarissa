# Sarissa — manifest export (GET /api/manifest, read-only).
# © 2026 ShadowStrike. All rights reserved.
# Aut Viam Inveniam Aut Faciam

import hashlib
import json
import re

import pytest
from fastapi.testclient import TestClient

from sarissa.api import challenges
from sarissa.main import create_app

ITEM_KEYS = {"id", "name", "status", "category", "points", "solved_at"}


@pytest.fixture
def bare_client(tmp_path):
    """App as launched: no session open until the picker creates or restores one."""
    with TestClient(create_app(sessions_dir=tmp_path)) as c:
        yield c


@pytest.fixture
def client(bare_client):
    assert bare_client.post("/api/session", json={"name": "comp"}).status_code == 201
    return bare_client


def add(client, name="chal", category="", points=0, notes=""):
    r = client.post(
        "/api/challenges", json={"name": name, "category": category, "points": points, "notes": notes}
    )
    assert r.status_code == 201
    return r.json()["id"]


def manifest(client):
    r = client.get("/api/manifest")
    assert r.status_code == 200
    return r.json()


def expected_hash(items):
    canonical = json.dumps(sorted(items, key=lambda c: c["id"]), sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode()).hexdigest()


def test_manifest_schema(client):
    cid = add(client, "alpha")
    m = manifest(client)
    assert set(m) == {"challenges", "total", "manifest_hash"}
    assert isinstance(m["challenges"], list)
    assert isinstance(m["total"], int) and not isinstance(m["total"], bool)
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", m["manifest_hash"])
    (item,) = m["challenges"]
    assert item == {
        "id": cid, "name": "alpha", "status": "unsolved", "category": "", "points": 0, "solved_at": None
    }


def test_manifest_hash_deterministic(client):
    add(client, "alpha")
    add(client, "beta")
    first, second = manifest(client), manifest(client)
    assert first == second
    assert first["manifest_hash"] == expected_hash(first["challenges"])


def test_manifest_hash_sensitive(client):
    cid = add(client, "alpha")
    add(client, "beta")
    before = manifest(client)["manifest_hash"]
    assert client.post(f"/api/challenges/{cid}/status", json={"status": "in_progress"}).status_code == 200
    after_status = manifest(client)
    assert after_status["manifest_hash"] != before
    assert after_status["manifest_hash"] == expected_hash(after_status["challenges"])
    assert client.patch(f"/api/challenges/{cid}", json={"name": "alpha2"}).status_code == 200
    assert manifest(client)["manifest_hash"] != after_status["manifest_hash"]


def test_manifest_empty_session(client):
    assert manifest(client) == {
        "challenges": [],
        "total": 0,
        "manifest_hash": "sha256:" + hashlib.sha256(b"[]").hexdigest(),
    }


def test_manifest_total_matches_len(client):
    for name in ("a", "b", "c"):
        add(client, name)
    m = manifest(client)
    assert m["total"] == len(m["challenges"]) == 3


def test_manifest_sorted_by_id_and_no_extra_fields(client):
    for name in ("one", "two", "three", "four"):
        add(client, name, category="Forensics", points=100, notes="secret note")
    m = manifest(client)
    ids = [c["id"] for c in m["challenges"]]
    assert ids == sorted(ids)
    assert all(set(c) == ITEM_KEYS for c in m["challenges"])
    body = json.dumps(m)
    for leaked in ("secret note", "notes", "flag", "challenge_time", "created_at"):
        assert leaked not in body


def test_manifest_409_no_session(bare_client):
    assert bare_client.get("/api/manifest").status_code == 409


def test_manifest_copies_category_and_points(client):
    add(client, "alpha", category="Forensics", points=100)
    (item,) = manifest(client)["challenges"]
    assert item["category"] == "Forensics"
    assert item["points"] == 100


def test_manifest_solved_at_is_null_until_solved(client, monkeypatch):
    monkeypatch.setattr(challenges, "utc_now", lambda: "2026-12-26T02:00:00Z")
    cid = add(client, "alpha")
    for status, solved_at in (("in_progress", None), ("solved", "2026-12-26T02:00:00Z")):
        assert client.post(f"/api/challenges/{cid}/status", json={"status": status}).status_code == 200
        (item,) = manifest(client)["challenges"]
        assert (item["status"], item["solved_at"]) == (status, solved_at)


EXAMPLE = {
    "id": "a1b2c3d4e5f6", "name": "Café disk image", "status": "solved",
    "category": "Forensics", "points": 100, "solved_at": "2026-12-26T02:00:00Z",
}


def test_manifest_hash_worked_example():
    """A fixed value, so a change to the hash recipe cannot pass unnoticed."""
    expected = "sha256:d7d203604b96762b0e5dd4573cef5fa518d477dea79519d314d9ef968941afee"
    assert challenges.compute_manifest([EXAMPLE])["manifest_hash"] == expected


@pytest.mark.parametrize(
    "change", [{"category": "Crypto"}, {"points": 50}, {"solved_at": "2026-12-26T03:00:00Z"}]
)
def test_manifest_hash_covers_new_fields(change):
    before = challenges.compute_manifest([EXAMPLE])["manifest_hash"]
    assert challenges.compute_manifest([{**EXAMPLE, **change}])["manifest_hash"] != before


def test_manifest_is_read_only(client, tmp_path):
    cid = add(client, "alpha", category="Forensics", points=100)
    assert client.post(f"/api/challenges/{cid}/timer/start").status_code == 200
    saved = tmp_path / "comp.json"
    before = saved.read_bytes()
    manifest(client)
    assert saved.read_bytes() == before
