"""Integration checks with numeric PCM fixtures. No external providers."""

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class Audio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.unit = self.root / "film"
        self.plan = self.unit / "timeline.json"
        data = {
            "title": "Cabine",
            "mode": "single",
            "video": {"width": 160, "height": 90, "fps": 24},
        }
        self.write("init.json", data)
        self.cli("init", "--from", "init.json")

    def cli(self, *args, ok=True, stdin=""):
        r = subprocess.run(
            [sys.executable, "-I", ROOT / "src/cli.py", *args],
            cwd=self.root,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return r.stdout if ok else r.stderr

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data))

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def fixture(self, name="v", value=3000, length=4000, rate=48000):
        with wave.open(str(self.root / (name + ".wav")), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", ""))
            w.writeframes(np.full(length, value, dtype="<i2").tobytes())
        self.cli(
            "library", name, "--source", "numeric fixture", "--file", name + ".wav"
        )

    def board(self):
        (self.unit / "script.md").write_text(
            "[0.25s] Pausa\n[0.5s] ANA — Oi!\n[0.25s] Fim"
        )
        self.cli("board", "--apply")

    def bind(self):
        self.board()
        self.fixture()
        self.cli("take", "p002", "v")

    def samples(self):
        with wave.open(str(self.root / self.read(self.plan)["audio"])) as w:
            self.assertEqual((w.getframerate(), w.getnchannels()), (48000, 2))
            return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(
                -1, 2
            )

    def test_timing_lips_and_aac(self):
        self.bind()
        self.cli("mix")
        plan = self.read(self.plan)
        track = self.read(plan["sound"]["lips"])["ANA"]
        self.assertEqual(track, ["X"] * 6 + ["D"] * 2 + ["X"] * 16)
        samples = self.samples()
        self.assertEqual(len(samples), 48000)
        self.assertEqual(
            np.flatnonzero(samples[:, 0]).tolist(), list(range(12000, 16000))
        )
        for color in ("red", "blue"):
            Image.new("RGB", (18, 18), color).save(self.root / (color + ".png"))
        for shot in plan["shots"]:
            shot["layers"].append(
                {
                    "type": "mouth",
                    "speaker": "ANA",
                    "poses": {"X": "red.png", "open": "blue.png"},
                    "keys": [[0, 80, 45, 1, 0, 1]],
                }
            )
        self.write(self.plan, plan)
        self.cli("render")
        self.cli("review")
        self.assertAlmostEqual(
            self.read(self.unit / "review/inspection.json")["audio"]["seconds"],
            1,
            delta=0.022,
        )
        decoded = subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-v",
                "info",
                "-i",
                str(self.root / "exports/film-render.mp4"),
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ],
            capture_output=True,
            check=True,
        )
        self.assertIn(b"Audio: aac", decoded.stderr)
        rgb = np.frombuffer(decoded.stdout, dtype=np.uint8).reshape((24, 90, 160, 3))
        for i, frame in enumerate(rgb):
            self.assertGreater(frame[45, 80, 2 if i in (6, 7) else 0], 200)
        self.cli("cue", "fx", "--role", "effect", "--start", "1", "--asset", "v")
        self.cli("mix")
        self.assertIn("outra mixagem", self.cli("review", ok=False))

    def test_voice_and_sound_queue(self):
        self.board()
        self.cli("voice", "ANA", "--voice-id", "private-test", "--source", "fixture")
        self.cli("voice", "ANA", "--voice-id", "other", "--source", "test", ok=False)
        self.cli(
            "cue",
            "fx",
            "--role",
            "effect",
            "--prompt",
            "clique",
            "--frames",
            "4",
            "--start",
            "0",
        )
        path = self.unit / "audio/requests.json"
        q = self.read(path)
        self.assertNotIn("private-test", path.read_text())
        self.assertEqual(q["pending"], ["p002", "fx"])
        self.assertTrue(q["cues"][0]["voice_registered"])
        self.assertEqual(q["cues"][0]["start"], 6)
        self.cli("mix", ok=False)
        self.assertNotIn("audio", self.read(self.plan))
        (self.unit / "script.md").write_text("[0.25s] Pausa\n[0.5s] ANA — Tchau!")
        self.cli("sound")
        self.assertNotEqual(q["cues"][0]["file"], self.read(path)["cues"][0]["file"])

    def test_failure_preserves_mix_and_rejects_stale(self):
        self.bind()
        self.cli("mix")
        before = self.plan.read_bytes()
        self.fixture("long", length=48000)
        self.cli("take", "p002", "long", "--replace")
        self.assertIn("excede", self.cli("mix", ok=False))
        self.assertEqual(before, self.plan.read_bytes())
        self.cli("check", ok=False)
        self.cli("take", "p002", "v", "--replace")
        self.cli("check")
        (self.root / "v.wav").write_bytes(b"bad")
        self.cli("render", ok=False)
        self.cli("mix", ok=False)
        self.assertEqual(before, self.plan.read_bytes())

    def test_duck_fades_and_limit(self):
        self.bind()
        self.fixture("ambient", value=8000, rate=24000)
        self.cli(
            "cue",
            "bed",
            "--role",
            "ambience",
            "--asset",
            "ambient",
            "--start",
            "0",
            "--frames",
            "24",
            "--loop",
            "--fade",
            "1",
        )
        self.cli("mix")
        a = self.samples()
        self.assertEqual(a[0, 0], 0)
        self.assertEqual(a[-1, 0], 0)
        self.assertLess(a[13000, 0], a[7000, 0])
        self.assertAlmostEqual(int(a[7000, 0]), int(a[36000, 0]), delta=2)
        self.cli(
            "cue",
            "fx",
            "--role",
            "effect",
            "--asset",
            "ambient",
            "--start",
            "3",
            "--db",
            "24",
        )
        self.cli("mix")
        self.assertTrue(29000 <= int(self.samples().max()) < 29200)

    def test_bad_inputs_and_overlap(self):
        self.bind()
        self.cli(
            "library",
            "outside",
            "--source",
            "test",
            "--file",
            ROOT / "README.md",
            ok=False,
        )
        self.cli(
            "cue", "over", "--role", "effect", "--start", "24", "--asset", "v", ok=False
        )
        self.cli(
            "cue",
            "over",
            "--role",
            "effect",
            "--start",
            "0",
            "--asset",
            "v",
            "--db",
            "nan",
            ok=False,
        )
        self.cli(
            "cue",
            "laugh",
            "--role",
            "laugh",
            "--speaker",
            "ANA",
            "--asset",
            "v",
            "--start",
            "6",
        )
        self.assertIn("simultâneas", self.cli("mix", ok=False))
        self.cli(
            "cue", "laugh", "--role", "effect", "--start", "0", "--asset", "v", ok=False
        )
        self.assertEqual(len(self.read(self.unit / "audio/cues.json")), 1)

    def test_series_legacy_and_crowd(self):
        show = self.read("bible/show.json")
        show["mode"] = "series"
        self.write("bible/show.json", show)
        (self.root / "seasons").mkdir()
        self.cli("season", "1")
        self.cli("episode", "1", "1")
        self.cli("shot", "ok", "1", "1", "--frames", "12")
        self.fixture()
        path = Path("seasons/s01/episodes/s01e01/timeline.json")
        self.write(path, self.read(path) | {"audio": "v.wav"})
        self.cli(
            "cue", "crowd", "1", "1", "--role", "crowd", "--asset", "v", "--start", "0"
        )
        self.cli("mix", "1", "1", ok=False)
        self.cli("mix", "1", "1", "--replace")
        self.assertEqual(self.read(self.read(path)["sound"]["lips"]), {})
        self.assertTrue((self.root / "v.wav").exists())
        self.cli("preview", "1", "1")

    def test_direction_changes_request_and_no_double_generation(self):
        self.board()
        self.cli("sound")
        req = self.unit / "audio/requests.json"
        old = self.read(req)["cues"][0]["file"]
        self.write(self.unit / "audio/direction.json", {"p002": "sussurrando"})
        self.cli("sound")
        cue = self.read(req)["cues"][0]
        self.assertNotEqual(cue["file"], old)
        self.fixture()
        (self.root / cue["file"]).write_bytes((self.root / "v.wav").read_bytes())
        self.cli("sound", "--generate")
        self.assertEqual(self.read(req)["pending"], [])
        self.cli("mix")
        self.cli("check")

    def test_rounding_and_input_integrity(self):
        show = self.read("bible/show.json")
        show["video"]["fps"] = 29
        self.write("bible/show.json", show)
        self.cli("shot", "test", "--frames", "31")
        self.fixture(length=700, rate=22050)
        self.cli("cue", "btn", "--role", "effect", "--asset", "v", "--start", "28")
        self.cli("mix")
        a = self.samples()
        self.assertEqual(len(a), round(31 * 48000 / 29))
        self.assertEqual(np.flatnonzero(a[:, 0])[0], round(28 * 48000 / 29))
        plan = self.read(self.plan)
        self.write(plan["sound"]["lips"], {"wrong": []})
        self.assertIn("Mapa", self.cli("check", ok=False))
        (self.root / "v.wav").write_bytes((self.root / "v.wav").read_bytes()[:-8])
        self.assertIn("truncado", self.cli("mix", ok=False))

    def test_prompt_destination_and_voice_change(self):
        self.board()
        args = ["voice", "ANA", "--source", "consent", "--voice-id"]
        self.cli(*args, "one")
        self.cli("sound")
        path = self.unit / "audio/requests.json"
        first = self.read(path)["cues"][0]["file"]
        self.cli(*args, "two", "--replace")
        self.cli("sound")
        self.assertNotEqual(first, self.read(path)["cues"][0]["file"])
        self.assertNotIn("two", path.read_text())
        self.assertIn("pendentes", self.cli("mix", ok=False))

    def test_private_input_and_series_numbering(self):
        self.cli(
            "voice",
            "ANA",
            "--source",
            "fixture",
            "--voice-id-stdin",
            stdin="test-private-id\n",
        )
        self.assertNotIn("test-private-id", self.cli("voice"))
        self.assertEqual(
            self.read(".toonforge/voices.json")["ANA"]["voice_id"], "test-private-id"
        )
        self.board()
        self.cli("sound", "1", "2", ok=False)
        self.cli("sound")
        self.assertNotIn(
            "test-private-id", (self.unit / "audio/requests.json").read_text()
        )

    def test_bad_mouth_shape_is_not_silent_fallback(self):
        self.bind()
        self.cli("mix")
        data = self.read(self.plan)
        data["shots"][1]["layers"].append(
            {
                "type": "mouth",
                "speaker": "ANA",
                "poses": {"X": "nothing.png"},
                "keys": [[0, 10, 10, 1, 0, 1]],
            }
        )
        self.write(self.plan, data)
        self.assertIn("Bocas ausentes", self.cli("check", ok=False))
