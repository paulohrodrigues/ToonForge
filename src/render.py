"""Deterministic frame-based 2D compositor."""

import io
import json
import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path

import imageio_ffmpeg
import resvg_py
from PIL import Image, ImageColor, ImageDraw, ImageFont


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def video(v):
    w, h, fps = (v[k] for k in ("width", "height", "fps"))
    require(
        all(type(x) is int for x in (w, h, fps))
        and 2 <= w <= 8192
        and 2 <= h <= 8192
        and not (w % 2 or h % 2)
        and 1 <= fps <= 120,
        "Resolução par de 2 a 8192 e fps inteiro de 1 a 120",
    )
    return w, h, fps


def asset(root, name):
    path = (root / name).resolve()
    require(
        path.is_relative_to(root.resolve()) and path.is_file(),
        f"Arquivo inválido: {name}",
    )
    return path


def open_art(path):
    if path.suffix.lower() != ".svg":
        return Image.open(path)
    raw = path.read_text(encoding="utf8")
    require("<!DOCTYPE" not in raw and "<!ENTITY" not in raw, "SVG com DTD")
    try:
        tree = ET.fromstring(raw)
    except ET.ParseError as err:
        raise ValueError(f"SVG inválido: {path}") from err
    for node in tree.iter():
        for name, value in node.attrib.items():
            if name.split("}")[-1] == "href":
                require(value.startswith("#"), "SVG deve ser autocontido")
    png = resvg_py.svg_to_bytes(
        svg_string=raw,
        skip_system_fonts=True,
        font_files=[str(Path(__file__).with_name("DejaVuSans.ttf"))],
    )
    return Image.open(io.BytesIO(png))


def prepare(root, layer, frames):
    kind = layer["type"]
    if kind in ("image", "sequence"):
        names = [layer["src"]] if kind == "image" else layer["files"]
        require(
            isinstance(names, list)
            and (
                len(names) == (1 if kind == "image" else frames)
                or (kind == "sequence" and layer.get("loop") is True and len(names) > 0)
            ),
            "A sequência deve ter uma imagem por quadro",
        )
        sources = [asset(root, name) for name in names]
        for path in set(sources):
            with open_art(path) as img:
                img.verify()
        layer["_sources"] = sources
    else:
        require(kind in ("ellipse", "rect", "text"), f"Camada desconhecida: {kind}")
        color = ImageColor.getcolor(layer["color"], "RGBA")
        if kind == "text":
            font = ImageFont.truetype(
                str(Path(__file__).with_name("DejaVuSans.ttf")),
                size=layer.get("size", 36),
            )
            text = layer["text"]
            x, y, r, b = font.getbbox(text)
            img = Image.new("RGBA", (r - x + 4, b - y + 4))
            ImageDraw.Draw(img).text((2 - x, 2 - y), text, font=font, fill=color)
        else:
            w, h = layer["size"]
            require(0 < w <= 8192 and 0 < h <= 8192, "Tamanho inválido")
            img = Image.new("RGBA", (w, h))
            draw = ImageDraw.Draw(img)
            shape = draw.ellipse if kind == "ellipse" else draw.rectangle
            shape((0, 0, w - 1, h - 1), fill=color)
        layer["_img"] = img
    prev = -1
    require(layer["keys"], "Defina ao menos uma pose")
    for key in layer["keys"]:
        t, x, y, scale, _angle, opacity = key
        require(
            type(t) is int
            and prev < t < frames
            and (prev >= 0 or t == 0)
            and all(math.isfinite(n) for n in key)
            and 0 < scale <= 16
            and 0 <= opacity <= 1,
            f"Pose inválida: {key}",
        )
        prev = t
    require(
        layer.get("ease", "smooth") in ("smooth", "linear", "hold"), "Curva inválida"
    )


def pose(layer, frame):
    keys = layer["keys"]
    left = keys[0]
    for right in keys[1:]:
        if frame < right[0]:
            u = (frame - left[0]) / (right[0] - left[0])
            ease = layer.get("ease", "smooth")
            if ease == "smooth":
                u = u * u * (3 - 2 * u)
            if ease == "hold":
                u = 0
            return [a + (b - a) * u for a, b in zip(left[1:], right[1:])]
        left = right
    return left[1:]


def composite(shot, frame, size, ratio):
    canvas = Image.new("RGBA", size, shot["background"])
    for layer in shot["layers"]:
        x, y, scale, angle, opacity = pose(layer, frame)
        if opacity == 0:
            continue
        if "_sources" in layer:
            sources = layer["_sources"]
            path = sources[frame % len(sources)]
            if layer.get("_last") != path:
                with open_art(path) as src:
                    layer["_img"] = src.convert("RGBA")
                layer["_last"] = path
        img = layer["_img"]
        dims = tuple(max(1, round(k * scale * ratio)) for k in img.size)
        require(math.prod(dims) <= 67108864, "Camada ampliada demais")
        if dims != img.size:
            img = img.resize(dims, Image.Resampling.LANCZOS)
        if angle:
            img = img.rotate(-angle, Image.Resampling.BICUBIC, expand=True)
        if opacity != 1:
            img = img.copy()
            img.putalpha(img.getchannel("A").point(lambda a, alpha=opacity: a * alpha))
        canvas.alpha_composite(
            img, (round(x * ratio - img.width / 2), round(y * ratio - img.height / 2))
        )
    return canvas.convert("RGB")


