"""Editable production brief, portable snapshots and plain text summaries."""

import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import render

DOC = Path("bible/show.json")
QUESTIONS = {
    "title": ("Título", "Qual é o nome provisório?"),
    "universe": ("Universo", "Como imagina esse universo? Onde e quando se passa?"),
    "rules": ("Regras", "O que é possível ou proibido nesse mundo?"),
    "story": ("História", "Qual é a premissa, o conflito e o desfecho imaginado?"),
    "audience": ("Público", "Para quem é o desenho? Qual gênero e tom?"),
    "cast": ("Elenco", "Quem conduz a história? O que deseja e quem se opõe?"),
    "characters": (
        "Modelo dos personagens",
        "Quais proporções, traços e expressões imagina?",
    ),
    "style": ("Arte", "Como imagina a técnica, as cores, a luz e os cenários?"),
    "motion": ("Movimento", "Que ritmo, enquadramentos e atuação quer explorar?"),
    "sound": ("Som", "Quais idiomas, vozes, ambientes ou silêncios imagina?"),
    "format": ("Distribuição", "Em qual tela será exibido e com que duração?"),
    "constraints": (
        "Restrições",
        "Há referências, limites de custo ou temas a evitar?",
    ),
}
SERIES = {
    "arc": (
        "Temporadas",
        "Histórias independentes ou contínuas? Qual o arco da temporada?",
    )
}
DEFAULT = {"width": 1920, "height": 1080, "fps": 24}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def atomic(path, text):
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf8"
    ) as f:
        f.write(text)
    os.replace(f.name, path)


def validate_show(data):
    if (
        data["mode"] not in ("series", "single")
        or not isinstance(data["title"], str)
        or not data["title"].strip()
    ):
        raise ValueError("Informe title e mode (series ou single)")
    render.video(data["video"])


def fields(mode):
    return QUESTIONS | (SERIES if mode == "series" else {})


def questionnaire(data):
    if not data:
        while True:
            mode = input("1. Série   2. Animação avulsa [2] ").strip() or "2"
            if mode in ("1", "2"):
                break
        data = {"mode": "series" if mode == "1" else "single", "video": DEFAULT.copy()}
    print("Enter mantém a resposta ou deixa a decisão em aberto.")
    for key, (_, question) in fields(data["mode"]).items():
        old = data.get(key, "")
        value = input(question + (f" [{old}]" if old else "") + " ").strip()
        data[key] = value or old or ("Sem título" if key == "title" else "")
    v = data["video"]
    while True:
        spec = input(
            f"Resolução e fps [{v['width']}x{v['height']}@{v['fps']}] "
        ).strip()
        if not spec:
            break
        try:
            w, h, fps = map(int, spec.lower().replace("@", "x").split("x"))
            video = {"width": w, "height": h, "fps": fps}
            render.video(video)
            data["video"] = video
            break
        except ValueError:
            print("Exemplo válido: 1080x1920@30")
    return data


def record(data):
    validate_show(data)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    history = DOC.parent / "history"
    save(history / f"{stamp}.json", data)
    atomic(DOC, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    v = data["video"]
    mode = "Série" if data["mode"] == "series" else "Animação avulsa"
    md = f"# {data['title']}\n\nPrévia de trabalho · {mode} · {v['width']}×{v['height']} · {v['fps']} fps\n"
    for key, (label, _) in fields(data["mode"]).items():
        if key != "title":
            md += f"\n## {label}\n\n{data.get(key) or '_Em aberto_'}\n"
    atomic(DOC.parent / "preview.md", md)
    print(md)
    print("Prévia em bible/preview.md · Atualize com TF revise")
