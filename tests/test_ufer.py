"""ufer — the shore between Bianca and the FARB-OS world.

Hermetic tests only: no sibling world is required to run them, because a
shore without a world must still behave like a shore (empty sky, named
deflection, 410 before the first breath). The one expensive door —
``POST /v1/ufer/atme`` — is proven to *refuse honestly* without a world;
actually breathing is a manual probe on a host that has the sibling clone.
"""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openjarvis.sovereign import ufer


@pytest.fixture(autouse=True)
def _ruhige_umwelt(monkeypatch, tmp_path):
    """No accidental world, no accidental ground: every test states its own.

    ``BIANCA_FARB_WORLD`` points at a directory without ``engine.py`` on
    purpose — this repo *ships* ``external/ALF/Colorverse``, so the default
    shore carries a world and 'without a world' must be declared, not hoped
    for.
    """
    monkeypatch.setenv("BIANCA_FARB_WORLD", "/nirgendwo/ufer-ohne-welt")
    monkeypatch.delenv("BIANCA_FARB_BODEN", raising=False)
    monkeypatch.delenv("BIANCA_ALF_ROOT", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))  # garden_dir lives under HOME


def test_farb_world_dir_env_without_engine_is_none(monkeypatch, tmp_path):
    # A directory that does not carry engine.py is not a world, even when
    # the env names it — the fix message stays true only if the check does.
    monkeypatch.setenv("BIANCA_FARB_WORLD", str(tmp_path))
    assert ufer.farb_world_dir() is None


def test_farb_world_dir_env_with_engine(monkeypatch, tmp_path):
    (tmp_path / "engine.py").write_text("# a world\n", encoding="utf-8")
    monkeypatch.setenv("BIANCA_FARB_WORLD", str(tmp_path))
    assert ufer.farb_world_dir() == tmp_path


def test_himmel_without_ground_is_an_empty_sky():
    bild = ufer.himmel()
    assert bild["eintraege"] == []
    assert bild["urspruenge"] == 0
    assert bild["bestaetigt"] == 0


def test_himmel_reads_the_shared_ground(monkeypatch, tmp_path):
    boden = tmp_path / "stick"
    boden.mkdir()
    gut = {
        "id": "abc123", "stimmen": 2, "welten": ["aaaa1111", "bbbb2222"],
        "genesis": {"hue": 210.5, "fraktal": 4},
        "geschichte": {"stufe": 3, "braeuche": 7},
    }
    # one unreadable line drifts away, exactly like on Abraxos' ground
    (boden / "huellen_archiv.jsonl").write_text(
        json.dumps(gut) + "\n{kaputt\n", encoding="utf-8")
    bild = ufer.himmel(boden=str(boden))
    assert bild["urspruenge"] == 1
    assert bild["bestaetigt"] == 1          # stimmen >= konsens 2
    assert bild["eintraege"][0]["id"] == "abc123"
    assert bild["eintraege"][0]["hue"] == 210.5
    assert bild["eintraege"][0]["braeuche"] == 7


def test_himmel_unbestaetigt_counts_true(monkeypatch, tmp_path):
    boden = tmp_path / "stick"
    boden.mkdir()
    (boden / "huellen_archiv.jsonl").write_text(
        json.dumps({"id": "x", "stimmen": 1, "genesis": {"hue": 1.0},
                    "geschichte": {}}) + "\n", encoding="utf-8")
    bild = ufer.himmel(boden=str(boden))
    assert bild["urspruenge"] == 1
    assert bild["bestaetigt"] == 0
    assert bild["eintraege"][0]["bestaetigt"] is False


def test_ufer_door_never_raises_without_a_world(client):
    r = client.get("/v1/ufer")
    assert r.status_code == 200
    body = r.json()
    assert body["welt"] is None
    assert "BIANCA_FARB_WORLD" in body["why"]
    assert body["eintraege"] == []


def test_ufer_klang_is_410_before_the_first_breath(client):
    # excluded and missing look identical: 410 — the hub door's rule
    r = client.get("/v1/ufer/klang")
    assert r.status_code == 410


def test_ufer_atme_refuses_honestly_without_a_world(client):
    # 503 carrying the fix, not a traceback — the hub door's shape
    r = client.post("/v1/ufer/atme", json={"schritte": 5})
    assert r.status_code == 503
    assert "BIANCA_FARB_WORLD" in r.json()["detail"]


def test_atme_raises_runtime_error_without_a_world():
    with pytest.raises(RuntimeError) as weh:
        ufer.atme(schritte=1, klang=False)
    assert "BIANCA_FARB_WORLD" in str(weh.value)


# ---------------------------------------------------------------------------
#  API doors — one app per module, like test_sovereign's pattern
# ---------------------------------------------------------------------------

@pytest.fixture()
def client(tmp_path):
    from fastapi.testclient import TestClient
    from openjarvis.sovereign.api import create_app
    return TestClient(create_app(ledger_dir=str(tmp_path / "ledger")))
