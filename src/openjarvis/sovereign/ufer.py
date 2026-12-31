"""ufer — the shore where Bianca's world meets the FARB-OS world.

Ported from Abraxos' ``Uebergang.py`` (stage 4: the interface to the
conventional OS) and reshaped to Bianca's house rules:

* **Borrowed, never copied.** The colour world lives in a sibling clone
  (``external/Colorverse``, ``external/ALF/Colorverse`` or ``BIANCA_FARB_WORLD``)
  — exactly the chain :func:`garden.colorverse_dir` already speaks. This module
  reuses that finder and adds one candidate; it does not invent a second one.
* **Reading is sensing, gateless.** The sky (``huellen_archiv.jsonl``, layer 10)
  is read like Abraxos reads it: JSONL, unparseable lines drift away, several
  worlds sharing one ground share one sky.
* **Breathing is explicit.** Building and stepping a world costs real CPU
  (~39 ms/step measured on the garden's kernel), so ``atme`` is never triggered
  by a page view — only by an explicit call, the same rule ``/v1/garden/start``
  obeys.
* **Never blocks.** A missing world is a deflection that names the fix
  (``BIANCA_FARB_WORLD``), not a traceback. Only ``atme`` raises, and only
  when the world it was explicitly pointed at is not there.

Everything here is stdlib-only and read-only against the sibling world; the
only file this module writes is the KlangHarmonie WAV inside Bianca's own
garden directory.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

#: Where the last KlangHarmonie lands (relative to ``garden.garden_dir()``).
KLANG_REL = "ufer/klang.wav"

#: Colour-hull lines shown per breath. The rest "atmen im Hintergrund".
HUELLE_LIMIT = 24


# ---------------------------------------------------------------------------
#  where the colour world lives — borrowed, never copied
# ---------------------------------------------------------------------------


def farb_world_dir() -> Path | None:
    """The sibling FARB-OS world, or ``None`` — never raises.

    ``BIANCA_FARB_WORLD`` overrides everything (the ``BIANCA_ALF_ROOT``
    pattern). Without it the garden's finder speaks first, then a direct
    sibling of the external/ tree; the directory only counts when it actually
    carries ``engine.py``.
    """
    if raw := os.environ.get("BIANCA_FARB_WORLD"):
        ort = Path(raw)
        return ort if (ort / "engine.py").exists() else None
    try:
        from openjarvis.sovereign.garden import colorverse_dir

        ort = colorverse_dir()
    except Exception:
        ort = Path(__file__).resolve().parents[3] / "external" / "Colorverse"
    if (ort / "engine.py").exists():
        return ort
    return None


def deflection() -> dict:
    """What the API says when the shore has no world: the fix, named."""
    return {
        "world": None,
        "why": (
            "die Farbsprache fehlt — Colorverse neben Bianca legen "
            "(external/Colorverse) oder BIANCA_FARB_WORLD setzen"
        ),
    }


def _lade_welt(ort: Path, datei: str, key: str):
    """Import ``<ort>/<datei>.py`` under the namespaced ``key``.

    ``key`` and ``datei`` are separate on purpose: the world's own modules
    (``config``, ``Terminal``, ``Klang``) must never collide with this
    package's namespace in ``sys.modules``.
    """
    spec = importlib.util.spec_from_file_location(key, ort / f"{datei}.py")
    modul = importlib.util.module_from_spec(spec)
    sys.modules[key] = modul
    spec.loader.exec_module(modul)
    return modul


# ---------------------------------------------------------------------------
#  the sky from the shared ground (sensing, gateless)
# ---------------------------------------------------------------------------


def himmel(boden: str | None = None) -> dict:
    """Read the hull sky (``huellen_archiv.jsonl``) from the shared ground.

    The ground is a mounted stick, a network drive or the world directory
    itself — the ``boden`` argument or ``BIANCA_FARB_BODEN`` names it.
    Unparseable lines drift away, like in Abraxos. Missing ground degrades to
    an empty sky, never to an error.
    """
    ort = farb_world_dir()
    basis = boden or os.environ.get("BIANCA_FARB_BODEN") or (str(ort) if ort else None)
    datei = Path(basis) / "huellen_archiv.jsonl" if basis else None

    konsens = 2
    eintraege: list[dict] = []
    if datei and datei.exists():
        try:
            with open(datei, "r", encoding="utf-8") as f:
                for zeile in f:
                    try:
                        eintraege.append(json.loads(zeile))
                    except ValueError:
                        continue  # verweht
        except OSError:
            pass
        if ort is not None:
            try:
                wconf = _lade_welt(ort, "config", "ufer_welt_config")
                konsens = int(getattr(wconf, "ARCHIV_KONSENS", 2))
            except Exception:
                pass

    bestaetigt = sum(1 for e in eintraege if e.get("stimmen", 0) >= konsens)
    return {
        "boden": str(datei) if datei else None,
        "konsens": konsens,
        "urspruenge": len(eintraege),
        "bestaetigt": bestaetigt,
        "eintraege": [
            {
                "id": e.get("id", "?"),
                "hue": e.get("genesis", {}).get("hue", 0.0),
                "fraktal": e.get("genesis", {}).get("fraktal"),
                "stufe": e.get("geschichte", {}).get("stufe"),
                "braeuche": e.get("geschichte", {}).get("braeuche"),
                "stimmen": e.get("stimmen", 0),
                "welten": e.get("welten", []),
                "bestaetigt": e.get("stimmen", 0) >= konsens,
            }
            for e in eintraege
        ],
    }


# ---------------------------------------------------------------------------
#  the hulls in colour — the KlangHarmonie made visible
# ---------------------------------------------------------------------------


def _huelle_zeile(h, genesis) -> dict:
    """One hull as colour: structured + ANSI, via the world's Terminal."""
    r, g, b = 0, 0, 0
    ansi = ""
    try:
        term = _lade_welt(farb_world_dir(), "Terminal", "ufer_welt_terminal")
        r, g, b = term._rgb(genesis.get("hue", 0), 0.85, 0.75)
        tiefe = "".join(term._block(r, g, b) for _ in range(genesis.get("fraktal", 1)))
        ansi = tiefe
    except Exception:
        ansi = ""
    name = h._name() if hasattr(h, "_name") else "?"
    return {
        "name": name,
        "hue": genesis.get("hue", 0.0),
        "fraktal": genesis.get("fraktal"),
        "stufe": getattr(h, "stufe", 0),
        "braeuche": getattr(h, "braeuche", 0),
        "rgb": [r, g, b],
        "ansi": ansi,
    }


