"""Discord full-coverage generator for disM3-impulse.

Consumes the harvested Discord reference data in ``src/reference/`` and
emits two extra CSS blocks that are appended to the rendered theme:

1. ``build_token_remap``  — overrides every Discord color token that can be
   expressed as a Material You role, so the whole app (including components
   this theme has never heard of) follows the wallpaper palette.
2. ``build_component_css`` — shape/elevation rules for the class stems found
   in the live Discord DOM, using update-resilient ``[class*="stem_"]``
   attribute selectors.

Reference data is a static snapshot (Discord build of 2026-12) but the
emitted CSS references ``--md-sys-color-*`` variables, so it stays dynamic:
changing the wallpaper re-renders everything.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from dmi_lib import repo_root

_REFERENCE_DIR = repo_root() / "src" / "reference"

# Trailing hash-less suffix of a scale token, e.g. "--neutral-4" -> ("neutral", "4")
_SCALE_RE = re.compile(r"^--([a-z0-9]+)-([0-9a-z]+)$")
# Literal color composed from a Discord HSL triplet: hsl(var(--x-hsl)/0.5)
_HSL_LITERAL_RE = re.compile(r"^hsl\(var\(--([a-z0-9-]+)-hsl\)\/([0-9.]*)\)$")

# Scale family -> (md role at t=0, md role at t=1) where t = original lightness.
# Discord's gray ramps go light (text) -> dark (backgrounds) as N grows.
_FAMILY_MIX = {
    "neutral": ("surface", "on_surface"),
    "primary": ("surface", "on_surface"),
    "brand": ("on_primary", "primary"),
    "blurple": ("on_primary", "primary"),
    "link": ("on_primary", "primary"),
    "red": ("on_error", "error"),
}

# Root families without a numeric scale -> fixed role.
_FAMILY_FIXED = {
    "white": "on_surface",
    "black": "shadow",
}

# --opacity-<tint>-<N> tokens bake an alpha percentage into the name.
_OPACITY_TINT = {
    "": "on_surface",
    "white": "on_surface",
    "black": "shadow",
    "blurple": "primary",
    "brand": "primary",
    "link": "primary",
    "red": "error",
}


def _load_reference() -> dict:
    path = _REFERENCE_DIR / "discord-tokens-2026-12.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _load_stems() -> list[tuple[str, bool]]:
    """Read "stem<TAB>hashed|global" pairs from the reference file."""
    path = _REFERENCE_DIR / "discord-classes-2026-12.txt"
    out: list[tuple[str, bool]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        stem, _, flag = line.partition("\t")
        out.append((stem, flag == "hashed"))
    return out


def _md_var(colors: dict[str, str], role: str) -> str:
    """Map a snake_case palette key to its --md-sys-color-* variable.

    Unknown roles fall back to a safe pair so a missing palette key can
    never produce an invalid CSS variable reference.
    """
    if role in colors:
        return f"var(--md-sys-color-{role.replace('_', '-')})"
    fallback = {"surface": "background", "on_surface": "on_background"}.get(role)
    if fallback and fallback in colors:
        return f"var(--md-sys-color-{fallback.replace('_', '-')})"
    return "var(--md-sys-color-surface)"


def _parse_lightness(hsl_value: str) -> float | None:
    """Extract the lightness percentage from "H S% L%" (S may use calc())."""
    percents = re.findall(r"([0-9.]+)%", hsl_value)
    if not percents:
        return None
    return float(percents[-1])


def _mix(low_role: str, high_role: str, t: float, colors: dict[str, str]) -> str:
    t = max(0.0, min(1.0, t))
    pct = round(t * 100)
    if pct <= 0:
        return _md_var(colors, low_role)
    if pct >= 100:
        return _md_var(colors, high_role)
    low = _md_var(colors, low_role)
    high = _md_var(colors, high_role)
    return f"color-mix(in srgb, {high} {pct}%, {low})"


def _scale_color(name: str, ref: dict, colors: dict[str, str]) -> str | None:
    """Color expression for a Discord scale token, or None to keep Discord's."""
    if name.endswith("-hsl"):
        return None  # never touch raw "H S% L%" triplets — hsl() compositions break
    m = _SCALE_RE.match(name)
    if not m:
        return None
    family, suffix = m.group(1), m.group(2)

    if family in ("opacity",):
        tint = suffix if not suffix.isdigit() else ""
        role = _OPACITY_TINT.get(tint)
        if role is None:
            return None
        alpha = int(suffix) if suffix.isdigit() else 100
        alpha = max(0, min(100, alpha))
        var = _md_var(colors, role)
        if alpha >= 100:
            return var
        return f"color-mix(in srgb, {var} {alpha}%, transparent)"

    if family in _FAMILY_FIXED:
        return _md_var(colors, _FAMILY_FIXED[family])

    if family in _FAMILY_MIX:
        low, high = _FAMILY_MIX[family]
        # Reference stores triplets WITH the leading dashes: "--primary-560-hsl".
        hsl = ref["hsl"].get(f"--{name[2:]}-hsl")
        if not hsl:
            # Some brand-side tokens (e.g. --blurple-50) have no declared
            # "-hsl" triplet anywhere in the CSSOM. Fall back to using the
            # numeric suffix as an approximate lightness so the family still
            # follows the palette instead of staying stock blurple.
            if suffix.isdigit():
                return _mix(low, high, int(suffix) / 100.0, colors)
            return _md_var(colors, high)
        lightness = _parse_lightness(hsl)
        if lightness is None:
            return None
        return _mix(low, high, lightness / 100.0, colors)

    return None  # green/yellow/blue/teal/... keep Discord's expressive hues


