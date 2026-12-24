#!/bin/sh
set -eu
install_toonforge() (
    umask 077
    [ "$(uname -sm)" = "Linux x86_64" ] || { echo "Requires Linux x86-64" >&2; exit 1; }
    for tool in git curl sha256sum; do command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }; done
    src=$(cd "$(dirname "$0")" && pwd)
    mkdir -p -- "${1:-.}"
    cd -- "${1:-.}"
    for file in .toonforge toonforge; do
        if [ -e "$file" ] || [ -L "$file" ]; then echo "$file already exists. Nothing replaced." >&2; exit 1; fi
    done
    mkdir .toonforge
    base="$PWD/.toonforge"
    trap 'rm -rf -- "$base"' EXIT
    cp -R "$src/docs" "$src/studio" "$src/src" "$src/skills" "$src/examples" "$src/pyproject.toml" "$src/uv.lock" "$src/LICENSE" "$base/"
    if ! command -v uv >/dev/null; then
        command -v unzip >/dev/null || { echo "Install unzip or uv first." >&2; exit 1; }
        curl -qfsSL --retry 3 https://files.pythonhosted.org/packages/79/34/b104c413079874493eed7bf11838b47b697cf1f0ed7e9de374ea37b4e4e0/uv-0.10.9-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl -o "$base/uv.whl"
        (cd "$base"
         echo '7c9d6deb30edbc22123be75479f99fb476613eaf38a8034c0e98bba24a344179  uv.whl' | sha256sum -c -
         unzip -p uv.whl '*/scripts/uv' > uv
         chmod 700 uv
         rm uv.whl)
        PATH="$base:$PATH"
    fi
    unset VIRTUAL_ENV UV_PROJECT UV_WORKING_DIRECTORY PYTHONPATH PYTHONHOME
    export UV_NO_CONFIG=1 UV_PROJECT_ENVIRONMENT="$base/venv" UV_PYTHON_INSTALL_DIR="$base/python" UV_CACHE_DIR="$base/cache"
    uv sync --locked --no-install-project --project "$base" --python 3.12 --managed-python
    "$base/venv/bin/python" -I "$base/src/cli.py" doctor
    "$base/venv/bin/python" -I "$base/src/cli.py" setup
    printf '*\n' > "$base/.gitignore"
    rm -rf -- "$base/cache"
    ln -s .toonforge/src/launch "$PWD/toonforge"
    trap - EXIT
    echo "ToonForge pronto em $PWD"
)
install_toonforge "$@"
