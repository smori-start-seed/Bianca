# Bianca

A sovereign fork of [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)
(Apache-2.0), tailored for single-owner, offline-first use. Personal AI on
your devices, governed by your values.

## What it is

Bianca keeps the full OpenJarvis platform (42 CLI commands, agents, Rust
extension, evaluation harness) and adds a **sovereignty layer** in
`src/openjarvis/sovereign/` — a door that says *no* and shows its reasons.

- **Fork base**: commit `93c1f87`, 7 commits past the `v1.0.4` tag
- **Version**: `1.0.7+bianca.93c1f87` (static, derived from installed distribution)
- **License**: Apache-2.0 (inherited from OpenJarvis)

## The sovereignty layer

All Bianca-specific code lives in `src/openjarvis/sovereign/` and is
**additive** — it hooks into existing platform seams without modifying
core platform logic.

Key components:

| Module | Purpose |
|--------|---------|
| `link.py` | ValueGovernor — the one govern() choke point |
| `oracle.py` | Second eye — advisory opinions, never binding |
| `bridge.py` | Fail-closed `before_tool_call` hook |
| `harmony.py` | Five-stage value governance |
| `trialog.py` | Three-voice deliberation (Jarvis, Bianca, Urasil) |
| `session.py` | Working session management |
| `shield.py` | Deflector — every withheld action, whole |
| `garden.py` | Colorverse integration, ungated |
| `motor.py` | Local model server seam |

## The five Gold values

Klarheit, Integrität, Resonanz, Tiefe, Harmonie — read from `gold.txt`,
not hardcoded. Every judgment carries its value sources and a second opinion.

## Platform edits

Four small, disclosed edits outside `sovereign/`:

```bash
git diff --name-only aea9a2a..HEAD -- src/openjarvis ':!src/openjarvis/sovereign'
```

Three are brand plumbing (version name, source-root detector). One is a
portability fix to the RAPL energy sampler. None carry governance logic.

## Verification

Every checkable claim in this project is re-derived by a script:

```bash
python3 scripts/verify_claims.py            # run all checks
python3 scripts/verify_claims.py --list     # list claims without running
```

Reports PASS / FAIL / SKIP. A FAIL means a published claim is false.
A SKIP means the claim could not be checked on this machine.

## Recovery

To return to stock OpenJarvis, remove `src/openjarvis/sovereign/` and revert
the four platform edits. The fork is designed to be lifted, not divorced.

## For the full documentation

See [BIANCA.md](BIANCA.md) for the complete design document, or the
upstream [OpenJarvis README](https://github.com/open-jarvis/OpenJarvis)
for platform details.