def _base_color(base: str, ref: dict, colors: dict[str, str]) -> str | None:
    """Color for the --<base>-hsl variable referenced by a literal token."""
    if base in _FAMILY_FIXED:
        return _md_var(colors, _FAMILY_FIXED[base])
    if base in _FAMILY_MIX:
        low, high = _FAMILY_MIX[base]
        return _md_var(colors, high)  # root triplet = the family's core color
    if base.startswith("opacity-"):
        suffix = base[len("opacity-"):]
        tint, _, num = suffix.rpartition("-")
        if not tint and num.isdigit():
            return _md_var(colors, _OPACITY_TINT[""])
        role = _OPACITY_TINT.get(tint)
        return _md_var(colors, role) if role else None
    m = _SCALE_RE.match(f"--{base}")
    if m and m.group(1) in _FAMILY_MIX:
        return _scale_color(f"--{base}", ref, colors)
    return None


def _curated_names(source_css: str) -> set[str]:
    return set(re.findall(r"^\s*(--[a-z0-9-]+)\s*:", source_css, re.M))


def build_token_remap(colors: dict[str, str], source_css: str) -> str:
    ref = _load_reference()
    skip = _curated_names(source_css)
    lines: list[str] = []
    remapped: set[str] = set()

    for name in sorted(ref["scales"]):
        if name in skip:
            continue
        expr = _scale_color(name, ref, colors)
        if expr:
            lines.append(f"  {name}: {expr} !important;")
            remapped.add(name[2:])

    for name, value in sorted(ref["literals"].items()):
        if name in skip:
            continue
        m = _HSL_LITERAL_RE.match(value.strip())
        if not m:
            continue  # hex literals and exotic values keep Discord's default
        base, alpha_raw = m.group(1), m.group(2)
        color = _base_color(base, ref, colors)
        if color is None:
            continue
        alpha = float(alpha_raw) if alpha_raw else 1.0
        alpha = max(0.0, min(1.0, alpha))
        if alpha >= 0.999:
            lines.append(f"  {name}: {color} !important;")
        else:
            pct = round(alpha * 100)
            lines.append(f"  {name}: color-mix(in srgb, {color} {pct}%, transparent) !important;")

    # Semantic tokens that alias a scale entry (e.g. --background-brand:
    # var(--blurple-50)) normally follow automatically. When the aliased
    # token could not be remapped (missing -hsl), override the alias
    # directly so legacy surfaces don't stay stock blurple.
    for alias in sorted(ref.get("var_refs", {})):
        if alias in skip:
            continue
        target = ref["var_refs"][alias]
        if target in remapped or f"--{target}" in skip:
            continue
        expr = _scale_color(f"--{target}", ref, colors)
        if expr is None:
            m = _SCALE_RE.match(f"--{target}")
            if m and m.group(1) in _FAMILY_MIX:
                low, high = _FAMILY_MIX[m.group(1)]
                expr = _md_var(colors, high)
        if expr:
            lines.append(f"  {alias}: {expr} !important;")

    if not lines:
        return ""
    # Discord repeats its token declarations on nested theme scopes (the app
    # root, sidebar, guild rail, ...). A root-only override is inherited by
    # those elements but loses to their own `.theme-dark` declarations, leaving
    # stock #111214/#191a1e surfaces behind. Mirror every remapped token into
    # those scopes; `html:root <class>` also wins the specificity tie.
    scopes = ",\n".join(
        ["html:root"]
        + [
            f"html:root .{name}"
            for name in ("theme-dark", "theme-light", "theme-darker", "theme-midnight")
        ]
    )
    header = (
        "/* --------------------------------------------------------------------------\n"
        "   Discord token remap (generated from src/reference/discord-tokens-2026-12.json)\n"
        "   Reroutes Discord's own tonal scales onto Material You roles so every\n"
        "   component — known or not — follows the wallpaper palette.\n"
        "   -------------------------------------------------------------------------- */\n"
        f"{scopes} {{\n"
    )
    return header + "\n".join(lines) + "\n}\n"


