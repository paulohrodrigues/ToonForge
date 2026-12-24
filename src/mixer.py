"""Stereo PCM mixer. Time positions are absolute video frame boundaries."""

import json
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from brief import read
from render import asset, require
from studio_audio import BEDS, SPEECH, file_hash, schedule, signature, wav, write

RATE = 48000
BLOCK = RATE * 5


def sample(frame, fps):
    return (frame * RATE + fps // 2) // fps


def decode(path, room):
    wav(path)
    raw = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-f",
            "wav",
            "-i",
            str(path),
            "-t",
            str((room + RATE) / RATE),
            "-ac",
            "2",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        check=True,
    )
    data = np.frombuffer(raw.stdout, dtype="<f4").reshape(-1, 2)
    require(len(data) > 0 and np.isfinite(data).all(), f"Áudio inválido: {path}")
    return data


def mouth(path, clip, fps, start, rhubarb):
    count = math.ceil(len(clip) * fps / RATE)
    if rhubarb:
        result = subprocess.run(
            [str(rhubarb.resolve()), "-r", "phonetic", "-f", "json", str(path)],
            check=True,
            stdout=subprocess.PIPE,
            timeout=300,
        )
        keys = ["X"] * count
        for part in json.loads(result.stdout)["mouthCues"]:
            value = part["value"]
            require(value in set("ABCDEFGHX"), "Visema desconhecido")
            a, b = (
                max(0, min(count, round(part[name] * fps))) for name in ("start", "end")
            )
            require(a <= b, "Tempo de boca inválido")
            keys[a:b] = [value] * (b - a)
        return keys
    levels = []
    for i in range(count):
        a, b = (sample(start + j, fps) - sample(start, fps) for j in (i, i + 1))
        chunk = clip[a:b]
        levels.append(float(np.sqrt(np.mean(chunk**2))) if len(chunk) else 0)
    ref = max(0.01, max(levels))
    return [
        "X"
        if v < max(0.002, ref * 0.045)
        else "B"
        if v < ref * 0.32
        else "C"
        if v < ref * 0.70
        else "D"
        for v in levels
    ]


def fade_edges(data, offset, length, fade):
    if not fade:
        return
    indexes = np.arange(offset, offset + len(data))
    data *= np.minimum(1, np.minimum(indexes, length - 1 - indexes) / fade)[:, None]


def mix(root, plan, fps, total, cues, rhubarb):
    length = sample(total, fps)
    signed = signature(root, fps, plan, cues)
    dest = root / "audio"
    require(length * 4 < 4294967200, "Mix excede o limite WAV PCM. Divida a unidade.")
    require(dest.resolve().is_relative_to(Path.cwd()), "Pasta de áudio externa")
    require(
        shutil.disk_usage(dest).free > length * 12 + 2**20,
        "Espaço insuficiente para a mixagem",
    )
    ranges = {}
    lips = {}
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        tmp = Path(tmp)
        master = np.memmap(tmp / "stereo", dtype="<f4", mode="w+", shape=(length, 2))
        # Combine voice windows before applying one envelope to each bed.
        duck = np.ones(total, dtype=np.float32)
        points = np.arange(total) * RATE / fps
        for c in sorted(cues, key=lambda x: x["role"] in BEDS):
            path = asset(Path.cwd(), c["file"])
            at = c["start"]
            first = sample(at, fps)
            room = sample(at + c["frames"], fps) - first
            clip = decode(path, room)
            n = room if c.get("loop") else min(room, len(clip))
            if c["role"] in SPEECH:
                require(
                    len(clip) <= room + 1,
                    f"{c['id']}: fala excede o plano. Ajuste a tomada ou a duração.",
                )
                require(np.max(np.abs(clip)) > 0.0001, f"{c['id']}: voz silenciosa")
                speaker = c["speaker"]
                for a, b in ranges.setdefault(speaker, []):
                    require(
                        b <= first or first + n <= a, f"Falas simultâneas de {speaker}"
                    )
                ranges[speaker].append((first, first + n))
                shapes = mouth(path, clip[:n], fps, at, rhubarb)[: c["frames"]]
                track = lips.setdefault(speaker, ["X"] * total)
                track[at : at + len(shapes)] = shapes
                duck[at : at + len(shapes)] = 0.32
            gain = 10 ** (c.get("db", 0) / 20)
            fade = sample(c.get("fade", 0), fps)
            fade = min(fade, n // 2)
            for offset in range(0, n, BLOCK):
                stop = min(offset + BLOCK, n)
                chunk = clip[np.arange(offset, stop) % len(clip)] * gain
                fade_edges(chunk, offset, n, fade)
                if c["role"] in BEDS and lips:
                    chunk *= np.interp(first + np.arange(offset, stop), points, duck)[
                        :, None
                    ]
                master[first + offset : first + stop] += chunk
        peak = 0.0
        for i in range(0, length, BLOCK):
            peak = max(peak, float(np.max(np.abs(master[i : i + BLOCK]))))
        require(peak >= 1 / 32767 and math.isfinite(peak), "Mix sem sinal ou inválida")
        gain = min(1, 0.89 / peak)
        with wave.open(str(tmp / "mix.wav"), "wb") as f:
            f.setparams((2, 2, RATE, 0, "NONE", ""))
            for i in range(0, length, BLOCK):
                f.writeframesraw(
                    np.rint(master[i : i + BLOCK] * gain * 32767)
                    .astype("<i2")
                    .tobytes()
                )
        del master
        write(tmp / "mouth.json", lips)
        (tmp / "stereo").unlink()
        current = read(root / "timeline.json")
        require(
            current == plan and read(Path("bible/show.json"))["video"]["fps"] == fps,
            "Montagem alterada durante a mixagem",
        )
        sheet = root / "audio/cues.json"
        _, updated = schedule(root, fps, current, read(sheet) if sheet.exists() else [])
        require(
            signature(root, fps, current, updated) == signed,
            "Fontes alteradas durante a mixagem",
        )
        release = Path(tempfile.mkdtemp(prefix="mix-", dir=dest))
        for name in ("mix.wav", "mouth.json"):
            (tmp / name).replace(release / name)
        audio = release / "mix.wav"
        shapes = release / "mouth.json"
        plan["audio"] = str(audio)
        plan["sound"] = {
            "file": str(audio),
            "signature": signed,
            "sha256": file_hash(audio),
            "lips": str(shapes),
            "lips_sha256": file_hash(shapes),
            "samples": length,
            "peak": peak * gain,
            "attenuation_db": 20 * math.log10(gain),
            "method": "rhubarb" if rhubarb else "energy",
        }
        write(root / "timeline.json", plan)
        print(audio, length, "amostras, pico", round(peak * gain, 4))
