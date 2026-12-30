"""Der Mund — die sprechende Stimme ist eine Wahl, kein Pin.

The thinking voice got ``daily.stimme()``: owner override, then the
configured preference, then discovery — and every proposed voice may be
chosen, none is hardwired. The speaking voice now gets the same law.

One writer of the character → voice mapping (jarvis speaks kokoro's
``am_adam``, bianca and urasil_light speak espeak's German voice — the
mapping measured on the owner host), one chooser with an honest fallback
order, one honest ``None`` when nobody can speak. A door that must guess
which mouth is speaking is a door that hides the choice; the multiverse
rule says the choice is named beside the sound.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from openjarvis.core.registry import TTSRegistry
from openjarvis.speech.tts import TTSResult

# Character → preferred (engine, voice_id). One writer; the door and the
# map read this table instead of restating it.
MUND_STIMMEN: dict[str, tuple[str, str]] = {
    "jarvis": ("kokoro", "am_adam"),
    "bianca": ("espeak", "de"),
    "urasil_light": ("espeak", "de"),
}

DEFAULT_STIMME: tuple[str, str] = ("espeak", "de")

_INSTANZEN: dict[str, Any] = {}


def stimme_fuer_charakter(character: Optional[str]) -> tuple[str, str]:
    """The character's voice — unknown characters speak the default, named."""
    char = (character or "bianca").strip().lower() or "bianca"
    return MUND_STIMMEN.get(char, DEFAULT_STIMME)


def _instanz(key: str):
    """Instantiate a registered backend once; None if it cannot live here.

    Kokoro imports heavy optional packages lazily and espeak needs only a
    binary — either way, a constructor that explodes just means this mouth
    is not available on this host, which is a measurement, not a crash.
    """
    if key in _INSTANZEN:
        return _INSTANZEN[key]
    try:
        inst = TTSRegistry.create(key)
    except Exception:
        inst = None
    _INSTANZEN[key] = inst
    return inst


def mund(text: str, *, character: Optional[str] = None,
         voice: Optional[str] = None,
         speed: float = 1.0) -> Optional[TTSResult]:
    """Speak ``text`` through the chosen mouth; None when nobody can speak.

    Order: ``BIANCA_TTS_ENGINE`` (the owner's hand wins, like
    ``BIANCA_VOICE_ENGINE`` for the thinking voice) → the character's
    preferred voice (if healthy) → every other registered backend in
    discovery order. A backend that answers but fails mid-synthesis is
    skipped, not raised — the next mouth speaks.
    """
    text = (text or "").strip()
    if not text:
        return None
    bevorzugt = stimme_fuer_charakter(character)
    erzwungen = os.environ.get("BIANCA_TTS_ENGINE", "").strip()
    reihenfolge: list[str] = []
    if erzwungen:
        reihenfolge.append(erzwungen)
    reihenfolge.append(bevorzugt[0])
    for key in TTSRegistry.keys():
        if key not in reihenfolge:
            reihenfolge.append(key)
    for key in reihenfolge:
        inst = _instanz(key)
        if inst is None or not inst.health():
            continue
        try:
            return inst.synthesize(
                text, voice_id=voice or bevorzugt[1],
                speed=speed, output_format="wav")
        except Exception:
            continue
    return None


def mund_status() -> dict:
    """The measured mouth map — the choice, not the pin.

    Same shape as the multiverse map's ``stimme`` section: the chooser
    chain, the owner override (or None), the character table, and every
    registered backend with its measured health.
    """
    erzwungen = os.environ.get("BIANCA_TTS_ENGINE", "").strip() or None
    verfuegbar = []
    for key in TTSRegistry.keys():
        inst = _instanz(key)
        verfuegbar.append({"engine": key, "gesund": bool(inst and inst.health())})
    return {
        "waehler": "BIANCA_TTS_ENGINE -> charakter -> discovery",
        "erzwungen": erzwungen,
        "charaktere": {name: list(stimme)
                       for name, stimme in MUND_STIMMEN.items()},
        "verfuegbar": verfuegbar,
    }