# Component shape groups: stem substring -> radius/elevation treatment.
_PILL_SUBSTRINGS = (
    "button", "chip", "reaction", "badge", "pill", "tag", "notice", "toast",
    "tabbar", "toggle",
)
_MD_RADIUS_SUBSTRINGS = (
    "menu", "contextmenu", "card", "input", "select", "searchbar", "search",
    "checkbox", "radio", "switch", "slider", "field", "dropdown", "listbox",
    "tab", "code",
)
_LG_RADIUS_SUBSTRINGS = (
    "modal", "dialog", "popout", "popover", "layercontainer",
)
_SM_RADIUS_SUBSTRINGS = ("tooltip",)
_ELEVATED_SUBSTRINGS = ("modal", "dialog", "popout", "menu", "contextmenu")

_RADIUS_RULES = (
    (_PILL_SUBSTRINGS, "var(--dmi-radius-pill)"),
    (_MD_RADIUS_SUBSTRINGS, "var(--dmi-radius-md)"),
    (_LG_RADIUS_SUBSTRINGS, "var(--dmi-radius-lg)"),
    (_SM_RADIUS_SUBSTRINGS, "var(--dmi-radius-sm)"),
)


def _stems_for(
    substrings: list[str] | tuple[str, ...], stems: list[tuple[str, bool]]
) -> list[tuple[str, bool]]:
    out: list[tuple[str, bool]] = []
    seen: set[str] = set()
    for stem, hashed in stems:
        low = stem.lower()
        if low in seen:
            continue
        if any(sub in low for sub in substrings):
            out.append((stem, hashed))
            seen.add(low)
    return out


def _selector(stem: str, hashed: bool) -> str:
    """Attribute selector pinning the stable stem part of a Discord class.

    Hashed classes look like ``sidebar_pog62O`` — ``[class*="sidebar_"]``
    survives hash rotation. Global classes (``emoji``, ``file-input``) have
    no suffix to anchor on.
    """
    return f'[class*="{stem}_"]' if hashed else f'[class*="{stem}"]'


def build_component_css() -> str:
    stems = _load_stems()
    if not stems:
        return ""
    blocks: list[str] = []

    for substrings, radius in _RADIUS_RULES:
        matched = _stems_for(substrings, stems)
        if not matched:
            continue
        selectors = ",\n".join(_selector(s, h) for s, h in matched)
        blocks.append(f"{selectors} {{\n  border-radius: {radius} !important;\n}}")

    elevated = _stems_for(_ELEVATED_SUBSTRINGS, stems)
    if elevated:
        selectors = ",\n".join(_selector(s, h) for s, h in elevated)
        blocks.append(
            f"{selectors} {{\n"
            "  box-shadow: var(--dmi-elevation-2) !important;\n"
            "}"
        )

    if not blocks:
        return ""
    header = (
        "/* --------------------------------------------------------------------------\n"
        "   Discord component coverage (generated from src/reference/discord-classes-2026-12.txt)\n"
        "   Shape/elevation pass over the class stems observed in the live app.\n"
        "   Attribute selectors survive Discord's hash suffix rotation.\n"
        "   -------------------------------------------------------------------------- */\n"
    )
    return header + "\n\n".join(blocks) + "\n"
