"""espeak-ng TTS backend — the local, dependency-free voice.

Bianca (and Urasil_light) speak German through ``espeak-ng``, a binary that
needs no model download and no Python package — the cheapest mouth that can
exist. It degrades the house way: ``health()`` is honest about a missing
binary, ``synthesize()`` never fails silently, and the deflection names the
fix (install espeak-ng, or let the mouth choose another registered voice).

The backend is intentionally small: one subprocess per synthesis, WAV out,
no threads, no caches to hold. Kokoro carries the beautiful voice; this one
carries the always-there voice.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List

from openjarvis.core.registry import TTSRegistry
from openjarvis.speech.tts import TTSBackend, TTSResult

_BINARY = "espeak-ng"
_FALLBACK_VOICES = ["de", "en"]


@TTSRegistry.register("espeak")
class EspeakTTSBackend(TTSBackend):
    """Speak through the ``espeak-ng`` binary; WAV out, no model download."""

    backend_id = "espeak"

    def __init__(self, *, rate: int = 175) -> None:
        self._rate = rate

    def synthesize(
        self,
        text: str,
        *,
        voice_id: str = "",
        speed: float = 1.0,
        output_format: str = "mp3",
    ) -> TTSResult:
        binary = shutil.which(_BINARY)
        if binary is None:
            # A deflection names the fix — a missing binary is an install
            # step, not a silent failure.
            raise RuntimeError(
                f"{_BINARY} binary not found on PATH - install it "
                f"(e.g. apt install espeak-ng) or pick another voice "
                f"(BIANCA_TTS_ENGINE)"
            )
        stimme = voice_id or "de"
        rate = max(80, min(450, int(self._rate * max(0.1, speed))))
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / "mund.wav"
            subprocess.run(
                [binary, "-v", stimme, "-s", str(rate), "-w", str(ziel), text],
                check=True,
                capture_output=True,
                timeout=60,
            )
            audio = ziel.read_bytes()
        # output_format is accepted for the shared signature; this mouth
        # speaks WAV only, and the door serves audio/wav accordingly.
        return TTSResult(
            audio=audio,
            format="wav",
            voice_id=stimme,
            sample_rate=22050,
            metadata={"backend": "espeak"},
        )

    def available_voices(self) -> List[str]:
        binary = shutil.which(_BINARY)
        if binary is None:
            return []
        try:
            out = subprocess.run(
                [binary, "--voices"], check=True, capture_output=True, timeout=10
            )
            stimmen = []
            # Header row is Pty/Age/Gender/VoiceName/File/Languages — the
            # voice name is column four.
            for line in out.stdout.decode("utf-8", "replace").splitlines()[1:]:
                teile = line.split()
                if len(teile) >= 4 and teile[3] not in stimmen:
                    stimmen.append(teile[3])
            return stimmen or list(_FALLBACK_VOICES)
        except Exception:
            return list(_FALLBACK_VOICES)

    def health(self) -> bool:
        return shutil.which(_BINARY) is not None
