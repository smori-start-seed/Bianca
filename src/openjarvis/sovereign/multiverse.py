"""multiverse — the live map of every world at the shore.

The Multiverse School's rule is measurement before claim: *"Eine Zahl, die
man nicht messen kann, darf man nicht veröffentlichen. Eine Zahl, die man
gemessen hat, muss man veröffentlichen — mit der Messung daneben."* This
module is that rule applied to the node's integration: every world Bianca
touches — Urasil_light's cycle, ALF's gold, Colorverse's kernel and sky,
Jarvis' own voice — is measured **live, right now**, and the measurement is
published beside the claim.

House rules, unchanged:
* each world stays sovereign — this map reads through the doors that already
  exist (:mod:`link`, :mod:`garden`, :mod:`ufer`), it imports no world's
  internals;
* the map **never raises** — a world that cannot be measured is reported as
  unmeasurable *with the reason named*, which is a measurement too;
* no behaviour changes live behind this module. It is a mirror, not a hand.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from openjarvis.sovereign import garden

try:  # ufer lebt im eigenen PR - die Karte degradiert, statt zu fordern
    from openjarvis.sovereign import ufer
except ImportError:  # noqa: F401 - gemessen wird auch ohne ihn
    ufer = None
from openjarvis.sovereign.link import default_alf_root, default_link


def _messe_urasil(alf_root: Path) -> Dict[str, Any]:
    """Urasil_light: the cycle that actually ticks (Sonne/Mond/Tag)."""
    modul_root = alf_root / "Urasil_light"
    out: Dict[str, Any] = {"welt": "Urasil_light", "pfad": str(modul_root)}
    identity_path = modul_root / "data" / "identity.json"
    out["identity"] = identity_path.exists()
    out["zyklus_lauffaehig"] = (modul_root / "runtime" / "main.py").exists() \
        and (modul_root / "core" / "zyklus.py").exists()
    state = default_link().prepare().get("cycle_state", {})
    out["zyklus"] = state
    # proof: the counters must be numbers, not a shape
    out["gemessen"] = all(
        isinstance(state.get(k), int) for k in ("sonne", "mond", "tag"))
    return out


def _messe_alf(alf_root: Path) -> Dict[str, Any]:
    """ALF: capability mode, gold manifest, oracle stance."""
    out: Dict[str, Any] = {"welt": "ALF", "pfad": str(alf_root)}
    ctx = default_link().prepare()
    out["modus"] = ctx.get("capability", {}).get("mode")
    out["gold_geladen"] = bool(ctx.get("gold_manifest"))
    out["oracle"] = ctx.get("oracle", {})
    out["gemessen"] = alf_root.exists() and out["gold_geladen"]
    return out


def _messe_colorverse(_alf_root: Path) -> Dict[str, Any]:
    """Colorverse: the kernel this host can actually run, and the sky."""
    ort = garden.colorverse_dir()
    out: Dict[str, Any] = {"welt": "Colorverse", "pfad": str(ort)}
    out["kernel_vollstaendig"] = not garden.status().get("kernel", {}).get("missing")
    if ufer is not None:
        himmel_bild = ufer.himmel()
        out["himmel"] = {
            "urspruenge": himmel_bild["urspruenge"],
            "bestaetigt": himmel_bild["bestaetigt"],
            "konsens": himmel_bild["konsens"],
        }
    else:
        # die Tuer ist noch nicht gebaut - die Datei wird direkt gemessen
        import json as _json
        datei = ort / "huellen_archiv.jsonl"
        eintraege = []
        if datei.exists():
            try:
                with open(datei, "r", encoding="utf-8") as f:
                    for zeile in f:
                        try:
                            eintraege.append(_json.loads(zeile))
                        except ValueError:
                            continue  # verweht
            except OSError:
                pass
        out["himmel"] = {
            "urspruenge": len(eintraege),
            "bestaetigt": sum(1 for e in eintraege
                              if e.get("stimmen", 0) >= 2),
            "konsens": 2,
        }
    out["gemessen"] = (ort / "engine.py").exists()
    return out


def _messe_jarvis(_alf_root: Path) -> Dict[str, Any]:
    """Jarvis' own voice: which inference engines answer, honestly."""
    out: Dict[str, Any] = {"welt": "Jarvis", "stimme": {}}
    try:
        from openjarvis.sovereign import daily
        # gemessen wird, was wirklich sprechen wuerde: der gemeinsame
        # Stimmen-Waehler (BIANCA_VOICE_ENGINE -> default -> discovery),
        # nicht mehr der ollama-Pin
        resolved = daily.stimme()
        out["stimme"] = {
            "waehler": "BIANCA_VOICE_ENGINE -> default -> discovery",
            "verfuegbar": resolved is not None,
        }
        if resolved is not None:
            out["stimme"]["engine"] = resolved[0]
        else:
            out["stimme"]["warum"] = ("no healthy engine - "
                                      "ollama/colibri/... laufen nicht")
        out["gemessen"] = True
    except Exception as weh:
        out["stimme"] = {"verfuegbar": None,
                         "warum": f"{type(weh).__name__}: {weh}"}
        out["gemessen"] = False  # unmeasurable *is* the measurement
    return out


def karte() -> Dict[str, Any]:
    """The whole multiverse, measured now. Never raises."""
    alf_root = default_alf_root()
    welten = []
    for messe in (_messe_urasil, _messe_alf, _messe_colorverse, _messe_jarvis):
        try:
            welten.append(messe(alf_root))
        except Exception as weh:
            welten.append({
                "welt": messe.__name__.replace("_messe_", "").title(),
                "gemessen": False,
                "warum": f"{type(weh).__name__}: {weh}",
            })
    return {
        "welten": welten,
        "lebendig": sum(1 for w in welten if w.get("gemessen")),
        "gesamt": len(welten),
        "was_fehlt": [
            w["welt"] for w in welten if not w.get("gemessen")
        ],
    }
