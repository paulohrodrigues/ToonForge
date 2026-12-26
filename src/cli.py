"""Project-local ToonForge commands."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
import board
import cast_review
import godot
import render
import studio_audio
import voice_lab
from brief import (
    DEFAULT,
    DOC,
    atomic,
    fields,
    questionnaire,
    read,
    record,
    save,
    validate_show,
)


def slug(value):
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", value):
        raise ValueError("Use a-z, 0-9, - ou _ para identificadores.")
    return value


def setup():
    for source in [
        BASE / "studio/AGENTS.md",
        *sorted((BASE / "studio/agents").glob("*.toml")),
    ]:
        dest = (
            Path("AGENTS.md")
            if source.suffix == ".md"
            else Path(".codex/agents") / source.name
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() or dest.is_symlink():
            print("Preservado", dest)
        else:
            shutil.copyfile(source, dest)
    for target in (".agents/skills", ".claude/skills"):
        for skill in sorted((BASE / "skills").iterdir()):
            dest = Path(target) / skill.name
            if dest.exists():
                print("Preservado", dest)
            else:
                shutil.copytree(skill, dest)


def unit(root, title):
    root.mkdir()
    for name in ("storyboard", "animation", "audio", "review"):
        (root / name).mkdir()
    (root / "outline.md").write_text(
        f"# {title}\n\n## Premissa\n\n## Cenas e diálogos\n"
    )
    save(root / "timeline.json", {"shots": []})


def init(source):
    if DOC.exists():
        raise ValueError("Projeto existente. Use TF revise.")
    data = read(source) if source else questionnaire({})
    data.setdefault("video", DEFAULT.copy())
    validate_show(data)
    single = data["mode"] == "single"
    if single and Path("film").exists():
        raise ValueError("A pasta film já existe")
    for name in (
        "writing",
        "design/characters",
        "design/locations",
        "design/props",
        "assets",
        "exports",
    ):
        Path(name).mkdir(parents=True, exist_ok=True)
    if single:
        unit(Path("film"), data["title"])
    else:
        Path("seasons").mkdir(exist_ok=True)
    record(data)
    print("TF script roteiro.md" if single else "TF season 1  →  TF episode 1 1")


def number(value):
    n = int(value)
    if not 1 <= n <= 9999:
        raise argparse.ArgumentTypeError("Use 1 a 9999")
    return n


def target(show, ids):
    if show["mode"] == "single" and not ids:
        return Path("film"), "film"
    if show["mode"] == "series" and len(ids) == 2:
        season, episode = ids
        code = f"s{season:02}e{episode:02}"
        return Path(f"seasons/s{season:02}/episodes") / code, code
    raise ValueError("Indique TEMPORADA EPISÓDIO apenas em séries.")


def revise(args, show):
    if args.changes:
        for field in args.changes:
            key, sep, val = field.partition("=")
            if not sep or key not in fields(show["mode"]):
                raise ValueError(
                    "Use campo=valor. Campos: " + ", ".join(fields(show["mode"]))
                )
            show[key] = val
    elif not args.sync:
        questionnaire(show)
    record(show)


def create(kind, ident):
    validate_show(read(DOC))
    if kind == "character":
        root = Path("design/characters") / ident
        root.mkdir()
        save(
            root / "model.json",
            {
                "id": ident,
                "name": ident,
                "goal": "",
                "conflict": "",
                "relationships": [],
                "silhouette": "",
                "palette": [],
                "proportions": "",
                "voice": "",
                "poses": [],
            },
        )
        for name in ("turnaround", "expressions", "rig"):
            (root / name).mkdir()
    print(root)


def production(args):
    if not DOC.exists():
        if args.cmd == "status":
            print("Comece com TF init")
            return
        raise ValueError("Comece com TF init")
    show = read(DOC)
    validate_show(show)
    if args.cmd == "revise":
        revise(args, show)
    elif args.cmd == "status":
        print(show["title"], show["mode"])
        print(
            "Em aberto:",
            ", ".join(k for k in fields(show["mode"]) if not show.get(k)) or "—",
        )
        for model in sorted(Path("design/characters").glob("*/model.json")):
            print(model.parent, read(model)["name"])
        for season in sorted(Path("seasons").glob("s*/arc.md")):
            print(season.parent)
        for ep in [
            Path("film/timeline.json"),
            *sorted(Path("seasons").glob("s*/episodes/*/timeline.json")),
        ]:
            if ep.exists():
                print(
                    ep.parent,
                    "roteiro" if (ep.parent / "script.md").exists() else "sem roteiro",
                    len(read(ep)["shots"]),
                    "planos",
                )
    elif args.cmd == "cast-review":
        cast_review.run(args)
    elif args.cmd == "character":
        create(args.cmd, args.id)
    elif args.cmd == "season":
        if show["mode"] != "series":
            raise ValueError("Produção avulsa. Use film/")
        root = Path(f"seasons/s{args.season:02}")
        root.mkdir()
        (root / "episodes").mkdir()
        (root / "arc.md").write_text(
            f"# Temporada {args.season}\n\n## Arco\n\n## Continuidade\n"
        )
        print(root)
    else:
        root, code = target(show, args.ids)
        if args.cmd == "episode":
            if not root.parent.is_dir():
                raise ValueError("Crie a temporada com TF season N")
            unit(root, code)
            print(root)
            return
        path = root / "timeline.json"
        if not path.is_file():
            raise ValueError(f"Crie {code} primeiro com TF episode TEMPORADA EPISÓDIO")
        if args.cmd in ("sound", "cue", "mix", "take"):
            studio_audio.execute(root, show, args)
            return
        if args.cmd == "board":
            board.compile_board(root, show, args.apply)
            return
        if args.cmd == "review":
            board.review(root, Path("exports") / f"{code}-render.mp4", show)
            return
        if args.cmd == "shot":
            plan = read(path)
            if any(shot["id"] == args.name for shot in plan["shots"]):
                raise ValueError("Identificador de plano repetido")
            v = show["video"]
            w, h = v["width"], v["height"]
            if args.image:
                src = render.asset(Path.cwd(), args.image)
                with render.open_art(src) as im:
                    scale = min(w / im.width, h / im.height)
                layer = {
                    "type": "image",
                    "src": str(src.relative_to(Path.cwd())),
                    "keys": [[0, w / 2, h / 2, scale, 0, 1]],
                }
            else:
                layer = {
                    "type": "text",
                    "text": args.caption or args.name,
                    "size": max(1, min(w, h) // 16),
                    "color": "#fff2ce",
                    "keys": [[0, w / 2, h / 2, 1, 0, 1]],
                }
            plan["shots"].append(
                {
                    "id": args.name,
                    "frames": args.frames or v["fps"] * 3,
                    "background": "#141c36",
                    "layers": [layer],
                }
            )
            render.prepare(Path.cwd(), dict(layer), plan["shots"][-1]["frames"])
            atomic(path, json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
            print(path)
            return
        if args.cmd == "script":
            script = args.file.read_text(encoding="utf8")
            if not script.strip():
                raise ValueError("Roteiro vazio")
            with (root / "script.md").open("x", encoding="utf8") as f:
                f.write(script)
            print(root / "script.md")
            return
        output = (
            None if args.cmd == "check" else Path("exports") / f"{code}-{args.cmd}.mp4"
        )
        source = None
        if args.cmd == "render":
            if args.godot:
                source = (
                    args.godot,
                    args.godot_bin or "godot",
                    args.godot_format or "png",
                )
            elif args.godot_bin or args.godot_format:
                raise ValueError("Informe --godot PROJETO")
        render.run(Path.cwd(), output, path, args.cmd == "preview", source)


def main():
    cli = argparse.ArgumentParser(
        prog="TF", description="ToonForge · estúdio de animação"
    )
    cli.add_argument("--version", action="version", version="ToonForge 0.3.0")
    cmds = cli.add_subparsers(required=True, dest="cmd")
    for cmd, desc in {
        "setup": "Instalar skills ausentes",
        "studio": "Abrir o estúdio no Codex",
        "doctor": "Verificar dependências",
        "demo": "Gerar vinheta de exemplo",
        "status": "Listar produção e pendências",
    }.items():
        cmds.add_parser(cmd, help=desc)
    cmds.add_parser("init", help="Iniciar produção").add_argument(
        "--from", dest="source", type=Path
    )
    rev = cmds.add_parser("revise", help="Atualizar prévia e salvar histórico")
    group = rev.add_mutually_exclusive_group()
    group.add_argument("--set", action="append", dest="changes", metavar="campo=valor")
    group.add_argument(
        "--sync", action="store_true", help="Regerar a prévia do show.json"
    )
    cast_review.register(cmds)
    cmds.add_parser("character", help="Criar ficha de personagem").add_argument(
        "id", type=slug
    )
    cmds.add_parser("season", help="Criar temporada").add_argument(
        "season", type=number
    )
    for cmd, desc in {
        "episode": "Criar episódio",
        "board": "Montar diálogos do roteiro",
        "review": "Conferir MP4 e extrair quadros",
        "shot": "Adicionar plano ao animatic",
        "script": "Importar roteiro",
        "check": "Validar montagem",
        "render": "Exportar MP4",
        "preview": "Gerar animatic",
    }.items():
        p = cmds.add_parser(cmd, help=desc)
        if cmd == "render":
            godot.configure(p)
        if cmd == "board":
            p.add_argument("--apply", action="store_true")
        if cmd == "shot":
            p.add_argument("name", type=slug)
            p.add_argument("--frames", type=number)
            source = p.add_mutually_exclusive_group()
            source.add_argument("--image", type=Path)
            source.add_argument("--caption")
        if cmd == "script":
            p.add_argument("file", type=Path)
        p.add_argument(
            "ids",
            nargs=2 if cmd == "episode" else "*",
            type=number,
            metavar="N",
            help="temporada e episódio em séries",
        )
    studio_audio.configure(cmds, slug, number)
    voice_lab.configure(cmds, slug)
    args = cli.parse_args()
    if args.cmd == "voice-lab":
        return voice_lab.run(args, slug)
    if args.cmd in ("voice", "library"):
        studio_audio.register(args)
    elif args.cmd == "studio":
        if not shutil.which("codex"):
            raise ValueError(
                "Abra a pasta no Codex ou instale e autentique o Codex CLI."
            )
        os.execlp(
            "codex",
            "codex",
            "Atue como coordenação do ToonForge. Leia AGENTS.md e use a skill toonforge-studio. Retome a produção a partir dos arquivos ou comece perguntando pela minha ideia. Aguarde a minha direção antes de criar a história.",
        )
    elif args.cmd == "doctor":
        subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-version"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        print(
            "Python",
            sys.version.split()[0],
            "Pillow",
            Image.__version__,
            "FFmpeg",
            imageio_ffmpeg.get_ffmpeg_version(),
        )
    elif args.cmd == "setup":
        setup()
    elif args.cmd == "init":
        init(args.source)
    elif args.cmd == "demo":
        render.run(BASE / "examples", Path("exports/demo.mp4"))
    else:
        production(args)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        EOFError,
        RuntimeError,
        subprocess.TimeoutExpired,
        StopIteration,
        subprocess.CalledProcessError,
    ) as error:
        sys.exit(f"ToonForge: {error}")
