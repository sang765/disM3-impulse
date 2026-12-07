#!/usr/bin/env python3
"""One-shot: render the Discord theme from the dotfiles Material You palette."""

from __future__ import annotations

import argparse
import sys

from dmi_lib import generate, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", help="Path to config.toml")
    parser.add_argument("--colors", help="Override palette path (colors.json)")
    parser.add_argument("--output", help="Override generated theme CSS path")
    parser.add_argument("--source", help="Override source stylesheet path")
    parser.add_argument("--quiet", action="store_true", help="Only print the output path")
    args = parser.parse_args()

    cfg = load_config(args.config)
    try:
        target, colors = generate(
            cfg,
            colors_file=args.colors,
            output=args.output,
            source_css=args.source,
        )
    except (OSError, ValueError) as exc:
        print(f"[disM3-impulse] error: {exc}", file=sys.stderr)
        return 1

    if not args.quiet:
        print(f"Wrote {target} ({len(colors)} Material You colors)")
        print(f"  primary: {colors.get('primary', 'n/a')}")
        print(f"  surface: {colors.get('surface', 'n/a')}")
    else:
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
