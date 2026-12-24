#!/bin/sh
set -eu
install_cli() (
  dir="$HOME/.local/bin"
  mkdir -p "$dir"
  if [ -e "$dir/TF" ] || [ -L "$dir/TF" ]; then
    grep -qx '# ToonForge launcher' "$dir/TF" || { echo "Existing $dir/TF preserved." >&2; exit 1; }
  fi
  tmp=$(mktemp "$dir/.TF.XXXXXX")
  trap 'rm -f "$tmp"' EXIT
  cat > "$tmp" <<'LAUNCH'
#!/bin/sh
# ToonForge launcher
set -eu
if [ ! -x .toonforge/src/launch ]; then
  case "${1:-}" in
    init|studio)
      temp=$(mktemp -d)
      trap 'rm -rf "$temp"' EXIT
      git clone --quiet --depth=1 https://github.com/paulohrodrigues/ToonForge.git "$temp/ToonForge"
      sh "$temp/ToonForge/project.sh" "$PWD"
      rm -rf "$temp"
      trap - EXIT
      ;;
    --version) echo 'ToonForge launcher 0.3.0'; exit 0;;
    *) echo 'TF studio  |  TF init [--from file.json]    Começar nesta pasta'
       echo 'TF revise | status | character | season | episode | script | board | shot | voice | library | take | cue | sound | mix | check | preview | render | review | demo | doctor'
       case "${1:-}" in ''|-h|--help) exit 0;; *) exit 1;; esac;;
  esac
fi
exec .toonforge/venv/bin/python -I .toonforge/src/cli.py "$@"
LAUNCH
  chmod 755 "$tmp"
  mv -T "$tmp" "$dir/TF"
  echo 'TF instalado. Abra uma pasta de produção e execute TF studio ou TF init.'
  case ":$PATH:" in *":$dir:"*) :;; *) echo 'export PATH="$HOME/.local/bin:$PATH"';; esac
)
install_cli
