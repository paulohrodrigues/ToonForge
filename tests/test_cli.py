import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOW = ROOT / "examples/bible/show.json"


class Production(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root / "film/timeline.json"

    def cli(self, *args, ok=True, stdin=""):
        proc = subprocess.run(
            [sys.executable, "-I", ROOT / "src/cli.py", *args],
            cwd=self.root,
            check=False,
            input=stdin,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def episode(self):
        self.cli("init", "--from", SHOW)
        self.assertFalse((self.root / "seasons").exists())

    def test_project(self):
        self.episode()
        self.cli("character", "lua")
        self.cli("character", "../bad", ok=False)
        self.cli("init", "--from", SHOW, ok=False)
        self.cli("episode", "1", "1", ok=False)
        self.cli("check", ok=False)
        self.assertIn("lua", self.cli("status"))
        self.assertEqual(json.loads(self.plan.read_text()), {"shots": []})

    def test_series(self):
        self.cli("init", stdin="1\nMeu desenho\n" + "\n" * 13)
        self.assertFalse((self.root / "film").exists())
        self.cli("episode", "1", "2", ok=False)
        for n in ("1", "2"):
            self.cli("season", n)
            self.cli("episode", n, "1")
        self.cli("episode", "1", "1", ok=False)
        self.cli("revise", "--set", "story=Outra história")
        self.assertEqual(len(list(self.root.glob("bible/history/*.json"))), 2)
        self.assertIn("Outra história", (self.root / "bible/preview.md").read_text())
        (self.root / "input.md").write_text("Uma fala.")
        self.cli("script", "input.md", "1", "1")
        self.cli("script", "input.md", "1", "1", ok=False)
        self.assertEqual(
            (self.root / "seasons/s01/episodes/s01e01/script.md").read_text(),
            "Uma fala.",
        )
        self.assertIn("s02e01", self.cli("status"))

    def test_skills(self):
        self.cli("setup")
        path = self.root / ".agents/skills/toonforge-studio/SKILL.md"
        path.write_text("custom")
        self.cli("setup")
        self.assertEqual(path.read_text(), "custom")
        self.assertEqual(len(list(self.root.glob(".claude/skills/*/SKILL.md"))), 8)

    def test_agents(self):
        import tomllib

        self.cli("setup")
        agents = list(self.root.glob(".codex/agents/*.toml"))
        self.assertEqual(len(agents), 7)
        for path in agents:
            role = tomllib.loads(path.read_text())["name"].replace("_", "-")
            self.assertTrue(
                (self.root / ".agents/skills" / role / "SKILL.md").is_file()
            )
        self.assertTrue((self.root / "AGENTS.md").exists())

    def test_render(self):
        self.episode()
        for color in ("red", "blue"):
            Image.new("RGB", (960, 540), color).save(self.root / (color + ".png"))
        with wave.open(str(self.root / "mix.wav"), "wb") as f:
            f.setparams((1, 2, 48000, 0, "NONE", ""))
            f.writeframes(bytes(8000))
        layer = {
            "type": "sequence",
            "files": ["red.png", "blue.png"],
            "keys": [[0, 480, 270, 1, 0, 1]],
        }
        data = {
            "shots": [
                {"id": "opening", "frames": 2, "background": "black", "layers": [layer]}
            ],
            "audio": "mix.wav",
        }
        self.plan.write_text(json.dumps(data))
        self.cli("check")
        self.cli("preview")
        self.cli("render")
        movie = self.root / "exports/film-render.mp4"
        self.assertEqual(imageio_ffmpeg.count_frames_and_secs(str(movie))[0], 2)
        reader = imageio_ffmpeg.read_frames(str(movie))
        self.assertEqual(next(reader)["size"], (960, 540))
        self.assertGreater(next(reader)[0], 240)
        self.assertGreater(next(reader)[2], 240)
        reader.close()
        layer["files"][0] = str(SHOW)
        self.plan.write_text(json.dumps(data))
        self.cli("check", ok=False)

    def test_board(self):
        self.cli("init", stdin="2\nCurta\n" + "\n" * 12)
        self.cli("shot", "inicio", "--frames", "5", "--caption", "Olá")
        self.cli("shot", "inicio", ok=False)
        self.cli("shot", "final", "--image", "missing.png", ok=False)
        self.assertIn("5 quadros", self.cli("check"))
        self.cli("preview")
        self.assertTrue((self.root / "exports/film-preview.mp4").exists())

    def test_demo(self):
        self.cli("demo")
        self.assertFalse((self.root / "bible").exists())
        self.assertTrue((self.root / "exports/demo.mp4").exists())
