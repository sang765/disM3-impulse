#!/usr/bin/env bash
# Remove disM3-impulse from the current user. Does not touch the dotfiles.
set -euo pipefail

config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
install_dir="$data_home/disM3-impulse"
config_dir="$config_home/disM3-impulse"
config_file="$config_dir/config.toml"
bin_dir="$HOME/.local/bin"
service="disM3-impulse.service"

remove_themes=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --remove-themes) remove_themes=1; shift ;;
    -h|--help)
      echo "Usage: $(basename "$0") [--remove-themes]"
      echo "  --remove-themes  also delete generated theme CSS from Discord theme folders"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

python_bin="$(command -v python3 || true)"

if systemctl --user list-unit-files "$service" >/dev/null 2>&1; then
  systemctl --user disable --now "$service" >/dev/null 2>&1 || true
  systemctl --user daemon-reload || true
fi
rm -f "$config_home/systemd/user/$service"
rm -f "$bin_dir/disM3-impulse-update" "$bin_dir/disM3-impulse-watch"

if [[ $remove_themes -eq 1 && -n "$python_bin" && -f "$config_file" ]]; then
  mapfile -t outputs < <("$python_bin" - "$config_file" <<'PY'
import sys, tomllib
with open(sys.argv[1], "rb") as fh:
    cfg = tomllib.load(fh)
print(cfg.get("output", ""))
for line in cfg.get("extra_outputs", "").splitlines():
    if line.strip():
        print(line.strip())
PY
)
  for path in "${outputs[@]}"; do
    [[ -n "$path" ]] && rm -f "$path" && echo "removed $path"
  done
fi

rm -rf "$config_dir" "$install_dir"
echo "[uninstall] done."