def huelle_zeigen(engine, limit: int = HUELLE_LIMIT) -> list[dict]:
    """One colour per hull, as they grew on the fractals — ANSI + structured."""
    schalen = []
    for c in engine.cluster:
        h = getattr(c, "huelle", None)
        g = getattr(h, "genesis", None) if h else None
        if not g:
            continue
        schalen.append(_huelle_zeile(h, g))
    return schalen[:limit]


# ---------------------------------------------------------------------------
#  breathe together — the first shared run is the test
# ---------------------------------------------------------------------------


def atme(schritte: int = 60, boden: str | None = None, klang: bool = True) -> dict:
    """Build the world, let it breathe, colour the hulls, sound the chord.

    **Explicit by design** — like ``/v1/garden/start``, never a page view's
    side effect. Imports the sibling world lazily; raises ``RuntimeError``
    naming the fix when no world is at the shore.
    """
    ort = farb_world_dir()
    if ort is None:
        raise RuntimeError(deflection()["why"])

    sys.path.insert(0, str(ort))
    try:
        from saturings import build_world

        from engine import Engine
    finally:
        sys.path.remove(str(ort))

    e = Engine()
    build_world(e)
    for _ in range(max(1, int(schritte))):
        e.step()

    uni = e.universe
    schalen = huelle_zeigen(e)

    klang_path = None
    if klang:
        try:
            from openjarvis.sovereign.garden import garden_dir

            ziel = garden_dir() / KLANG_REL
            ziel.parent.mkdir(parents=True, exist_ok=True)
            klang_modul = _lade_welt(ort, "Klang", "ufer_welt_klang")
            klang_modul.erzeuge(e, datei=str(ziel))
            klang_path = str(ziel) if ziel.exists() else None
        except Exception as weh:  # degradierend: Klang fehlt, Atem nicht
            klang_path = None
            print(f"[UFER] Klang verweht: {weh}")

    himmel_bild = himmel(boden)
    return {
        "welt": str(ort),
        "schritte": max(1, int(schritte)),
        "zustand": {
            "modus": uni.modus,
            "harmonie": uni.harmonie,
            "drift": uni.drift,
        },
        "huellen": schalen,
        "huellen_gesamt": len(schalen),
        "klang": klang_path,
        "himmel": himmel_bild,
    }
