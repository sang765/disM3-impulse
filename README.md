# disM3-impulse

**Material You Discord theme for illogical-impulse (A.K.A end-4 dotfiles)**

`disM3-impulse` turns Discord into a Material You app that follows your
wallpaper. It reads the same generated Material 3 palette that
[`end-4/dots-hyprland`](https://github.com/end-4/dots-hyprland) uses for the
shell, and rewrites the Discord theme CSS whenever the palette changes — so
changing a wallpaper changes Discord too.

## Features

- 🎨 Full Material You palette: all 50 M3 color roles from `matugen`
- 🔁 Dynamic color: updates automatically when you switch wallpapers
- 🧩 Works with **Vencord**, **BetterDiscord**, **Vesktop** and **Equibop** (multiple clients at once)
- 🪟 Overrides both Discord's legacy tokens (`--background-primary`, …) and the
  newer *visual refresh* semantic tokens (`--text-default`, `--border-*`, …)
- 🫧 M3 shape & elevation: tonal surfaces, state layers, rounded pills/cards,
  soft shadows, dynamic selection pills
- 🪶 No dependencies beyond `python3` ≥ 3.11 — polling instead of inotify, so it
  works on any filesystem and in sandboxed setups

## How it works

```
wallpaper change
      │
      ▼
dots-hyprland: switchwall.sh → matugen
      │
      ▼
~/.local/state/quickshell/user/generated/colors.json   (M3 color roles)
      │
      ▼
disM3-impulse-watch  (polls the file, re-renders CSS atomically)
      │
      ▼
Vencord/BetterDiscord themes/disM3-impulse.theme.css   (hot-reloaded)
```

The generator maps every key in `colors.json` 1:1 to a CSS variable:
`primary` → `--md-sys-color-primary`, `surface_container_high` →
`--md-sys-color-surface-container-high`, and so on. Themes/hooks then map those
roles onto Discord's own design tokens. The generated `:root` block is appended
**last**, so it overrides the static fallback palette in `src/theme.css`.

## Requirements

- `end-4/dots-hyprland` installed (or any setup that produces the same
  `colors.json` — see [Palette format](#palette-format))
- `python3` ≥ 3.11
- A supported client: Vencord, BetterDiscord, Vesktop or Equibop
- Optional: a systemd user session (for the auto-start watcher)

## Installation

```bash
git clone https://github.com/sang765/disM3-impulse.git
cd disM3-impulse
./scripts/install.sh --client auto
```

`--client` accepts a comma-separated list of: `vencord`, `betterdiscord`,
`vesktop`, `equibop`, plus the shorthands `auto` (default — every folder that
already exists), `both` (`vencord,betterdiscord`), `all` (all four) and `none`.

```bash
./scripts/install.sh --client vesktop,equibop
./scripts/install.sh --client all --no-service
```

Known theme folders (override with `--themes-dir DIR`, repeatable):

| Client | Theme folder |
|:--|:--|
| Vencord | `$XDG_CONFIG_HOME/Vencord/themes` |
| BetterDiscord | `$XDG_CONFIG_HOME/BetterDiscord/themes` |
| Vesktop | `$XDG_CONFIG_HOME/vesktop/themes` |
| Equibop | `$XDG_CONFIG_HOME/equibop/themes` |

Vesktop honours `VENCORD_USER_DATA_DIR` and Equibop honours
`EQUICORD_USER_DATA_DIR`; the installer respects both when computing those
paths (useful for Flatpak/portable installs).

The installer will:

1. copy the project to `~/.local/share/disM3-impulse`
2. write `~/.config/disM3-impulse/config.toml`
3. create `~/.local/bin/disM3-impulse-update` and `...-watch`
4. render the theme once (using your current palette, or a sample fallback)
5. enable the `disM3-impulse.service` systemd user unit (unless `--no-service`)

Then enable the theme in your client's mod settings:

- **Vencord / Vesktop:** Settings → Vencord → Themes → toggle `disM3-impulse`
- **Equibop:** Settings → Equicord → Themes → toggle `disM3-impulse`
- **BetterDiscord:** Settings → BetterDiscord → Themes → toggle `disM3-impulse`

## Dynamic color

Nothing else to configure. When `switchwall.sh` runs (wallpaper picker,
keybind, or wallpaper-change hook), `matugen` regenerates `colors.json`. The
watcher notices within ~1 second and rewrites the theme CSS; Discord hot-reloads
it automatically.

To force a palette refresh from the current wallpaper:

```bash
~/.config/quickshell/ii/scripts/colors/switchwall.sh --noswitch
```

Or from a specific image:

```bash
~/.config/quickshell/ii/scripts/colors/switchwall.sh /path/to/wallpaper.png
```

### Optional: zero-latency hook

If you want the theme to update in the same frame as the wallpaper change, add
the snippet from [`hooks/switchwall-post_process.sh`](hooks/switchwall-post_process.sh)
inside `post_process()` in
`~/.config/quickshell/ii/scripts/colors/switchwall.sh`. It calls
`disM3-impulse-update` right after the palette is generated. This is optional —
the watcher already handles it.

## Commands

| Command | Purpose |
|:--|:--|
| `disM3-impulse-update` | Render the theme once from the current palette |
| `disM3-impulse-watch` | Run the watcher in the foreground |
| `systemctl --user status disM3-impulse` | Check watcher status |
| `journalctl --user -u disM3-impulse -f` | Follow watcher logs |
| `./scripts/uninstall.sh` | Remove the installation |
| `./scripts/uninstall.sh --remove-themes` | Also delete generated theme CSS |

Both commands accept `--config`, and `disM3-impulse-update` also accepts
`--colors`, `--output`, and `--source` for one-off overrides.

## Configuration

`~/.config/disM3-impulse/config.toml`:

```toml
source_css = "/home/you/.local/share/disM3-impulse/src/theme.css"
output = "/home/you/.config/Vencord/themes/disM3-impulse.theme.css"
colors_file = "/home/you/.local/state/quickshell/user/generated/colors.json"
extra_outputs = """
/home/you/.config/BetterDiscord/themes/disM3-impulse.theme.css
"""
```

| Key | Meaning |
|:--|:--|
| `source_css` | Editable stylesheet (shape, elevation, element styling) |
| `output` | Primary generated CSS file |
| `colors_file` | M3 palette produced by the dotfiles |
| `extra_outputs` | Additional CSS files to write (one path per line) |

Paths support `~` and `$ENV_VARS`. If no config file exists, paths default to
the repository itself, so `python3 scripts/update-theme.py` works right after
cloning.

## Palette format

The expected file is exactly what the dotfiles' `matugen` template emits:

```json
{
  "primary": "#d0bcff",
  "on_primary": "#381e72",
  "surface": "#1b1b1f",
  "on_surface": "#e6e1e5",
  "surface_container_high": "#2b2930",
  "outline": "#938f99"
}
```

Keys use snake_case and values must be hex colors. All 50 roles from
[`colors.json`](https://github.com/end-4/dots-hyprland/blob/main/dots/.config/matugen/templates/colors.json)
are supported; missing roles simply keep their fallback values. See
[`examples/colors.sample.json`](examples/colors.sample.json).

## Customization

Edit `~/.local/share/disM3-impulse/src/theme.css` (or `src/theme.css` in a
clone), then re-run:

```bash
./scripts/install.sh --client auto
disM3-impulse-update
```

Add your own CSS rules after the generated file if you only need a small
tweak — Discord/BD load them after the theme.

## Troubleshooting

**Theme doesn't show up**
Make sure the generated file is in the correct folder and that the theme is
enabled in Vencord/BetterDiscord. Re-run `install.sh --client ...` if unsure.

**Colors never change**
Check that the palette file exists and is being updated:

```bash
ls -l ~/.local/state/quickshell/user/generated/colors.json
journalctl --user -u disM3-impulse -f
```

If the palette is missing, generate it once with
`~/.config/quickshell/ii/scripts/colors/switchwall.sh --noswitch`. Note that
`switchwall.sh` skips color generation when `appearance.wallpaperTheming.enableAppsAndShell`
is `false` in `~/.config/illogical-impulse/config.json`.

**Discord looks washed out / wrong contrast**
The palette follows `matugen`'s light/dark mode. Pick a mode in the dotfiles'
appearance settings and regenerate. The static fallback in `src/theme.css` is
only used before the first successful render.

## Uninstall

```bash
~/.local/share/disM3-impulse/scripts/uninstall.sh --remove-themes
```

## Tiếng Việt (tóm tắt)

- Theme Discord Material You, lấy màu trực tiếp từ palette `matugen` của
  `end-4/dots-hyprland`. Đổi hình nền → màu Discord đổi theo.
- Cài đặt: `git clone ... && cd disM3-impulse && ./scripts/install.sh --client auto`,
  hoặc chỉ định client: `--client vencord,betterdiscord,vesktop,equibop` (hoặc `all`),
  sau đó bật theme trong Settings → Themes của Vencord / Equicord / BetterDiscord.
- File màu: `~/.local/state/quickshell/user/generated/colors.json`.
- Theo dõi tự động bằng `disM3-impulse-watch` (systemd user); có thể thêm hook
  trong `post_process()` của `switchwall.sh` để đổi ngay lập tức.
- Xem log: `journalctl --user -u disM3-impulse -f`.
- Gỡ cài đặt: `./scripts/uninstall.sh --remove-themes`.

## License

GPL-3.0 — same as the dotfiles. See [LICENSE](LICENSE).
