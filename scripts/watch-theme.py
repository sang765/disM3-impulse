#!/usr/bin/env python3
"""Watch the dotfiles palette and regenerate the Discord theme on change.

Polling (no inotify dependency) keeps this working on every filesystem and
inside Flatpak/sandboxed setups. Discord (BetterDiscord/Vencord) hot-reloads a
theme when its CSS file changes, so no manual reload is needed.
"""

from __future__ import annotations

import argparse
import sys
import time

from dmi_lib import DEFAULT_CONFIG_PATH, expand, generate, load_config, log, warn


def signature(path) -> tuple[int, int] | None:
    try:
        stat = expand(path).stat()
    except (OSError, ValueError):
        return None
    return (stat.st_mtime_ns, stat.st_size)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", help="Path to config.toml")
    parser.add_argument("--interval", type=float, default=1.0, help="Poll interval in seconds")
    parser.add_argument("--settle", type=float, default=0.3, help="Wait for writes to settle")
    parser.add_argument("--once", action="store_true", help="Generate once and exit")
    args = parser.parse_args()

    if args.interval <= 0:
        print("[disM3-impulse] error: --interval must be positive", file=sys.stderr)
        return 2

    config_path = args.config or DEFAULT_CONFIG_PATH

    def refresh(cfg) -> None:
        try:
            target, colors = generate(cfg)
            log(f"updated {target} (primary {colors.get('primary', 'n/a')})")
        except (OSError, ValueError) as exc:
            warn(str(exc))

    try:
        cfg = load_config(config_path)
    except ValueError as exc:
        print(f"[disM3-impulse] error: {exc}", file=sys.stderr)
        return 1

    refresh(cfg)
    if args.once:
        return 0

    colors_sig = signature(cfg["colors_file"])
    config_sig = signature(config_path)
    log(f"watching {cfg['colors_file']} (every {args.interval:g}s) — press Ctrl+C to stop")

    try:
        while True:
            time.sleep(args.interval)

            new_config_sig = signature(config_path)
            if new_config_sig != config_sig:
                config_sig = new_config_sig
                try:
                    cfg = load_config(config_path)
                    log("config changed, reloaded")
                except ValueError as exc:
                    warn(str(exc))
                colors_sig = signature(cfg["colors_file"])
                refresh(cfg)
                continue

            new_colors_sig = signature(cfg["colors_file"])
            if new_colors_sig == colors_sig or new_colors_sig is None:
                continue

            # Wait for a possible multi-write / atomic rename to finish.
            time.sleep(args.settle)
            settled_sig = signature(cfg["colors_file"])
            if settled_sig != new_colors_sig:
                colors_sig = settled_sig
                continue

            colors_sig = settled_sig
            refresh(cfg)
    except KeyboardInterrupt:
        log("stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
