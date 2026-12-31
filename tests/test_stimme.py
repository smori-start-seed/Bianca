"""stimme — Jarvis' voice is a choice, not a pin.

Hermetic: every probe is faked at the seam (``daily.get_engine`` /
``daily.discover_engines``), so no test needs a running engine. What is
proven is the order — owner override, configured default, then every
registered healthy engine — and that colibri is among the proposed voices.
"""

import pytest

import openjarvis.engine as engine_mod  # noqa: F401 - laedt die Engine-Registry (alle Stimmen)
import openjarvis.sovereign.daily as daily


class _GesundeEngine:
    def __init__(self, kann=True):
        self._kann = kann

    def can_serve(self, model):
        return self._kann


@pytest.fixture(autouse=True)
def _ruhige_stimme(monkeypatch):
    monkeypatch.delenv("BIANCA_VOICE_ENGINE", raising=False)


def test_colibri_ist_eine_vorgeschlagene_stimme():
    import importlib
    import sys

    import openjarvis.engine as engine_pkg
    from openjarvis.core.registry import EngineRegistry

    # conftest wippt die Registry je Test - alle Stimmen werden neu angesagt
    for _name in [n for n in sys.modules if n.startswith("openjarvis.engine.")]:
        importlib.reload(sys.modules[_name])
    importlib.reload(engine_pkg)
    assert EngineRegistry.contains("colibri"), (
        "colibri laeuft lokal auf dem Owner-Host - sie muss unter den "
        "Stimmen sein, die Jarvis vorschlagen kann"
    )
    assert EngineRegistry.contains("ollama")


def test_owner_override_gewinnt_immer(monkeypatch):
    aufgerufen = {}

    def _fake_get_engine(config, key=None, model=None):
        aufgerufen["key"] = key
        return None if key == "default" else ("colibri", _GesundeEngine())

    monkeypatch.setattr(engine_mod, "get_engine", _fake_get_engine)
    monkeypatch.setattr(engine_mod, "discover_engines", lambda config: [])
    monkeypatch.setenv("BIANCA_VOICE_ENGINE", "colibri")
    assert daily.stimme(model="glm-5.2-colibri")[0] == "colibri"
    assert aufgerufen["key"] == "colibri"


def test_default_wird_vor_discovery_gefragt(monkeypatch):
    reihenfolge = []

    def _fake_get_engine(config, key=None, model=None):
        reihenfolge.append(key)
        if key is None:
            return ("ollama", _GesundeEngine())
        return None

    monkeypatch.setattr(engine_mod, "get_engine", _fake_get_engine)
    monkeypatch.setattr(
        engine_mod,
        "discover_engines",
        lambda config: (
            reihenfolge.append("discovery") or [("lmstudio", _GesundeEngine())]
        ),
    )
    assert daily.stimme()[0] == "ollama"
    assert "discovery" not in reihenfolge  # nicht erst gefragt, wenn default antwortet


def test_discovery_entscheidet_wenn_default_stumm_ist(monkeypatch):
    monkeypatch.setattr(
        engine_mod, "get_engine", lambda config, key=None, model=None: None
    )
    monkeypatch.setattr(
        engine_mod,
        "discover_engines",
        lambda config: [("colibri", _GesundeEngine()), ("lmstudio", _GesundeEngine())],
    )
    assert daily.stimme()[0] == "colibri"


def test_modell_passung_wird_bevorzugt(monkeypatch):
    monkeypatch.setattr(
        engine_mod, "get_engine", lambda config, key=None, model=None: None
    )
    # colibri ist gesund, kann das Modell aber nicht; lmstudio kann es
    monkeypatch.setattr(
        engine_mod,
        "discover_engines",
        lambda config: [
            ("colibri", _GesundeEngine(kann=False)),
            ("lmstudio", _GesundeEngine(kann=True)),
        ],
    )
    assert daily.stimme(model="qwen3.5:9b")[0] == "lmstudio"


def test_niemand_gesund_ist_ehrliches_none(monkeypatch):
    monkeypatch.setattr(
        engine_mod, "get_engine", lambda config, key=None, model=None: None
    )
    monkeypatch.setattr(engine_mod, "discover_engines", lambda config: [])
    assert daily.stimme() is None
