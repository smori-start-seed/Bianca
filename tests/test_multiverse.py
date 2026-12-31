"""multiverse — the live map, proven against the real bundle.

These tests run against the worlds this repository actually ships
(``external/ALF/...``), because a map that is only proven against mocks is a
claim, not a map. Jarvis' voice is measured but never required: the map must
stay green on a host where no inference engine runs.
"""

import json
import sys
from pathlib import Path

import pytest

import openjarvis.sovereign.multiverse as multiverse


@pytest.fixture()
def karte():
    return multiverse.karte()


def test_map_names_all_four_worlds(karte):
    namen = [w["welt"] for w in karte["welten"]]
    assert namen == ["Urasil_light", "ALF", "Colorverse", "Jarvis"]
    assert karte["gesamt"] == 4


def test_map_never_raises_and_counts_honestly(karte):
    assert karte["lebendig"] <= karte["gesamt"]
    # what is missing is named, not hidden
    assert karte["was_fehlt"] == [
        w["welt"] for w in karte["welten"] if not w.get("gemessen")
    ]


def test_urasil_cycle_is_measured_not_shaped(karte):
    urasil = next(w for w in karte["welten"] if w["welt"] == "Urasil_light")
    assert urasil["gemessen"] is True
    z = urasil["zyklus"]
    for k in ("sonne", "mond", "tag"):
        assert isinstance(z[k], int), f"{k} muss eine Zahl sein, nicht {z[k]!r}"


def test_urasil_pipeline_is_runnable_in_the_bundle(karte):
    # the healed proof: core imports, runtime exists, identity data present
    urasil = next(w for w in karte["welten"] if w["welt"] == "Urasil_light")
    assert urasil["zyklus_lauffaehig"] is True
    assert urasil["identity"] is True


def test_alf_gold_and_oracle_measured(karte):
    alf = next(w for w in karte["welten"] if w["welt"] == "ALF")
    assert alf["gemessen"] is True
    assert alf["gold_geladen"] is True
    assert alf["oracle"]["advisory"] is True and alf["oracle"]["binding"] is False


def test_colorverse_kernel_and_sky_measured(karte):
    cv = next(w for w in karte["welten"] if w["welt"] == "Colorverse")
    assert cv["gemessen"] is True
    assert set(cv["himmel"]) == {"urspruenge", "bestaetigt", "konsens"}


def test_jarvis_voice_is_measured_even_when_silent(karte):
    # a silent voice is a measurement, not a failure of the map; the map
    # measures the shared selector (BIANCA_VOICE_ENGINE -> default -> discovery),
    # not the old ollama pin
    j = next(w for w in karte["welten"] if w["welt"] == "Jarvis")
    assert j["gemessen"] is True
    assert j["stimme"]["waehler"] == "BIANCA_VOICE_ENGINE -> default -> discovery"
    assert j["stimme"]["verfuegbar"] in (True, False)
    if j["stimme"]["verfuegbar"]:
        assert "engine" in j["stimme"]


def test_multiverse_door_serves_the_map():
    import tempfile

    from fastapi.testclient import TestClient

    from openjarvis.sovereign.api import create_app

    client = TestClient(create_app(ledger_dir=str(Path(tempfile.mkdtemp()))))
    r = client.get("/v1/multiverse")
    assert r.status_code == 200
    body = r.json()
    assert body["gesamt"] == 4


def test_urasil_pipeline_actually_ticks(tmp_path):
    """The full proof: run the bundled pipeline, the cycle must advance.

    No LLM is needed — Urasil's deterministic fallback carries the run
    (measured: 'Ollama nicht verfügbar → Nutze Fallback').
    """
    urasil_root = multiverse.default_alf_root() / "Urasil_light"
    identity = urasil_root / "data" / "identity.json"
    vorher = json.loads(identity.read_text(encoding="utf-8"))
    z_vorher = vorher.get("zyklus", {})

    import subprocess

    ergebnis = subprocess.run(
        [sys.executable, "-m", "runtime.main"],
        cwd=str(urasil_root),
        input="ein wort fuer den zyklus\n",
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert ergebnis.returncode == 0, ergebnis.stderr[-400:]

    nachher = json.loads(identity.read_text(encoding="utf-8"))
    z_nachher = nachher.get("zyklus", {})
    advanced = any(
        z_nachher.get(k, 0) > z_vorher.get(k, 0) for k in ("sonne", "mond", "tag")
    )
    assert advanced, f"Zyklus tickte nicht: {z_vorher} -> {z_nachher}"
