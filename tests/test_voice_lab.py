import base64
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cli
import voice_lab

SEND = ["--generate", "--allow-charges"]
PCM = b"\x01\x00" * 100


class Lab(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            contextlib.chdir(self.enterContext(tempfile.TemporaryDirectory()))
        )
        self.enterContext(
            patch.dict(
                os.environ, {k: "secret" for k in voice_lab.KEYS.values()}, clear=True
            )
        )
        self.out = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.post = self.enterContext(patch.object(voice_lab, "post", return_value=PCM))
        self.line = {
            "id": "a",
            "speaker": "A",
            "text": "Agora?",
            "direction": "Dúvida",
            "accent": "Paulista",
            "tags": ["curious"],
        }
        self.write(self.line)
        self.voices = Path("voices.json")
        self.voices.write_text(
            json.dumps({"gemini": {"A": "Kore"}, "elevenlabs": {"A": "voiceID"}})
        )

    def write(self, *lines):
        Path("lines.json").write_text(json.dumps(lines))

    def call(self, provider="elevenlabs", flags=SEND):
        with patch.object(
            sys,
            "argv",
            [
                "TF",
                "voice-lab",
                "lines.json",
                "--provider",
                provider,
                "--voices",
                "voices.json",
                *flags,
            ],
        ):
            cli.main()

    def test_offline(self):
        self.call(flags=[])
        self.assertNotIn("secret", self.out.getvalue())
        self.assertNotIn("voiceID", self.out.getvalue())
        self.voices.unlink()
        self.call(flags=[])
        self.assertIn("Vozes ausentes", self.out.getvalue())
        with self.assertRaises(ValueError):
            self.call()
        self.post.assert_not_called()
        self.assertFalse(voice_lab.LAB.exists())

    def test_gates(self):
        for flags in (SEND[:1], SEND[1:]):
            with self.assertRaises(ValueError):
                self.call(flags=flags)
        for change in (
            {},
            {"id": "../a"},
            {"id": "b", "speaker": "B"},
            {"id": "b", "tags": ["]"]},
        ):
            self.write(self.line, self.line | change)
            with self.assertRaises(ValueError):
                self.call()
        self.write(self.line)
        del os.environ["ELEVENLABS_API_KEY"]
        with self.assertRaises(ValueError):
            self.call()
        self.post.assert_not_called()

    def test_providers(self):
        self.call()
        args = self.post.call_args.args
        self.assertIn("voiceID", args[1])
        self.assertEqual(args[-1]["text"], "[curious] Agora?")
        data = (voice_lab.LAB / "elevenlabs/teste/a.wav").read_bytes()
        with wave.open(io.BytesIO(data)) as stream:
            self.assertEqual(stream.readframes(100), PCM)
        audio = {"type": "audio", "data": base64.b64encode(data).decode()}
        self.post.return_value = json.dumps(
            {"steps": [{"type": "model_output", "content": [audio]}]}
        )
        self.call("gemini")
        req = self.post.call_args.args[-1]
        self.assertFalse(req["store"])
        content = req["input"][0]["content"][0]
        self.assertEqual(content["text"], "Agora?")
        self.assertIn("Paulista. Dúvida", content["annotations"][0]["style"])
        self.assertEqual((voice_lab.LAB / "gemini/teste/a.wav").read_bytes(), data)

    def test_failure_stops_batch(self):
        self.write(self.line, self.line | {"id": "b"}, self.line | {"id": "c"})
        self.post.side_effect = [PCM, OSError("secret")]
        with self.assertRaisesRegex(ValueError, "elevenlabs · b") as err:
            self.call()
        self.assertNotIn("secret", str(err.exception))
        with self.assertRaises(FileExistsError):
            self.call()
        self.assertEqual(self.post.call_count, 2)
        self.assertEqual(
            list((voice_lab.LAB / "elevenlabs/teste").iterdir()),
            [voice_lab.LAB / "elevenlabs/teste/a.wav"],
        )
