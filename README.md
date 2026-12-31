# Bianca — Die Souveräne

> *Personal AI, on personal devices, governed by personal values.
> Ein souveräner Fork von OpenJarvis — mit einer Tür, die nein sagt
> und ihre Gründe zeigt.*

---

## Was dies ist

Bianca ist ein **souveräner Fork** von [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)
(Apache-2.0), tailored for single-owner, offline-first use.

- **Fork Base**: Commit `93c1f87`, 7 Commits past `v1.0.4`
- **Version**: `1.0.4+bianca.93c1f87`
- **License**: Apache-2.0 (geerbt von OpenJarvis)

## Die Souveränitäts-Schicht

Alles Bianca-Spezifische lebt in `src/openjarvis/sovereign/` und ist
**additiv** — es hookt in bestehende Platform-Seams ohne Kern-Logik zu ändern.

| Modul | Zweck |
|-------|-------|
| `link.py` | ValueGovernor — der eine `govern()` Choke-Point |
| `oracle.py` | Zweites Auge — beratend, niemals bindend |
| `bridge.py` | Fail-closed `before_tool_call` Hook |
| `harmony.py` | Fünf-Stufen-Wert-Governance |
| `trialog.py` | Drei-Stimmen-Überlegung (Jarvis, Bianca, Urasil) |
| `shield.py` | Deflektor — jede zurückgehaltene Aktion, ganz |
| `garden.py` | Colorverse-Integration, ungated |
| `motor.py` | Local Model Server Seam |

## Die fünf Gold-Werte

Klarheit, Integrität, Resonanz, Tiefe, Harmonie — gelesen aus `gold.txt`,
nicht hardcodiert. Jede Bewertung trägt ihre Wert-Quellen und eine
Zweitmeinung.

## Die Technik darunter

- **Portable Pfade**: `Path.home()`-basiert, keine hardcodierten `/home/...`
- **Additiv**: Keine Platform-Änderungen nötig (außer 4 kleine, disclosed)
- **Verifikation**: `python3 scripts/verify_claims.py` re-deriviert jede prüfbare Claim
- **Recovery**: Zum Entfernen `src/openjarvis/sovereign/` löschen

## Plattform-Änderungen

Vier kleine, disclosed Edits außerhalb `sovereign/`:

```bash
git diff --name-only aea9a2a..HEAD -- src/openjarvis ':!src/openjarvis/sovereign'
```

Drei sind Brand-Plumbing (Version-Name, Source-Root-Detektor). Eine ist
ein Portability-Fix zum RAPL-Energy-Sampler. Keine trägt Governance-Logik.

## Start

```bash
.venv/bin/bianca-sovereign context     # wer bin ich, welche Werte halte ich
.venv/bin/bianca-sovereign ask "wonach sollen wir forschen?"
.venv/bin/bianca-sovereign serve --host 127.0.0.1 --port 8712
```

## Für vollständige Dokumentation

Siehe [BIANCA.md](BIANCA.md) für das komplette Design-Dokument.

---

*Eine Tür, die nein sagt — und ihre Gründe zeigt.*