def run(root, output, timeline=None, preview=False, godot_source=None):
    load = lambda name: json.loads((root / name).read_text(encoding="utf8"))
    w, h, fps = video(load("bible/show.json")["video"])
    ratio = min(1, 800 / w) if preview else 1
    size = tuple(max(2, round(k * ratio / 2) * 2) for k in (w, h))
    plan = load(timeline or "timeline.json")
    shots = plan["shots"]
    require(shots, "Adicione planos à timeline")
    mouths = {}
    if "sound" in plan:
        from studio_audio import verify

        mouths = verify(timeline.parent, fps, plan)
    total = 0
    ids = set()
    for shot in shots:
        ident = shot["id"]
        require(ident and ident not in ids, f"Plano repetido ou vazio: {ident}")
        ids.add(ident)
        count = shot["frames"]
        require(type(count) is int and count > 0, f"Duração inválida em {ident}")
        if godot_source:
            total += count
            continue
        ImageColor.getrgb(shot["background"])
        for layer in shot["layers"]:
            if layer["type"] == "mouth":
                poses = layer["poses"]
                require("X" in poses, "Falta a boca de repouso X")
                actor = layer["speaker"]
                require(actor in mouths, f"Sem trilha para {actor}. Rode TF mix.")
                required = set(mouths[actor][total : total + count]) - set(poses)
                require(
                    not required or "open" in poses,
                    f"Bocas ausentes de {actor}: {sorted(required)}",
                )
                layer["type"] = "sequence"
                layer["files"] = [
                    poses.get(
                        v, poses.get("open", poses["X"]) if v != "X" else poses["X"]
                    )
                    for v in mouths[actor][total : total + count]
                ]
            prepare(root, layer, count)
        total += count
    audio = asset(root, plan["audio"]) if plan.get("audio") else None
    if audio:
        require(audio.suffix.lower() == ".wav", "Use uma mixagem WAV")
        import wave

        with wave.open(str(audio)) as stream:
            require(stream.getnframes() > 0, "WAV vazio")
    print(
        f"{len(shots)} planos, {total} quadros, {total / fps:.3f}s, {size[0]}x{size[1]}"
    )
    if not output:
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        movie = Path(tmp) / "movie.mp4"
        cmd = [ff, "-v", "error", "-xerror"]
        if godot_source:
            from godot import record

            cmd += record(godot_source, Path(tmp), size, fps, total)
        else:
            cmd += [
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{size[0]}x{size[1]}",
                "-r",
                str(fps),
                "-i",
                "pipe:0",
            ]
        # Movie Maker includes its own audio. Only use the production's WAV.
        if audio:
            cmd += ["-i", str(audio)]
        cmd += ["-map", "0:v:0"]
        if audio:
            cmd += [
                "-map",
                "1:a:0",
                "-af",
                f"aresample=48000,apad,atrim=end_sample={round(total * 48000 / fps)}",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        if "sound" in plan:
            from studio_audio import receipt

            cmd += ["-metadata", "comment=" + receipt(plan["sound"])]
        cmd += [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            str(movie),
        ]
        if godot_source:
            subprocess.run(cmd, check=True)
            with closing(imageio_ffmpeg.read_frames(str(movie))) as frames:
                info = next(frames)
                require(
                    info["size"] == size and abs(info["fps"] - fps) < 0.01,
                    "Resolução ou fps da Godot diverge da bíblia",
                )
        else:
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                with proc.stdin:
                    for shot in shots:
                        for frame in range(shot["frames"]):
                            proc.stdin.write(
                                composite(shot, frame, size, ratio).tobytes()
                            )
                require(proc.wait() == 0, "Falha no FFmpeg")
        decoded = subprocess.run(
            [
                ff,
                "-v",
                "error",
                "-xerror",
                "-i",
                str(movie),
                "-progress",
                "pipe:1",
                "-f",
                "null",
                "-",
            ],
            check=True,
            stdout=subprocess.PIPE,
            text=True,
        )
        counts = [
            int(l.split("=")[1])
            for l in decoded.stdout.splitlines()
            if l.startswith("frame=")
        ]
        require(counts and counts[-1] == total, "Duração do vídeo diverge da timeline")
        if godot_source:
            require(
                load(timeline) == plan
                and video(load("bible/show.json")["video"]) == (w, h, fps),
                "Montagem alterada durante a captura",
            )
            if "sound" in plan:
                verify(timeline.parent, fps, plan)
        if audio:
            from studio_audio import inspect_audio

            inspect_audio(movie, True, total, fps)
        movie.replace(output)
    print(output)
