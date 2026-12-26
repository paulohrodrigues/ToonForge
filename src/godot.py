"""Optional Godot 4 Movie Maker source for the shared MP4 encoder."""

import subprocess
from pathlib import Path

from PIL import Image

from render import require


def configure(parser):
    parser.add_argument(
        "--godot", type=Path, metavar="PROJETO", help="Pasta com project.godot"
    )
    parser.add_argument(
        "--godot-bin", metavar="EXECUTÁVEL", help="Godot 4 (padrão: godot)"
    )
    parser.add_argument(
        "--godot-format",
        choices=("png", "avi"),
        help="Captura temporária (padrão: png)",
    )


def record(options, folder, size, fps, total):
    project, executable, fmt = options
    project = project.resolve()
    require((project / "project.godot").is_file(), f"Falta project.godot em {project}")
    target = folder.resolve() / f"frame.{fmt}"
    width, height = size
    args = [
        executable,
        "--path",
        str(project),
        "--write-movie",
        str(target),
        "--fixed-fps",
        str(fps),
        "--quit-after",
        str(total),
        "--resolution",
        f"{width}x{height}",
    ]
    # A GDScript error may still result in exit status zero and a blank movie.
    with (folder / "godot.log").open("w+", encoding="utf8", errors="replace") as log:
        result = subprocess.run(args, stderr=log, check=False)
        log.seek(0)
        for line in log:
            require("ERROR:" not in line, f"Godot: {line.strip()}")
        result.check_returncode()
    if fmt == "avi":
        require(target.is_file(), "Godot não produziu o AVI")
        return ["-i", str(target)]
    images = sorted(target.parent.glob("frame*.png"))
    require(len(images) == total, f"Godot gerou {len(images)} de {total} quadros")
    for index, image in enumerate(images):
        require(
            image.name == f"frame{index:08d}.png",
            f"Sequência interrompida no quadro {index}",
        )
        with Image.open(image) as frame:
            require(frame.size == size, f"Resolução incorreta no quadro {index}")
    return ["-framerate", str(fps), "-i", str(target.parent / "frame%08d.png")]
