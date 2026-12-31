"""mund — the speaking voice is a choice, not a pin.

Hermetic: every backend in these probes is faked at the seam
(``TTSRegistry.register_value`` with a factory class), so no test needs
espeak-ng or kokoro installed. What is proven is the chooser — owner
override, the character's voice, then discovery — the honest ``None``,
and the door's 503 that carries the chain instead of hiding it.
"""

import pytest

from openjarvis.sovereign import mund
from openjarvis.speech.tts import TTSResult


def _mund_klasse(kennung: str, gesund: bool = True):
    """Build a fake mouth class that signs its audio and records the voice."""

    class _FalscherMund:
        def health(self):
            return gesund

        def synthesize(self, text, *, voice_id="", speed=1.0, output_format="mp3"):
            return TTSResult(
                audio=f"KLANG:{kennung}:".encode("utf-8") + text.encode("utf-8"),
                format="wav",
                voice_id=voice_id,
                sample_rate=22050,
            )

        def available_voices(self):
            return ["de"]

    return _FalscherMund


def _sag_an(key: str, gesund: bool = True):
    """Register a fake mouth under a unique key; the registry is shared."""
    from openjarvis.core.registry import TTSRegistry

    mund._INSTANZEN.pop(key, None)
    TTSRegistry.register_value(key, _mund_klasse(key, gesund=gesund))
    return key


@pytest.fixture(autouse=True)
def _stiller_mund(monkeypatch):
    monkeypatch.delenv("BIANCA_TTS_ENGINE", raising=False)
    mund._INSTANZEN.clear()  # no stale mouth from a previous probe


def test_charakter_tabelle_ist_ein_schreiber():
    # jarvis speaks kokoro's am_adam; bianca and urasil speak espeak's
    # German voice; unknown characters get the default, named — never a
    # silent guess.
    assert mund.stimme_fuer_charakter("jarvis") == ("kokoro", "am_adam")
    assert mund.stimme_fuer_charakter("bianca") == ("espeak", "de")
    assert mund.stimme_fuer_charakter("urasil_light") == ("espeak", "de")
    assert mund.stimme_fuer_charakter("wer_auch_immer") == mund.DEFAULT_STIMME
    assert mund.stimme_fuer_charakter(None) == mund.DEFAULT_STIMME


def test_owner_hand_gewinnt_immer(monkeypatch):
    bevorzugt = _sag_an("mund_test_a")
    hand = _sag_an("mund_test_b")
    monkeypatch.setenv("BIANCA_TTS_ENGINE", hand)
    resultat = mund.mund("hallo", character="bianca")
    assert resultat is not None
    # the owner's hand picked the mouth, even though the character's
    # preferred voice is healthy and registered first
    assert resultat.audio.startswith(f"KLANG:{hand}:".encode("utf-8"))
    mund._INSTANZEN.pop(bevorzugt, None)
    mund._INSTANZEN.pop(hand, None)


def test_charakter_stimme_wird_vor_discovery_gefragt(monkeypatch):
    andere = _sag_an("mund_test_zuerst")  # registered first, wrong character
    bevorzugt = _sag_an("mund_test_bianca")
    monkeypatch.setattr(mund, "stimme_fuer_charakter", lambda c: (bevorzugt, "de"))
    resultat = mund.mund("guten tag", character="bianca")
    assert resultat is not None
    assert resultat.audio.startswith(f"KLANG:{bevorzugt}:".encode("utf-8"))
    assert resultat.voice_id == "de"  # the character's mapping, not a generic voice
    mund._INSTANZEN.pop(andere, None)
    mund._INSTANZEN.pop(bevorzugt, None)


def test_ungesunde_stimme_faellt_weiter(monkeypatch):
    krank = _sag_an("mund_test_krank", gesund=False)
    gesund = _sag_an("mund_test_gesund")
    monkeypatch.setattr(mund, "stimme_fuer_charakter", lambda c: (krank, "de"))
    resultat = mund.mund("weiter", character="bianca")
    assert resultat is not None
    # the sick mouth is skipped, the healthy one speaks — and the choice
    # is visible in the sound, not hidden in a crash
    assert resultat.audio.startswith(f"KLANG:{gesund}:".encode("utf-8"))
    mund._INSTANZEN.pop(krank, None)
    mund._INSTANZEN.pop(gesund, None)


def test_leerer_text_ist_ehrliches_none():
    assert mund.mund("") is None
    assert mund.mund("   ") is None


def test_espeak_backend_degradiert_ehrlich(monkeypatch):
    from openjarvis.speech.espeak_tts import EspeakTTSBackend

    backend = EspeakTTSBackend()
    monkeypatch.setattr("openjarvis.speech.espeak_tts.shutil.which", lambda _: None)
    assert backend.health() is False
    with pytest.raises(RuntimeError) as weh:
        backend.synthesize("probe")
    # the deflection names the fix
    assert "espeak-ng" in str(weh.value)


def test_tuer_spricht_wav(monkeypatch):
    from fastapi.testclient import TestClient

    from openjarvis.sovereign.api import create_app

    client = TestClient(create_app(ledger_dir="/tmp/mund_tuer_ledger"))
    fake = TTSResult(audio=b"WAV:probe", format="wav", voice_id="de")
    monkeypatch.setattr(mund, "mund", lambda text, **kw: fake)
    r = client.post("/v1/tts", json={"text": "probe", "character": "bianca"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/wav"
    assert r.content == b"WAV:probe"


def test_tuer_503_traegt_die_wahlkette(monkeypatch):
    from fastapi.testclient import TestClient

    from openjarvis.sovereign.api import create_app

    client = TestClient(create_app(ledger_dir="/tmp/mund_tuer_ledger"))
    monkeypatch.setattr(mund, "mund", lambda text, **kw: None)
    r = client.post("/v1/tts", json={"text": "probe"})
    assert r.status_code == 503
    detail = r.json()["detail"]
    assert detail["error"] == "no healthy speech backend"
    assert "BIANCA_TTS_ENGINE" in detail["waehler"]
    assert isinstance(detail["verfuegbar"], list)
