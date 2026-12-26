"""Exercise Godot's Movie Maker contract and real FFmpeg without a display."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]

DRIVER = """
import argparse
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

cli = argparse.ArgumentParser()
for opt in ("path", "write-movie", "resolution", "fixed-fps", "quit-after"):
    cli.add_argument("--" + opt, required=True)
args = cli.parse_args()
project = Path(args.path)
mode = (project / "project.godot").read_text()
out = Path(args.write_movie)
assert args.fixed_fps == "24" and args.resolution == "160x90"
assert args.quit_after == "6"
if mode == "error":
    print("SCRIPT ERROR: invalid scene", file=sys.stderr)
if mode == "changed":
    Path("film/timeline.json").write_text("{}")
if out.suffix == ".avi":
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "lavfi",
                    "-i", "color=blue:s=160x90:r=24", "-f", "lavfi",
                    "-i", "anullsrc", "-frames:v", "5" if mode == "short" else "6",
                    "-c:v", "mjpeg", "-c:a", "pcm_s16le", str(out)], check=True)
else:
    for i in range(6):
        if mode == "gap" and i == 3:
            continue
        size = (120,90) if mode == "size" and i == 2 else (160,90)
        im = Image.new("RGB", size, "red" if i == 0 else "blue")
        im.save(out.with_name(f"{out.stem}{i:08d}.png"))
"""


class Godot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "godot project"
        self.project.mkdir()
        self.manifest = self.project / "project.godot"
        self.manifest.write_text("ok")
        self.driver = self.root / "engine"
        self.driver.write_text(f"#!{sys.executable}\n{DRIVER}")
        self.driver.chmod(0o700)
        self.movie = self.root / "exports/film-render.mp4"
        self.options = ["--godot", self.project, "--godot-bin", self.driver]
        self.show = {
            "title": "Corte",
            "mode": "single",
            "video": {"width": 160, "height": 90, "fps": 24},
        }
        (self.root / "show.json").write_text(json.dumps(self.show))
        self.cli("init", "--from", "show.json")
        self.cli("shot", "p001", "--frames", "6")

    def cli(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, "-I", ROOT / "src/cli.py", *args],
            cwd=self.root,
            check=False,
            text=True,
            capture_output=True,
            timeout=35,
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        return proc.stderr

    def test_png_sequence_in_order(self):
        self.check_order()

    def check_order(self):
        self.cli("render", *self.options)
        self.cli("review")
        frames = subprocess.check_output(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-v",
                "error",
                "-i",
                str(self.movie),
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        stride = 160 * 90 * 3
        self.assertEqual(len(frames), 6 * stride)
        self.assertGreater(frames[0], 240)
        self.assertGreater(frames[stride + 2], 240)

    def test_capture_failures_preserve_previous_export(self):
        self.movie.write_bytes(b"previous")
        for mode in ("gap", "size", "error", "short", "changed"):
            with self.subTest(mode=mode):
                self.manifest.write_text(mode)
                fmt = "avi" if mode == "short" else "png"
                self.cli("render", *self.options, "--godot-format", fmt, ok=False)
                self.assertEqual(self.movie.read_bytes(), b"previous")
                self.assertEqual(list(self.movie.parent.iterdir()), [self.movie])

    def test_avi_uses_only_timeline_sound(self):
        args = ["render", *self.options, "--godot-format", "avi"]
        self.cli(*args)
        probe = imageio_ffmpeg.read_frames(str(self.movie))
        self.assertFalse(next(probe).get("audio_codec"))
        probe.close()
        with wave.open(str(self.root / "take.wav"), "wb") as wav:
            wav.setparams((1, 2, 48000, 0, "NONE", ""))
            wav.writeframes(b"\x00\x10" * 12000)
        (self.root / "film/script.md").write_text("ANA — Oi")
        self.cli("library", "take", "--file", "take.wav", "--source", "PCM fixture")
        self.cli("take", "p001", "take")
        self.cli("mix")
        self.cli(*args)
        self.cli("review")
        audio = subprocess.check_output(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-v",
                "error",
                "-i",
                str(self.movie),
                "-map",
                "0:a",
                "-f",
                "s16le",
                "-",
            ]
        )
        self.assertGreater(max(audio[1::2]), 1)
        before = self.movie.read_bytes()
        (self.root / "film/script.md").write_text("ANA — Adeus")
        self.assertIn("diverge do roteiro", self.cli(*args, ok=False))
        self.assertEqual(before, self.movie.read_bytes())

    def test_numbered_episode_uses_its_own_timeline(self):
        self.show["mode"] = "series"
        (self.root / "seasons").mkdir()
        (self.root / "bible/show.json").write_text(json.dumps(self.show))
        self.cli("season", "2")
        self.cli("episode", "2", "3")
        self.cli("shot", "intro", "2", "3", "--frames", "6")
        self.cli("render", "2", "3", *self.options)
        self.cli("review", "2", "3")
        self.assertTrue((self.root / "exports/s02e03-render.mp4").is_file())
        self.assertFalse(self.movie.exists())

    def test_explicit_opt_in(self):
        self.cli("render", "--godot-format", "avi", ok=False)
        self.manifest.unlink()
        self.assertIn("project.godot", self.cli("render", *self.options, ok=False))

    @unittest.skipUnless(os.getenv("GODOT_BIN"), "Optional Godot 4 integration")
    def test_local_engine(self):
        self.manifest.write_text(
            'config_version=5\n[application]\nrun/main_scene="res://main.tscn"\n'
            "[display]\nwindow/size/viewport_width=160\nwindow/size/viewport_height=90\n"
            '[rendering]\nrenderer/rendering_method="gl_compatibility"\n'
        )
        (self.project / "main.tscn").write_text(
            "[gd_scene load_steps=2 format=3]\n"
            '[ext_resource path="res://main.gd" type="Script" id="1"]\n'
            '[node name="Test" type="ColorRect"]\n'
            'offset_right=160.0\noffset_bottom=90.0\nscript=ExtResource("1")\n'
        )
        (self.project / "main.gd").write_text(
            "extends ColorRect\nvar i = 0\nfunc _process(_delta):\n"
            "    color = Color.RED if i == 0 else Color.BLUE\n    i += 1\n"
        )
        self.options[-1] = os.environ["GODOT_BIN"]
        self.check_order()
        self.cli("render", *self.options, "--godot-format", "avi")
        self.cli("review")
