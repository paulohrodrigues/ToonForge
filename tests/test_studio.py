import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class Studio(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli("init", "--from", ROOT / "examples/bible/show.json")
        self.plan = self.root / "film/timeline.json"

    def cli(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, "-I", ROOT / "src/cli.py", *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_dialogue(self):
        (self.root / "film/script.md").write_text(
            "# Cena\n[0.5s] AVÓ — Café?\nANA — Sim, por favor!\n[1s] A porta se abre."
        )
        self.cli("board", "--apply")
        before = self.plan.read_bytes()
        shots = json.loads(before)["shots"]
        self.assertEqual([s["frames"] for s in shots], [12, 38, 24])
        self.cli("board", "--apply", ok=False)
        self.assertEqual(before, self.plan.read_bytes())
        self.cli("render")
        self.cli("review")
        self.assertEqual(
            json.loads((self.root / "film/review/inspection.json").read_text())[
                "frames"
            ],
            74,
        )

    def test_svg(self):
        src = self.root / "mark.svg"
        src.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="96" height="54"><rect width="96" height="54" fill="red"/></svg>'
        )
        self.cli("shot", "logo", "--image", "mark.svg", "--frames", "3")
        self.cli("render")
        self.cli("review")
        with Image.open(self.root / "film/review/sheet-001.png") as img:
            self.assertGreater(img.getpixel((120, 90))[0], 240)
        src.write_text('<svg><image href="../other.png"/></svg>')
        self.cli("check", ok=False)

    def test_loop(self):
        for color in ("red", "blue"):
            Image.new("RGB", (80, 80), color).save(self.root / (color + ".png"))
        layer = {
            "type": "sequence",
            "files": ["red.png", "blue.png"],
            "keys": [[0, 480, 270, 1, 0, 1]],
        }
        shot = {"id": "loop", "frames": 5, "background": "black", "layers": [layer]}
        self.plan.write_text(json.dumps({"shots": [shot]}))
        self.cli("check", ok=False)
        layer["loop"] = True
        self.plan.write_text(json.dumps({"shots": [shot]}))
        self.cli("render")
        self.cli("review")
