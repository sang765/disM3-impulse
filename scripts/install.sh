#!/usr/bin/env bash
# Install disM3-impulse, wire the theme into Discord clients and start the
# palette watcher. Safe to re-run: it updates existing files in place.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
state_home="${XDG_STATE_HOME:-$HOME/.local/state}"
bin_dir="$HOME/.local/bin"
install_dir="$data_home/disM3-impulse"
config_dir="$config_home/disM3-impulse"
config_file="$config_dir/config.toml"
service_dir="$config_home/systemd/user"

theme_name="disM3-impulse.theme.css"
client="auto"
custom_dirs=()
no_service=0

usage() {
  cat <<EOF
Usage: $(basename "$0") [options]

Options:
  --client NAME[,NAME...]  vencord | betterdiscord | vesktop | equibop |
                           both | all | auto | none (default: auto)
  --themes-dir DIR         Extra theme output directory (repeatable, or comma-separated)
  --no-service             Do not enable the systemd user watcher
  -h, --help               Show this help

Known theme folders:
  vencord       \${VENCORD_USER_DATA_DIR:-$config_home/Vencord}/themes
  betterdiscord $config_home/BetterDiscord/themes
  vesktop       \${VENCORD_USER_DATA_DIR:-$config_home/vesktop}/themes
  equibop       \${EQUICORD_USER_DATA_DIR:-$config_home/equibop}/themes

'auto' picks every folder that already exists (falls back to Vencord).
'both' is an alias for vencord,betterdiscord. 'all' selects all four clients.
'none' installs the tooling without writing into a client theme folder.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --client) client="${2:-}"; shift 2 ;;
    --themes-dir)
      IFS=',' read -r -a parts <<< "${2:-}"
      custom_dirs+=("${parts[@]}")
      shift 2
      ;;
    --no-service) no_service=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

valid_clients=" auto all both none vencord betterdiscord vesktop equibop "
IFS=',' read -r -a requested_clients <<< "$client"
for requested in "${requested_clients[@]}"; do
  [[ "$valid_clients" == *" $requested "* ]] || {
    echo "[install] error: invalid --client '$requested'" >&2
    exit 2
  }
done

python_bin="$(command -v python3 || true)"
if [[ -z "$python_bin" ]]; then
  echo "[install] error: python3 (>= 3.11) is required" >&2
  exit 1
fi

