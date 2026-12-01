"""Groq Whisper transcription for user-provided narration audio."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid
from pathlib import Path


class TranscriptionError(RuntimeError):
    pass


def transcribe_groq(audio: str | Path, api_key: str, timeout: int = 180) -> str:
    path = Path(audio)
    if not api_key.strip():
        raise TranscriptionError("Audio transcription requires a Groq API key. Add it in Settings and try again.")
    boundary = "----VideoExpressAutoCreator" + uuid.uuid4().hex
    fields = [("model", "whisper-large-v3-turbo"), ("response_format", "verbose_json")]
    chunks = []
    for name, value in fields:
        chunks.extend((f"--{boundary}\r\n".encode(), f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                       value.encode(), b"\r\n"))
    mime = {
        ".aac": "audio/aac", ".flac": "audio/flac", ".m4a": "audio/mp4",
        ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav",
    }.get(path.suffix.lower(), "audio/mpeg")
    chunks.extend((f"--{boundary}\r\n".encode(),
                   f'Content-Disposition: form-data; name="file"; filename="narration.mp3"\r\n'.encode(),
                   f"Content-Type: {mime}\r\n\r\n".encode(), path.read_bytes(), b"\r\n",
                   f"--{boundary}--\r\n".encode()))
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        data=b"".join(chunks),
        headers={"Authorization": f"Bearer {api_key.strip()}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        try:
            detail = json.loads(detail).get("error", {}).get("message", detail)
        except (AttributeError, json.JSONDecodeError):
            pass
        raise TranscriptionError(f"Groq audio transcription failed ({error.code}): {str(detail)[:400]}") from None
    except urllib.error.URLError as error:
        raise TranscriptionError(f"Could not reach Groq for audio transcription: {error.reason}") from None
    except (TimeoutError, json.JSONDecodeError) as error:
        raise TranscriptionError(f"Groq did not return a valid transcription: {error}") from None
    text = str(result.get("text") or "").strip()
    if not text:
        raise TranscriptionError("No speech was transcribed from this audio. Try a clearer recording.")
    return text
