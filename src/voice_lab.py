"""Optional single-provider auditions, isolated from the production mix."""

import base64
import http.client
import io
import json
import os
import re
import wave
from pathlib import Path

from brief import read
from render import require

KEYS = {"elevenlabs": "ELEVENLABS_API_KEY", "gemini": "GEMINI_API_KEY"}
MODELS = {"elevenlabs": "eleven_v3", "gemini": "gemini-3.8-flash-tts"}
LAB = Path(".toonforge/voice-lab")


def configure(cmds, slug):
    p = cmds.add_parser(
        "voice-lab", help="Ensaiar dublagem (simulação local por padrão)"
    )
    p.add_argument("script", type=Path)
    p.add_argument("--provider", choices=KEYS, required=True)
    p.add_argument("--voices", type=Path, default=Path(".toonforge/lab-voices.json"))
    p.add_argument("--batch", type=slug, default="teste")
    p.add_argument(
        "--generate", action="store_true", help="Enviar ao provedor escolhido"
    )
    p.add_argument(
        "--allow-charges", action="store_true", help="Autorizar uso de créditos"
    )


def post(host, path, headers, data):
    # A single POST. Do not forward credentials on redirects or retry a charged request.
    conn = http.client.HTTPSConnection(host, timeout=90)
    try:
        conn.request(
            "POST",
            path,
            json.dumps(data).encode(),
            {"Content-Type": "application/json", **headers},
        )
        response = conn.getresponse()
        require(response.status == 200, f"HTTP {response.status}")
        return response.read()
    finally:
        conn.close()


def synthesize(provider, key, voice, line):
    if provider == "elevenlabs":
        tags = "".join(f"[{tag}] " for tag in line.get("tags", []))
        pcm = post(
            "api.elevenlabs.io",
            f"/v1/text-to-speech/{voice}?output_format=pcm_24000",
            {"xi-api-key": key},
            {
                "model_id": MODELS[provider],
                "text": tags + line["text"],
                "language_code": "pt",
            },
        )
    else:
        style = f"Português brasileiro. {line['accent']}. {line['direction']}"
        content = {
            "type": "text",
            "text": line["text"],
            "annotations": [{"type": "speech_metadata", "style": style}],
        }
        data = post(
            "generativelanguage.googleapis.com",
            "/v1beta/interactions",
            {"x-goog-api-key": key},
            {
                "model": MODELS[provider],
                "store": False,
                "input": [{"type": "user_input", "content": [content]}],
                "response_format": {"type": "audio"},
                "generation_config": {"speech_config": [{"voice": voice}]},
            },
        )
        blocks = [
            part["data"]
            for step in json.loads(data)["steps"]
            if step["type"] == "model_output"
            for part in step["content"]
            if part["type"] == "audio"
        ]
        require(len(blocks) == 1, "Resposta de áudio ambígua")
        with wave.open(
            io.BytesIO(base64.b64decode(blocks[0], validate=True))
        ) as stream:
            require(stream.getparams()[:3] == (1, 2, 24000), "Formato inesperado")
            pcm = stream.readframes(stream.getnframes())
            require(len(pcm) == stream.getnframes() * 2, "WAV truncado")
    require(len(pcm) % 2 == 0 and any(pcm), "PCM inválido")
    out = io.BytesIO()
    with wave.open(out, "wb") as stream:
        stream.setparams((1, 2, 24000, 0, "NONE", "NONE"))
        stream.writeframes(pcm)
    return out.getvalue()


def run(args, slug):
    provider = args.provider
    lines = read(args.script)
    require(isinstance(lines, list) and lines, "Informe uma lista de falas")
    require(
        args.generate == args.allow_charges, "Use --generate e --allow-charges juntos"
    )
    db = read(args.voices) if args.voices.exists() else {}
    require(isinstance(db, dict), "Mapa de vozes inválido")
    voices = db.get(provider, {})
    require(isinstance(voices, dict), "Mapa de vozes inválido")
    folder = LAB / provider / args.batch
    require(folder.resolve() == folder.absolute(), "Destino com link simbólico")
    ids, missing = set(), set()
    fields = ("id", "speaker", "text", "direction", "accent")
    for i, line in enumerate(lines, 1):
        require(
            isinstance(line, dict)
            and all(isinstance(line.get(k), str) and line[k].strip() for k in fields),
            f"Fala {i} inválida. Campos exigidos: {', '.join(fields)}",
        )
        ident = slug(line["id"])
        require(ident not in ids, f"ID repetido: {ident}")
        ids.add(ident)
        tags = line.get("tags", [])
        require(
            isinstance(tags, list)
            and all(
                isinstance(t, str) and re.fullmatch(r"[A-Za-z -]{1,50}", t)
                for t in tags
            ),
            f"Tags inválidas em {ident}",
        )
        name = line["speaker"]
        voice = voices.get(name)
        if not voice:
            missing.add(name)
        else:
            require(
                isinstance(voice, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", voice),
                f"Referência inválida em {ident}",
            )
    env = KEYS[provider]
    key = os.getenv(env, "").strip()
    print(
        f"{MODELS[provider]} · {len(lines)} falas · {sum(len(line['text']) for line in lines)} caracteres de diálogo"
    )
    print(f"{env} {'presente' if key else 'ausente'} · {folder}")
    if missing:
        print("Vozes ausentes:", ", ".join(sorted(missing)))
    if folder.exists():
        print("Lote já reservado. Confira os resultados antes de criar outro.")
    if not args.generate:
        print("Simulação offline. Nenhum pedido enviado.")
        return
    require(key and not missing, "Configure chave e vozes antes de gerar")
    # Reserve the entire batch first; even a timeout may have incurred a charge.
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    for line in lines:
        ident = line["id"]
        try:
            data = synthesize(provider, key, voices[line["speaker"]], line)
            with (folder / f"{ident}.wav").open("xb") as stream:
                stream.write(data)
        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            KeyError,
            TypeError,
            EOFError,
            wave.Error,
        ) as exc:
            status = str(exc) if re.fullmatch(r"HTTP [0-9]{3}", str(exc)) else "erro"
            raise ValueError(
                f"{provider} · {ident} · {status}. Lote interrompido. Confira o histórico antes de repetir."
            ) from None
        print(f"{ident} · WAV salvo para revisão")
