"""Timed dialogue boards and contact sheets from decoded deliveries."""

import json
import math
import re
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

import render
from brief import atomic, read

FONT = str(Path(__file__).with_name("DejaVuSans.ttf"))


def rows(script, fps):
    for line in script.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"\[([0-9]+(?:\.[0-9]+)?)s\]\s*(.*)", line)
        duration = None
        if match:
            duration = float(match[1])
            line = match[2]
        speaker, sep, text = line.partition(" — ")
        if not sep:
            if duration is None:
                continue
            text, speaker = line, ""
        if not text or (sep and not speaker):
            raise ValueError("Fala vazia")
        seconds = max(1.6, 0.55 + len(text) / 15) if duration is None else duration
        count = round(seconds * fps)
        render.require(0 < count <= fps * 3600, "Duração fora do intervalo")
        yield speaker, text, count


def compile_board(root, show, apply):
    script = (root / "script.md").read_text(encoding="utf8")
    w, h, fps = render.video(show["video"])
    shots = []
    total = 0
    notes = [
        "# Mapa de tempos",
        "",
        "Intervalos em quadros com fim exclusivo. Tempos de leitura estimados quando a duração não foi indicada.",
        "",
    ]
    for i, (speaker, text, count) in enumerate(rows(script, fps), 1):
        size = max(1, round(min(h / 19, w / 27)))
        font = ImageFont.truetype(FONT, size)
        lines = []
        for word in text.split():
            render.require(
                font.getlength(word) <= w * 0.88, f"Palavra longa demais no plano {i}"
            )
            if not lines or font.getlength(lines[-1] + " " + word) > w * 0.88:
                lines.append(word)
            else:
                lines[-1] += " " + word
        render.require(
            len(lines) <= 3, f"Divida a fala do plano {i} em trechos menores"
        )
        height = (len(lines) * 1.3 + 1.65) * size
        render.require(height < h, "Texto excede o quadro")
        top = h - height

        def layer(kind, color, size, y, **extra):
            return dict(
                type=kind,
                color=color,
                size=size,
                keys=[[0, w / 2, y, 1, 0, 1]],
                **extra,
            )

        layers = [layer("rect", "#0a142af2", [w, math.ceil(height)], h - height / 2)]
        if speaker:
            label = max(1, round(size * 0.61))
            render.require(
                ImageFont.truetype(FONT, label).getlength(speaker) < w * 0.95,
                "Nome longo demais",
            )
            layers.append(
                layer("text", "#ffcd70", label, top + size * 0.62, text=speaker)
            )
        for j, line in enumerate(lines):
            layers.append(
                layer("text", "#fff9eb", size, top + (1.78 + j * 1.3) * size, text=line)
            )
        shots.append(
            {
                "id": f"p{i:03}",
                "frames": count,
                "background": "#1d3051",
                "layers": layers,
            }
        )
        notes.append(f"- p{i:03} · [{total}, {total + count}) · {speaker} {text}")
        total += count
    render.require(shots, "Escreva NOME — fala ou [2s] ação em script.md")
    target = root / "storyboard/board.json"
    data = json.dumps({"shots": shots}, ensure_ascii=False, indent=2) + "\n"
    atomic(target, data)
    atomic(root / "storyboard/timing.md", "\n".join(notes) + "\n")
    if apply:
        path = root / "timeline.json"
        render.require(
            read(path) == {"shots": []}, f"Timeline ocupada. Proposta salva em {target}"
        )
        atomic(path, data)
    print(target, len(shots), "planos", total, "quadros")


def review(root, movie, show):
    plan = read(root / "timeline.json")
    w, h, fps = render.video(show["video"])
    total = sum(s["frames"] for s in plan["shots"])
    render.require(total > 0, "Timeline vazia")
    from studio_audio import check_receipt, inspect_audio, verify

    if "sound" in plan:
        verify(root, fps, plan)
        check_receipt(movie, plan["sound"])
    audio = inspect_audio(movie, plan.get("audio"), total, fps)
    marks = []
    start = 0
    for shot in plan["shots"]:
        marks.append((start + shot["frames"] // 2, shot["id"]))
        start += shot["frames"]
    reader = imageio_ffmpeg.read_frames(str(movie))
    folder = root / "review"
    folder.mkdir(exist_ok=True)
    try:
        meta = next(reader)
        render.require(
            meta["size"] == (w, h) and abs(meta["fps"] - fps) < 0.01,
            "Formato do vídeo diverge da bíblia",
        )
        count = 0
        pos = 0
        pages = []
        for index, buf in enumerate(reader):
            count += 1
            if pos >= len(marks) or index != marks[pos][0]:
                continue
            if pos % 12 == 0:
                sheet = Image.new("RGB", (960, 4 * 208), "#111827")
            frame = Image.frombytes("RGB", (w, h), buf)
            frame.thumbnail((318, 180))
            x, y = pos % 3 * 320, pos % 12 // 3 * 208
            sheet.paste(frame, (x + (320 - frame.width) // 2, y))
            ImageDraw.Draw(sheet).text(
                (x + 6, y + 182),
                f"{marks[pos][1]} · {index / fps:.2f} s",
                font=ImageFont.truetype(FONT, 15),
            )
            pos += 1
            if pos % 12 == 0 or pos == len(marks):
                pages.append(sheet.crop((0, 0, 960, y + 208)))
    finally:
        reader.close()
    render.require(count == total, "Duração do vídeo diverge da timeline")
    for n, sheet in enumerate(pages, 1):
        sheet.save(folder / f"sheet-{n:03}.png")
    atomic(
        folder / "inspection.json",
        json.dumps(
            {
                "frames": count,
                "audio": audio,
                "width": w,
                "height": h,
                "fps": fps,
                "pages": len(pages),
                "samples": marks,
            },
            indent=2,
        ),
    )
    print(folder, count, "quadros verificados", len(pages), "painéis")