# ---------------------------------------------------------------------------
# 1. Copy the project to XDG data home (without .git)
# ---------------------------------------------------------------------------
mkdir -p "$install_dir" "$config_dir" "$bin_dir"
tar -C "$repo_root" --exclude='.git' --exclude='__pycache__' -cf - . | tar -C "$install_dir" -xf -
chmod +x "$install_dir"/scripts/*.py "$install_dir"/scripts/*.sh

# ---------------------------------------------------------------------------
# 2. Decide where the generated CSS should live
# ---------------------------------------------------------------------------
vencord_dir="${VENCORD_USER_DATA_DIR:-$config_home/Vencord}/themes"
bd_dir="$config_home/BetterDiscord/themes"
vesktop_dir="${VENCORD_USER_DATA_DIR:-$config_home/vesktop}/themes"
equibop_dir="${EQUICORD_USER_DATA_DIR:-$config_home/equibop}/themes"

theme_dirs=()
add_dir() {
  local candidate="$1"
  [[ -z "$candidate" ]] && return
  candidate="${candidate/#\~/$HOME}"
  local existing
  for existing in "${theme_dirs[@]:-}"; do
    [[ "$existing" == "$candidate" ]] && return
  done
  theme_dirs+=("$candidate")
}

if [[ "$client" == *"auto"* ]]; then
  found=0
  for candidate in "$vencord_dir" "$bd_dir" "$vesktop_dir" "$equibop_dir"; do
    if [[ -d "$candidate" ]]; then
      add_dir "$candidate"
      found=1
    fi
  done
  if [[ $found -eq 0 ]]; then
    add_dir "$vencord_dir"
    echo "[install] no theme folder found; defaulting to Vencord: $vencord_dir"
  fi
fi

for requested in "${requested_clients[@]}"; do
  case "$requested" in
    auto) ;; # handled above
    all)
      add_dir "$vencord_dir"
      add_dir "$bd_dir"
      add_dir "$vesktop_dir"
      add_dir "$equibop_dir"
      ;;
    both)
      add_dir "$vencord_dir"
      add_dir "$bd_dir"
      ;;
    vencord) add_dir "$vencord_dir" ;;
    betterdiscord) add_dir "$bd_dir" ;;
    vesktop) add_dir "$vesktop_dir" ;;
    equibop) add_dir "$equibop_dir" ;;
    none) ;;
  esac
done

for dir in "${custom_dirs[@]:-}"; do
  add_dir "$dir"
done

primary_output=""
extra_outputs=()
if [[ ${#theme_dirs[@]} -gt 0 ]]; then
  primary_output="${theme_dirs[0]}/$theme_name"
  for dir in "${theme_dirs[@]:1}"; do
    extra_outputs+=("$dir/$theme_name")
  done
else
  primary_output="$repo_root/$theme_name"
  echo "[install] no theme client selected; using repo output: $primary_output"
fi

# ---------------------------------------------------------------------------
# 3. Write config.toml
# ---------------------------------------------------------------------------
toml_escape() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }

{
  printf '# Generated by disM3-impulse/scripts/install.sh\n'
  printf 'source_css = "%s"\n' "$(toml_escape "$install_dir/src/theme.css")"
  printf 'output = "%s"\n' "$(toml_escape "$primary_output")"
  printf 'colors_file = "%s"\n' "$(toml_escape "$state_home/quickshell/user/generated/colors.json")"
  printf 'extra_outputs = """\n'
  if (( ${#extra_outputs[@]} )); then
    for path in "${extra_outputs[@]}"; do
      printf '%s\n' "$(toml_escape "$path")"
    done
  fi
  printf '"""\n'
} > "$config_file"

# ---------------------------------------------------------------------------
# 4. CLI wrappers
# ---------------------------------------------------------------------------
cat > "$bin_dir/disM3-impulse-update" <<EOF
#!/bin/sh
exec "$python_bin" "$install_dir/scripts/update-theme.py" --config "$config_file" "\$@"
EOF
cat > "$bin_dir/disM3-impulse-watch" <<EOF
#!/bin/sh
exec "$python_bin" "$install_dir/scripts/watch-theme.py" --config "$config_file" "\$@"
EOF
chmod +x "$bin_dir/disM3-impulse-update" "$bin_dir/disM3-impulse-watch"

# ---------------------------------------------------------------------------
# 5. Initial render (fall back to sample colors if dotfiles haven't run yet)
# ---------------------------------------------------------------------------
colors_file="$state_home/quickshell/user/generated/colors.json"
if [[ -f "$colors_file" ]]; then
  "$bin_dir/disM3-impulse-update" --quiet >/dev/null
  echo "[install] rendered theme from Material You palette: $colors_file"
else
  "$bin_dir/disM3-impulse-update" --quiet --colors "$install_dir/examples/colors.sample.json" >/dev/null
  echo "[install] palette not found yet; used the sample palette as fallback."
  echo "           Generate colors with: ~/.config/quickshell/ii/scripts/colors/switchwall.sh --noswitch"
fi

# ---------------------------------------------------------------------------
# 6. systemd user service
# ---------------------------------------------------------------------------
service_file="$service_dir/disM3-impulse.service"
if [[ $no_service -eq 0 ]]; then
  mkdir -p "$service_dir"
  cat > "$service_file" <<EOF
[Unit]
Description=disM3-impulse — sync Discord theme with illogical-impulse colors
Documentation=https://github.com/sang765/disM3-impulse

[Service]
Type=simple
ExecStart=$bin_dir/disM3-impulse-watch
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF

  if systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user daemon-reload
    systemctl --user enable disM3-impulse.service >/dev/null
    # Restart even when the service was already running: the Python watcher
    # keeps its imported generator code in memory, so a plain `enable --now`
    # would let an old process overwrite the freshly installed theme with
    # stale output after the config file changes.
    systemctl --user restart disM3-impulse.service
    echo "[install] watcher enabled: systemctl --user status disM3-impulse"
  else
    echo "[install] systemd user session unavailable; start the watcher manually:"
    echo "           $bin_dir/disM3-impulse-watch"
  fi
fi

echo "[install] done."
echo "  theme:    $primary_output"
if (( ${#extra_outputs[@]} )); then
  for path in "${extra_outputs[@]}"; do echo "  theme:    $path"; done
fi
echo "  config:   $config_file"
echo "  source:   $install_dir/src/theme.css (edit this, then re-run install.sh)"
echo
echo "Enable the theme in your client's mod settings (Vencord / Equicord / BetterDiscord → Themes → disM3-impulse)"
