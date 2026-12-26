"""Compare the same character views across two static artwork revisions."""

import json
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

VIEWS = (
    "frente",
    "tres-quartos-direita",
    "perfil-direito",
    "costas",
    "perfil-esquerdo",
    "tres-quartos-esquerda",
)


def register(commands):
    parser = commands.add_parser("cast-review", help="Comparar vistas do elenco")
    parser.add_argument("current", type=Path, help="Pasta com um diretório por modelo")
    parser.add_argument("--before", required=True, type=Path, help="Versão anterior")
    parser.add_argument(
        "--band",
        nargs=2,
        type=int,
        default=(0, 100),
        metavar=("INÍCIO", "FIM"),
        help="Faixa vertical em porcentagem",
    )
    parser.add_argument(
        "--views", nargs="+", default=VIEWS, help="Nomes dos PNG sem extensão"
    )


def models(root):
    if not root.is_dir():
        raise ValueError(f"Pasta de elenco ausente: {root}")
    return {
        p.name: p / "turnaround" if (p / "turnaround").is_dir() else p
        for p in root.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    }


def read_pose(path):
    if path is None or not path.is_file():
        return None, "ausente"
    try:
        with Image.open(path, formats=["PNG"]) as source:
            im = source.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError):
        return None, "PNG ilegível"
    bounds = im.getbbox()
    if not bounds:
        return None, "vazio"
    x, y, right, bottom = bounds
    touching = not x or not y or right == im.width or bottom == im.height
    return im, "toca a borda" if touching else None


def panel(name, pairs, index, band):
    width = 480
    canvas = Image.new("RGB", (width * len(pairs), 680), "#f7eedb")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(Path(__file__).with_name("DejaVuSans.ttf")), 21)
    draw.text((20, 12), name, "#222735", font)
    rows = []
    for col, (view, paths) in enumerate(pairs):
        left = col * width
        draw.text((left + width // 2, 65), view, "#222735", font, anchor="mm")
        row = {"view": view, "issues": [], "changed": None}
        poses = [read_pose(path) for path in paths]
        old, new = (pose[0] for pose in poses)
        # Remove only padding shared by both views, retaining scale and offsets.
        shared = None
        if old is not None and new is not None and old.size == new.size:
            shared = ImageChops.lighter(
                old.getchannel("A"), new.getchannel("A")
            ).getbbox()

        for side, label in enumerate(("Antes", "Agora")):
            im, issue = poses[side]
            x = left + side * 240 + 120
            if issue:
                row["issues"].append(f"{label}: {issue}")
            color = "#a3322c" if issue else "#21746d"
            draw.text((x, 103), label, color, font, anchor="mm")
            if issue:
                draw.text((x, 651), issue, color, font, anchor="mm")
            if im is None:
                continue
            top = im.height * band[0] // 100
            bottom = (im.height * band[1] + 99) // 100
            x0, x1 = (shared[0], shared[2]) if shared else (0, im.width)
            crop = im.crop((x0, top, x1, bottom))
            crop.thumbnail((236, 494), Image.Resampling.LANCZOS)
            canvas.paste(crop, (x - crop.width // 2, 378 - crop.height // 2), crop)
        if old is not None and new is not None:
            if old.size != new.size:
                row["issues"].append("dimensões diferentes")
            else:
                diff = ImageChops.difference(old, new).getbbox(alpha_only=False)
                row["changed"] = bool(diff)
                row["diff_box"] = diff
                if diff and (diff[1] < top or diff[3] > bottom):
                    row["issues"].append("alteração fora da faixa")
        rows.append(row)
    filename = f"panel-{index:03}.png"
    return canvas, {"model": name, "file": filename, "views": rows}


def run(args):
    start, end = args.band
    if not 0 <= start < end <= 100:
        raise ValueError("Faixa inválida. Use 0 <= início < fim <= 100.")
    if len(set(args.views)) != len(args.views) or any(
        not v or "/" in v or "\\" in v or v in (".", "..") for v in args.views
    ):
        raise ValueError("Use nomes de vistas distintos e sem caminhos.")
    if args.current.samefile(args.before):
        raise ValueError("Escolha duas versões diferentes.")
    old, new = models(args.before), models(args.current)
    if not old or not new:
        raise ValueError("Cada versão precisa de ao menos um modelo.")
    root = Path("exports/cast-review")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=root, prefix="review-"))
    report = {
        "before": str(args.before),
        "current": str(args.current),
        "band": args.band,
        "panels": [],
    }
    count = 0
    for name in sorted(old.keys() | new.keys()):
        for offset in range(0, len(args.views), 3):
            pairs = [
                (v, [m[name] / (v + ".png") if name in m else None for m in (old, new)])
                for v in args.views[offset : offset + 3]
            ]
            image, page = panel(name, pairs, len(report["panels"]) + 1, args.band)
            image.save(out / page["file"])
            report["panels"].append(page)
            count += sum(bool(row["issues"]) for row in page["views"])
    (out / "inspection.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Revisão visual pendente em {out}")
    if count:
        raise ValueError(f"{count} vista(s) com alertas. Confira {out}/inspection.json")
