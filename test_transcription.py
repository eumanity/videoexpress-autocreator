import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import transcription


class _Response:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.value


class TranscriptionTests(unittest.TestCase):
    def test_sends_compact_audio_to_groq_and_returns_transcript(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "voice.mp3"
            path.write_bytes(b"encoded audio")

            with patch.object(transcription.urllib.request, "urlopen",
                              return_value=_Response(b'{"text":"A clear English narration."}')) as urlopen:
                text = transcription.transcribe_groq(path, "test-key")

            self.assertEqual(text, "A clear English narration.")
            request = urlopen.call_args.args[0]
            self.assertEqual(request.full_url, "https://api.groq.com/openai/v1/audio/transcriptions")
            self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
            self.assertIn(b"whisper-large-v3-turbo", request.data)
            self.assertIn(b"narration.mp3", request.data)

    def test_requires_api_key_without_sending_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "voice.mp3"
            path.write_bytes(b"encoded audio")

            with self.assertRaisesRegex(transcription.TranscriptionError, "Groq API key"):
                transcription.transcribe_groq(path, "")


if __name__ == "__main__":
    unittest.main()
