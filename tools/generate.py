#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Minas Tirith (minas-tirith-agy-theme) Antigravity theme plugin.

Outputs:
  - themes/minas-tirith-light.json
  - themes/minas-tirith-dark.json
  - assets/minas-tirith-light-home.svg
  - assets/minas-tirith-light-chat.svg
  - assets/minas-tirith-dark-home.svg
  - assets/minas-tirith-dark-chat.svg

Also validates WCAG 2.1 contrast ratios, XML well-formedness, forbidden tokens,
and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DAY = ROOT / "tools" / "source" / "minas-tirith-day-base.jpg"
SRC_NIGHT = ROOT / "tools" / "source" / "minas-tirith-night-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_LIGHT = {
    "id": "minas-tirith-light",
    "label": "Minas Tirith",
    "mode": "light",
    "seeds": {
        "background": "#eaedf2",
        "foreground": "#191f28",
        "primary": "#1a477d",
        "primaryForeground": "#f6f8fb",
        "codeForeground": "#63440e",
        "sidebar": "#d1d9e6",
        "card": "#f7f9fc",
        "homeGlow": "#4070a824",
        "border": "#2631423d",
        "cardBorder": "#2631424d",
        "link": "#175285",
        "success": "#1f5e3b",
        "warning": "#824f05",
        "error": "#a62d26",
        "sidebarStrong": "#c3cde0",
        "cardStrong": "#edf1f7",
        "borderStrong": "#1e293b61",
        "cardBorderStrong": "#1e293b73",
    },
    "syntax": {
        "comment": "#556070",
        "punctuation": "#525c6b",
        "property": "#1b5c94",
        "deleted": "#b5332b",
        "inserted": "#246942",
        "tag": "#1d4f8a",
        "constant": "#874e0c",
        "number": "#854f06",
        "string": "#266944",
        "attrName": "#6e4d12",
        "builtin": "#186475",
        "operator": "#6b4f2e",
        "variable": "#1c222b",
        "attrValue": "#266944",
        "keyword": "#683c8a",
        "function": "#1d4f8a",
        "className": "#6e4d12",
        "regex": "#9e3357",
    },
    "wallpapers": {
        "home": {
            "src": "assets/minas-tirith-light-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/minas-tirith-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.38,
        },
    },
}

THEME_DARK = {
    "id": "minas-tirith-dark",
    "label": "Minas Tirith",
    "mode": "dark",
    "seeds": {
        "background": "#0c1017",
        "foreground": "#e4eaf2",
        "primary": "#f09432",
        "primaryForeground": "#140c04",
        "codeForeground": "#f5cf7d",
        "sidebar": "#101620",
        "card": "#151c29",
        "homeGlow": "#f0943228",
        "border": "#a4bad61f",
        "cardBorder": "#a4bad629",
        "link": "#84bde8",
        "success": "#74cc96",
        "warning": "#f2bc54",
        "error": "#f0726b",
        "sidebarStrong": "#090c12",
        "cardStrong": "#1b2434",
        "borderStrong": "#b4cae845",
        "cardBorderStrong": "#c2d6f254",
    },
    "syntax": {
        "comment": "#7f8fa6",
        "punctuation": "#9ba9bd",
        "property": "#84bde8",
        "deleted": "#f0726b",
        "inserted": "#74cc96",
        "tag": "#f09432",
        "constant": "#f2bc54",
        "number": "#f5a65b",
        "string": "#8fd4a4",
        "attrName": "#edd084",
        "builtin": "#78c8d6",
        "operator": "#d6a46e",
        "variable": "#e4eaf2",
        "attrValue": "#8fd4a4",
        "keyword": "#c4a0ed",
        "function": "#f2ac5e",
        "className": "#f5cf7d",
        "regex": "#e38aa4",
    },
    "wallpapers": {
        "home": {
            "src": "assets/minas-tirith-dark-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/minas-tirith-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.72,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("foreground / cardStrong", seeds["foreground"], seeds["cardStrong"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 4.5),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 4.5),
        ("codeForeground / cardStrong", seeds["codeForeground"], seeds["cardStrong"], 4.5),
        ("link / background", seeds["link"], seeds["background"], 4.5),
        ("link / card", seeds["link"], seeds["card"], 4.5),
        ("link / cardStrong", seeds["link"], seeds["cardStrong"], 4.5),
        ("success / background", seeds["success"], seeds["background"], 4.5),
        ("success / card", seeds["success"], seeds["card"], 4.5),
        ("success / cardStrong", seeds["success"], seeds["cardStrong"], 4.5),
        ("warning / background", seeds["warning"], seeds["background"], 4.5),
        ("warning / card", seeds["warning"], seeds["card"], 4.5),
        ("warning / cardStrong", seeds["warning"], seeds["cardStrong"], 4.5),
        ("error / background", seeds["error"], seeds["background"], 4.5),
        ("error / card", seeds["error"], seeds["card"], 4.5),
        ("error / cardStrong", seeds["error"], seeds["cardStrong"], 4.5),
    ]
    for tok, color in syntax.items():
        for surface_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{tok} / {surface_key}", color, seeds[surface_key], 4.5))

    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    min_ratio = 99.0
    min_pair = ""
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        if ratio < min_ratio:
            min_ratio = ratio
            min_pair = f"{name} ({fg} on {bg})"
        if ratio < req:
            ok = False
            print(f"  LOW   {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    if ok:
        print(f"  PASS  All {len(checks)} pairs >= 4.5:1 (min {min_ratio:.2f}:1 on {min_pair})")
    return ok


def build_beacons_of_gondor(is_home: bool) -> str:
    """Sequential chain-ignition on Home & Chat (tagged calm-hide in Chat with calm-only ambient fallback)."""
    # (cx, cy, r_halo, r_core, chain_cls, halo_dur, halo_delay, core_dur, core_delay)
    peaks = [
        (828, 198, 34, 6.2, "beacon-1", 3.31, -0.71, 2.39, -0.83),  # Citadel Prow
        (840, 108, 28, 5.2, "beacon-2", 4.19, -1.87, 2.81, -0.52),  # High Mindolluin peak
        (462, 250, 26, 4.6, "beacon-3", 3.73, -1.13, 2.57, -1.11),  # Mid-left White Mountain peak
        (322, 294, 22, 4.0, "beacon-4", 4.67, -2.41, 3.13, -0.29),  # Far-mid peak
        (116, 354, 19, 3.5, "beacon-5", 3.53, -1.54, 2.49, -0.67),  # Distant snow-capped peak
        (36, 368, 15, 2.8, "beacon-6", 5.21, -2.89, 3.47, -1.34),   # Far horizon peak toward Rohan
    ]
    halos = []
    cores = []
    ambient_halos = []
    ambient_cores = []
    for cx, cy, rh, rc, cls, h_dur, h_del, c_dur, c_del in peaks:
        halos.append(
            f'<g class="{cls}">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#beaconHalo)" class="beacon-halo-flicker" '
            f'style="animation-duration:{h_dur:.2f}s;animation-delay:{h_del:.2f}s"/>'
            f"</g>"
        )
        cores.append(
            f'<g class="{cls}">'
            f'<ellipse cx="{cx}" cy="{cy - 1}" rx="{rc:.1f}" ry="{rc * 1.35:.1f}" fill="url(#beaconCore)" '
            f'class="beacon-core-flicker" style="animation-duration:{c_dur:.2f}s;animation-delay:{c_del:.2f}s"/>'
            f"</g>"
        )
        if not is_home:
            ambient_halos.append(
                f'<g class="beacon-ambient">'
                f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#beaconHalo)" class="beacon-halo-flicker" '
                f'style="animation-duration:{h_dur:.2f}s;animation-delay:{h_del:.2f}s"/>'
                f"</g>"
            )
            ambient_cores.append(
                f'<g class="beacon-ambient">'
                f'<ellipse cx="{cx}" cy="{cy - 1}" rx="{rc:.1f}" ry="{rc * 1.35:.1f}" fill="url(#beaconCore)" '
                f'class="beacon-core-flicker" style="animation-duration:{c_dur:.2f}s;animation-delay:{c_del:.2f}s"/>'
                f"</g>"
            )
    halos_xml = "\n        ".join(halos)
    cores_xml = "\n        ".join(cores)
    calm_cls = "" if is_home else ' class="calm-hide"'
    # 2 faint wind-blown ember sparks peeling off lit Citadel Prow and Mindolluin beacons.
    # Outer gate class syncs strictly to each beacon's 78s lit window so sparks never drift while unlit.
    sparks_xml = (
        f'\n      <g id="beacon-sparks"{calm_cls}>\n'
        '        <g class="beacon-spark-gate-1">'
        '<g class="beacon-spark-a">'
        '<circle cx="828" cy="195" r="3.4" fill="url(#beaconHalo)" opacity="0.65"/>'
        '<circle cx="828" cy="195" r="1.25" fill="#ffe6a0"/>'
        "</g></g>\n"
        '        <g class="beacon-spark-gate-2">'
        '<g class="beacon-spark-b">'
        '<circle cx="840" cy="105" r="3.0" fill="url(#beaconHalo)" opacity="0.60"/>'
        '<circle cx="840" cy="105" r="1.10" fill="#ffd27a"/>'
        "</g></g>\n"
        "      </g>"
    )
    calm_fallback_xml = ""
    if not is_home:
        ah_xml = "\n          ".join(ambient_halos)
        ac_xml = "\n          ".join(ambient_cores)
        calm_fallback_xml = (
            '\n      <g id="beacons-calm" class="calm-only">\n'
            f'        <g id="beacon-halos-calm">\n          {ah_xml}\n        </g>\n'
            f'        <g id="beacon-cores-calm" filter="url(#blurTight)">\n          {ac_xml}\n        </g>\n'
            "      </g>"
        )
    return (
        f'<g id="beacon-halos"{calm_cls}>\n        {halos_xml}\n      </g>\n'
        f'      <g id="beacon-cores"{calm_cls} filter="url(#blurTight)">\n        {cores_xml}\n      </g>'
        f"{sparks_xml}"
        f"{calm_fallback_xml}"
    )


def build_city_torches() -> str:
    """Asynchronously flickering warm torchlight across the seven tiers of the White City (Dark mode)."""
    torches = [
        (802, 620, 3.6, 15, 4.3, -0.5, "torch-a"),
        (844, 620, 3.6, 15, 6.1, -3.2, "torch-b"),
        (582, 608, 2.8, 12, 5.3, -1.8, "torch-c"),
        (675, 616, 3.0, 13, 7.1, -4.9, "torch-a"),
        (758, 616, 3.2, 14, 4.7, -2.4, "torch-b"),
        (942, 616, 3.2, 14, 6.7, -0.9, "torch-c"),
        (1048, 614, 3.0, 13, 5.9, -3.7, "torch-a"),
        (1142, 608, 2.8, 12, 7.9, -5.5, "torch-b"),
        (696, 520, 2.8, 12, 4.9, -1.2, "torch-c"),
        (766, 488, 3.0, 13, 6.3, -4.1, "torch-a"),
        (896, 522, 3.0, 13, 5.1, -2.9, "torch-b"),
        (974, 496, 3.2, 14, 7.3, -0.4, "torch-c"),
        (1062, 518, 2.8, 12, 4.5, -3.1, "torch-a"),
        (918, 434, 2.8, 12, 6.9, -1.7, "torch-b"),
        (992, 412, 3.0, 13, 5.5, -4.4, "torch-c"),
        (1046, 432, 2.6, 11, 7.7, -2.2, "torch-a"),
        (944, 354, 2.8, 12, 4.1, -0.8, "torch-b"),
        (988, 342, 2.8, 12, 6.5, -3.5, "torch-c"),
        (946, 224, 3.2, 15, 5.7, -1.5, "torch-a"),
        (962, 214, 3.0, 14, 7.5, -5.0, "torch-b"),
    ]
    halos = []
    cores = []
    for cx, cy, rc, rh, dur, delay, cls in torches:
        halos.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#torchHalo)" class="{cls}" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
        cores.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="#ffe094" class="{cls}" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
    halos_xml = "\n        ".join(halos)
    cores_xml = "\n        ".join(cores)
    return (
        f'<g id="torch-halos">\n        {halos_xml}\n      </g>\n'
        f'      <g id="torch-cores" filter="url(#blurTight)">\n        {cores_xml}\n      </g>'
    )


def build_stars() -> str:
    stars = [
        (68, 62, 1.2, 4.7, -0.6), (144, 86, 1.0, 6.1, -2.9), (218, 56, 1.3, 5.3, -1.4),
        (292, 108, 1.0, 7.1, -4.2), (366, 52, 1.2, 4.3, -3.1), (442, 54, 1.1, 5.9, -0.9),
        (518, 92, 1.0, 6.7, -2.3), (594, 64, 1.3, 5.1, -3.8), (668, 76, 1.0, 7.3, -1.7),
        (742, 58, 1.2, 4.9, -4.5), (108, 162, 0.9, 6.3, -2.1), (254, 178, 1.0, 5.5, -0.4),
        (398, 146, 0.9, 6.9, -3.6), (556, 152, 0.9, 4.6, -1.9), (866, 60, 1.1, 5.7, -2.8),
    ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#edf4ff" class="star-twinkle" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay in stars
    )


def build_mountain_mist(is_home: bool) -> str:
    """Subtle noise-carved moonlit mist drifting one-way behind the White Mountains ridges in Dark mode."""
    op = "0.95" if is_home else "0.68"
    # Each wisp has a static inner filter group so the browser caches the noise texture while drifting.
    wisps = [
        (220, 292, 210, 52, 103.0, -28.0),
        (465, 224, 230, 56, 127.0, -71.0),
        (690, 152, 195, 48, 149.0, -104.0),
    ]
    inner = "\n        ".join(
        f'<g class="mist-drift" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<g filter="url(#nightMist)">'
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#mountainMistGrad)"/>'
        f'<ellipse cx="{cx + 68}" cy="{cy - 10}" rx="{int(rx * 0.65)}" ry="{int(ry * 0.85)}" fill="url(#mountainMistGrad)" opacity="0.82"/>'
        f"</g></g>"
        for cx, cy, rx, ry, dur, delay in wisps
    )
    return (
        f'<g id="mountain-mist" mask="url(#nightMistMask)" opacity="{op}" style="mix-blend-mode:screen">\n'
        f"        {inner}\n      </g>"
    )


def build_gondor_banners(is_dark: bool, is_home: bool) -> str:
    """Lore-accurate sable (deep charcoal) Gondor pennants with pale White Tree motif and 1px poles."""
    # (x_pole, y_top, pole_h, length, height, dur, delay)
    banners = [
        (950, 49, 10, 15, 6.0, 3.91, -0.43),   # White Tower spire tip (against open sky)
        (912, 214, 11, 14, 5.4, 4.47, -1.62),  # Citadel upper parapet (between prow and tower)
        (769, 578, 10, 14, 5.4, 4.93, -2.71),  # Left Great Gate tower battlement
        (875, 578, 10, 14, 5.4, 5.29, -1.18),  # Right Great Gate tower battlement
    ]
    grp_op = "0.90" if is_dark else "0.88"
    pole_stroke = "#7a8da8" if is_dark else "#3b424d"
    body_fill = "#202836" if is_dark else "#1c2026"
    edge_stroke = "#7e95b5" if is_dark else "#2f3640"
    edge_width = "0.55" if is_dark else "0.35"
    tree_fill = "#e4eefc" if is_dark else "#dce4ee"
    tree_op = "0.92" if is_dark else "0.78"
    items = []
    for x, y, ph, ln, ht, dur, delay in banners:
        mid_y = y + ht * 0.52
        notch_x = x + ln - 2.6
        tree_x = x + ln * 0.36
        tree_y = y + ht * 0.48
        items.append(
            f"<g>"
            f'<line x1="{x}" y1="{y - 1}" x2="{x}" y2="{y + ph}" stroke="{pole_stroke}" stroke-width="0.95" stroke-linecap="round"/>'
            f'<g class="banner-wave" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s">'
            f'<path d="M {x} {y} L {x + ln} {y + 0.8:.1f} L {notch_x:.1f} {mid_y:.1f} L {x + ln - 0.6:.1f} {y + ht:.1f} L {x} {y + ht + 0.4:.1f} Z" '
            f'fill="{body_fill}" stroke="{edge_stroke}" stroke-width="{edge_width}" stroke-linejoin="round"/>'
            f'<circle cx="{tree_x:.1f}" cy="{tree_y:.1f}" r="1.15" fill="{tree_fill}" opacity="{tree_op}"/>'
            f'<line x1="{tree_x:.1f}" y1="{tree_y + 0.6:.1f}" x2="{tree_x:.1f}" y2="{tree_y + 2.2:.1f}" stroke="{tree_fill}" stroke-width="0.6" opacity="{tree_op}"/>'
            f"</g></g>"
        )
    inner = "\n      ".join(items)
    calm_cls = "" if is_home else ' class="calm-hide"'
    return f'<g id="gondor-banners" opacity="{grp_op}"{calm_cls}>\n      {inner}\n    </g>'


def build_birds() -> str:
    """Graceful swept-wing soaring birds gliding slowly across the upper-left sky (Light mode)."""
    hawk_path = (
        "M -8.5 1.2 C -5.6 -1.6 -2.7 -1.9 -0.5 -0.3 "
        "L 0 -1.0 L 0.5 -0.3 C 2.7 -1.9 5.6 -1.6 8.5 1.2 "
        "C 5.4 -0.2 2.9 -0.3 0.8 0.9 L 0 1.8 L -0.8 0.9 "
        "C -2.9 -0.3 -5.4 -0.2 -8.5 1.2 Z"
    )
    # (x, y, scale, glide_dur, glide_delay, cls, flap_dur, flap_delay)
    birds = [
        (180, 128, 0.92, 41.3, -5.2, "bird-a", 6.71, -0.91),
        (215, 142, 0.74, 47.9, -16.8, "bird-b", 7.87, -2.64),
        (520, 96, 0.68, 53.7, -27.4, "bird-a", 8.43, -3.47),
        (555, 112, 0.60, 61.3, -41.1, "bird-b", 9.13, -1.38),
    ]
    out = []
    for x, y, sc, g_dur, g_del, cls, f_dur, f_del in birds:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{g_dur:.1f}s;animation-delay:{g_del:.1f}s">'
            f'<path d="{hawk_path}" fill="#455060" opacity="0.64" class="bird-flap" '
            f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_day_spindrift(is_home: bool) -> str:
    """Powdery alpine snow spindrift whipping briskly off the snow-capped White Mountain peaks."""
    op = "0.98" if is_home else "0.92"
    # Exact summits from light-grid.png: (x, y, rx, ry, rot_deg, dur, delay, cls)
    plumes = [
        (838, 106, 78, 10.5, -10, 7.3, -1.2, "spindrift-a"),
        (844, 110, 92, 12.0, -8, 9.1, -4.8, "spindrift-b"),
        (460, 252, 68, 9.5, -9, 7.9, -2.6, "spindrift-b"),
        (466, 256, 82, 11.0, -7, 9.7, -6.4, "spindrift-a"),
        (114, 352, 54, 7.8, -8, 8.3, -1.9, "spindrift-a"),
        (118, 356, 66, 9.0, -6, 10.1, -5.7, "spindrift-b"),
        (1110, 22, 84, 11.0, -7, 7.7, -3.5, "spindrift-b"),
    ]
    inner = "\n      ".join(
        f'<g transform="translate({x},{y}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#spindriftGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, rot, dur, delay, cls in plumes
    )
    return f'<g id="alpine-spindrift" opacity="{op}" style="mix-blend-mode:screen">\n      {inner}\n    </g>'


def build_pelennor_grass_waves(is_home: bool) -> str:
    """Sunlit golden wind-gusts (paired shadow trough + bright crest) sweeping across the Pelennor Fields."""
    op = "0.94" if is_home else "0.84"
    waves = [
        (195, 628, 195, 22, -3, 10.7, -1.8, "pelennor-wave-a"),
        (415, 668, 225, 26, -2, 12.9, -6.2, "pelennor-wave-b"),
        (305, 708, 200, 24, -1, 11.3, -8.9, "pelennor-wave-a"),
        (1055, 666, 205, 24, 2, 11.9, -3.9, "pelennor-wave-a"),
        (1205, 646, 175, 22, 3, 13.7, -8.4, "pelennor-wave-b"),
    ]
    inner = "\n      ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<ellipse cx="-28" cy="5" rx="{int(rx * 0.92)}" ry="{int(ry * 0.85)}" fill="url(#pelennorShadowGrad)"/>'
        f'<ellipse cx="14" cy="-3" rx="{rx}" ry="{ry}" fill="url(#pelennorWaveGrad)"/>'
        f"</g></g>"
        for cx, cy, rx, ry, rot, dur, delay, cls in waves
    )
    return f'<g id="pelennor-grass-waves" opacity="{op}">\n      {inner}\n    </g>'


def build_pelennor_rider(is_home: bool) -> str:
    """Distant Gondor mounted couriers with trailing road dust riding along the Pelennor road to the Great Gate."""
    calm_cls = "" if is_home else ' class="calm-hide"'
    rider_svg = (
        '<ellipse cx="-9" cy="3.2" rx="11.5" ry="3.0" fill="url(#roadDustGrad)"/>'
        '<path d="M -5.0 2.0 L -3.1 -1.0 L 1.0 -1.5 L 3.4 -3.0 L 4.8 -2.3 L 3.8 -0.8 L 2.4 0.6 L 3.4 3.6 '
        'L 2.1 3.6 L 1.2 1.1 L -1.8 1.1 L -2.8 3.6 L -4.0 3.6 L -3.1 0.8 Z" fill="#232830"/>'
        '<path d="M -1.0 -1.2 L 0.2 -4.8 L 1.7 -4.6 L 1.1 -1.2 Z" fill="#161b22"/>'
        '<path d="M -0.8 -4.1 Q -3.4 -2.6 -5.2 -1.4 L -1.4 -1.2 Z" fill="#e6eef8" opacity="0.86"/>'
    )
    pair_svg = (
        f"<g>{rider_svg}</g>"
        f'<g transform="translate(-14, 2.2) scale(0.88)">{rider_svg}</g>'
    )
    return (
        f'<g id="pelennor-rider"{calm_cls} opacity="0.92">\n'
        f'      <g class="pelennor-rider-path">{pair_svg}</g>\n'
        f'      <g class="pelennor-rider-west">{rider_svg}</g>\n'
        f"    </g>"
    )


def build_day_city_smoke(is_home: bool) -> str:
    """Curling blue-slate hearth smoke rising from lower-tier chimneys inside the White City (Light mode)."""
    op = "0.94" if is_home else "0.84"
    vents = [
        (680, 566, 12.0, 7.2, 11.3, -1.4),
        (748, 554, 13.0, 7.8, 12.7, -4.1),
        (886, 574, 13.5, 8.0, 13.9, -7.3),
        (1012, 564, 12.5, 7.4, 12.1, -9.8),
        (1135, 578, 11.5, 6.8, 14.3, -2.9),
    ]
    out = []
    for cx, cy, rx, ry, dur, d0 in vents:
        for p in range(3):
            delay = d0 - p * (dur / 3.0)
            out.append(
                f'<g transform="translate({cx},{cy})">'
                f'<ellipse cx="0" cy="0" rx="{rx + p * 1.4:.1f}" ry="{ry + p * 0.8:.1f}" fill="url(#citySmokeGrad)" '
                f'class="city-smoke" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
                f"</g>"
            )
    return f'<g id="city-hearth-smoke" opacity="{op}">\n      ' + "\n      ".join(out) + "\n    </g>"


def build_night_pelennor_patrol(is_home: bool) -> str:
    """Tiny torch-lit Gondor night-watch patrol riding along the dark Pelennor road into the Great Gate + gate embers."""
    calm_cls = "" if is_home else ' class="calm-hide"'
    embers = [
        (778, 626, 1.1, 6.3, -1.2, "beacon-spark-a"),
        (782, 624, 0.9, 7.9, -4.1, "beacon-spark-b"),
        (860, 626, 1.1, 6.9, -2.6, "beacon-spark-b"),
        (864, 624, 0.9, 8.3, -5.4, "beacon-spark-a"),
    ]
    ember_xml = "\n      ".join(
        f'<g transform="translate({x},{y})">'
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="#ffd27a" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, r, dur, delay, cls in embers
    )
    return (
        f'<g id="night-pelennor-patrol"{calm_cls} style="mix-blend-mode:screen">\n'
        f'      <g class="night-patrol-path">\n'
        f'        <ellipse cx="-3" cy="3.5" rx="14" ry="4.5" fill="url(#torchHalo)" opacity="0.55"/>\n'
        f'        <circle cx="2" cy="-1.5" r="7.5" fill="url(#torchHalo)" class="torch-a"/>\n'
        f'        <circle cx="2" cy="-1.5" r="1.4" fill="#fff2c2"/>\n'
        f'        <circle cx="-11" cy="0.5" r="6.2" fill="url(#torchHalo)" class="torch-b"/>\n'
        f'        <circle cx="-11" cy="0.5" r="1.15" fill="#ffd884"/>\n'
        f"      </g>\n"
        f"      {ember_xml}\n"
        f"    </g>"
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -38 if is_home else 0

    base_bg = "#0c1017" if is_dark else "#eaedf2"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    if is_home:
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="40%" stop-color="{base_bg}" stop-opacity="0.62"/>
      <stop offset="66%" stop-color="{base_bg}" stop-opacity="0.93"/>
      <stop offset="77%" stop-color="{base_bg}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        surface_grad = f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.16 if is_dark else 0.05}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.32 if is_dark else 0.12}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.56 if is_dark else 0.24}"/>
    </radialGradient>"""

    skyline_mask = """    <!-- Mountain Skyline Mask (clouds and mist pass cleanly behind the White Mountains and Citadel spire) -->
    <mask id="mountainSkyMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1070 0 L 975 110 L 950 48 L 938 115 L 880 120 L 840 105 L 745 180 L 580 265 L 462 248 L 322 290 L 185 375 L 116 350 L 36 365 L 0 385 Z"
            fill="#ffffff"/>
    </mask>"""

    if is_dark:
        beacons_xml = build_beacons_of_gondor(is_home)
        torches_xml = build_city_torches()
        stars_xml = build_stars()
        mist_xml = build_mountain_mist(is_home)
        torch_op = "1" if is_home else "0.82"
        beacon_op = "1" if is_home else "0.72"

        shooting_star_grad = """
    <linearGradient id="shootingStarTail" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f4f9ff" stop-opacity="0.92"/>
      <stop offset="30%" stop-color="#c8e2ff" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#8eb8eb" stop-opacity="0"/>
    </linearGradient>"""

        defs_mode = f"""    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>
    <filter id="nightMist" x="-10%" y="-20%" width="120%" height="140%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.010 0.022" numOctaves="2" seed="29" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.0 0 0 0 -0.82" result="mistAlpha"/>
      <feComposite in="SourceGraphic" in2="mistAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="2.0"/>
    </filter>

    <filter id="maskFeather" x="-5%" y="-5%" width="110%" height="110%">
      <feGaussianBlur stdDeviation="4.5"/>
    </filter>
    <!-- Feathered Mountain Ridge Mask (moonlit mist melts softly behind the White Mountains) -->
    <mask id="nightMistMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1070 0 L 975 112 L 950 48 L 938 115 L 885 124 L 840 108 L 745 182 L 665 224 L 582 272 L 520 276 L 462 252 L 418 272 L 375 298 L 322 294 L 270 326 L 212 342 L 178 372 L 116 354 L 82 376 L 36 368 L 0 385 Z"
            fill="#ffffff" filter="url(#maskFeather)"/>
    </mask>

    <!-- Night Twilight, Mist, Torch and Beacon Gradients -->
    <linearGradient id="nightCityGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="28%" stop-color="#4e6485" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#2c3f5e" stop-opacity="0.56"/>
    </linearGradient>
    <radialGradient id="mountainMistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#9fb6d6" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#84a0c4" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#4a6485" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="beaconHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffcf5c" stop-opacity="0.92"/>
      <stop offset="32%" stop-color="#ff6b1a" stop-opacity="0.52"/>
      <stop offset="68%" stop-color="#b82406" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#6e0e02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="beaconCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="1"/>
      <stop offset="48%" stop-color="#ffb43b" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#e84a0c" stop-opacity="0.3"/>
    </radialGradient>
    <radialGradient id="torchHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd479" stop-opacity="0.78"/>
      <stop offset="45%" stop-color="#e88224" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#9e3808" stop-opacity="0"/>
    </radialGradient>{shooting_star_grad}"""

        calm_only_css = "" if is_home else "\n    .calm-only { display: none; }\n    .beacon-ambient { opacity: 0.92; }"
        beacon_css = f"""    @keyframes beacon1 {{
      0%, 4% {{ opacity: 0; transform: scale(0.84); }}
      7% {{ opacity: 1; transform: scale(1.07); }}
      10%, 84% {{ opacity: 0.95; transform: scale(1); }}
      92%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    @keyframes beacon2 {{
      0%, 9% {{ opacity: 0; transform: scale(0.84); }}
      12% {{ opacity: 1; transform: scale(1.07); }}
      15%, 85% {{ opacity: 0.95; transform: scale(1); }}
      93%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    @keyframes beacon3 {{
      0%, 14% {{ opacity: 0; transform: scale(0.84); }}
      17% {{ opacity: 1; transform: scale(1.07); }}
      20%, 86% {{ opacity: 0.95; transform: scale(1); }}
      94%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    @keyframes beacon4 {{
      0%, 19% {{ opacity: 0; transform: scale(0.84); }}
      22% {{ opacity: 1; transform: scale(1.07); }}
      25%, 87% {{ opacity: 0.95; transform: scale(1); }}
      95%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    @keyframes beacon5 {{
      0%, 24% {{ opacity: 0; transform: scale(0.84); }}
      27% {{ opacity: 1; transform: scale(1.07); }}
      30%, 88% {{ opacity: 0.95; transform: scale(1); }}
      96%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    @keyframes beacon6 {{
      0%, 29% {{ opacity: 0; transform: scale(0.84); }}
      32% {{ opacity: 1; transform: scale(1.07); }}
      35%, 89% {{ opacity: 0.95; transform: scale(1); }}
      97%, 100% {{ opacity: 0; transform: scale(0.88); }}
    }}
    .beacon-1 {{ transform-box: fill-box; transform-origin: center; animation: beacon1 78s ease-in-out infinite -2s; }}
    .beacon-2 {{ transform-box: fill-box; transform-origin: center; animation: beacon2 78s ease-in-out infinite -2s; }}
    .beacon-3 {{ transform-box: fill-box; transform-origin: center; animation: beacon3 78s ease-in-out infinite -2s; }}
    .beacon-4 {{ transform-box: fill-box; transform-origin: center; animation: beacon4 78s ease-in-out infinite -2s; }}
    .beacon-5 {{ transform-box: fill-box; transform-origin: center; animation: beacon5 78s ease-in-out infinite -2s; }}
    .beacon-6 {{ transform-box: fill-box; transform-origin: center; animation: beacon6 78s ease-in-out infinite -2s; }}
    @keyframes beaconSparkGate1 {{
      0%, 6% {{ opacity: 0; }}
      10%, 84% {{ opacity: 1; }}
      91%, 100% {{ opacity: 0; }}
    }}
    @keyframes beaconSparkGate2 {{
      0%, 11% {{ opacity: 0; }}
      15%, 85% {{ opacity: 1; }}
      92%, 100% {{ opacity: 0; }}
    }}
    @keyframes beaconSparkA {{
      0% {{ transform: translate(0px, 0px) scale(0.7); opacity: 0; }}
      14% {{ opacity: 0.72; }}
      45% {{ transform: translate(-14px, -16px) scale(1.05); opacity: 0.58; }}
      78% {{ transform: translate(-24px, -31px) scale(0.82); opacity: 0.24; }}
      100% {{ transform: translate(-38px, -44px) scale(0.45); opacity: 0; }}
    }}
    @keyframes beaconSparkB {{
      0% {{ transform: translate(0px, 0px) scale(0.65); opacity: 0; }}
      16% {{ opacity: 0.66; }}
      48% {{ transform: translate(-10px, -18px) scale(1.0); opacity: 0.52; }}
      80% {{ transform: translate(-26px, -32px) scale(0.78); opacity: 0.20; }}
      100% {{ transform: translate(-36px, -46px) scale(0.42); opacity: 0; }}
    }}
    .beacon-spark-gate-1 {{ animation: beaconSparkGate1 78s ease-in-out infinite -2s; }}
    .beacon-spark-gate-2 {{ animation: beaconSparkGate2 78s ease-in-out infinite -2s; }}
    .beacon-spark-a {{ transform-box: fill-box; transform-origin: center; animation: beaconSparkA 6.7s ease-out infinite -1.9s; }}
    .beacon-spark-b {{ transform-box: fill-box; transform-origin: center; animation: beaconSparkB 8.3s ease-out infinite -4.3s; }}
    /* Faint Shooting Star Above the Western White Mountains (47s cycle, -11s delay, ~1.3s streak) */
    @keyframes shootingStar {{
      0%, 38.0% {{ transform: translate(0px, 0px); opacity: 0; }}
      38.6% {{ transform: translate(-36px, 13.5px); opacity: 0.78; }}
      39.9% {{ transform: translate(-128px, 48px); opacity: 0.58; }}
      40.8%, 100% {{ transform: translate(-185px, 69px); opacity: 0; }}
    }}
    .shooting-star-streak {{ animation: shootingStar 47s linear infinite -11s; }}
    @keyframes bannerWave {{
      0%, 100% {{ transform: skewY(0deg) scaleX(1); }}
      38% {{ transform: skewY(3.5deg) scaleX(0.90); }}
      72% {{ transform: skewY(1.2deg) scaleX(0.96); }}
    }}
    @keyframes nightPatrolPath {{
      0%, 24% {{ transform: translate(652px, 708px) scale(0.92); opacity: 0; }}
      30% {{ transform: translate(674px, 696px) scale(0.86); opacity: 0.94; }}
      46% {{ transform: translate(716px, 678px) scale(0.76); opacity: 0.96; }}
      64% {{ transform: translate(768px, 662px) scale(0.64); opacity: 0.90; }}
      78% {{ transform: translate(814px, 650px) scale(0.54); opacity: 0; }}
      100% {{ transform: translate(814px, 650px) scale(0.54); opacity: 0; }}
    }}
    .night-patrol-path {{ animation: nightPatrolPath 67s linear infinite -24s; }}
    .banner-wave {{ transform-box: fill-box; transform-origin: left center; animation: bannerWave 4.4s ease-in-out infinite; }}{calm_only_css}"""
        reduced_ambient = "" if is_home else "\n      .beacon-ambient { opacity: 0.84; }"
        reduced_beacons = (
            ".beacon-1, .beacon-2, .beacon-3, .beacon-4, .beacon-5, .beacon-6 { opacity: 0.92; transform: none; }\n"
            "      .beacon-spark-a, .beacon-spark-b, .night-patrol-path { opacity: 0; display: none; }\n"
            f"      .shooting-star-streak {{ opacity: 0; display: none; }}{reduced_ambient}"
        )
        calm_star_cls = "" if is_home else ' class="calm-hide"'
        shooting_star_xml = f"""
      <!-- Faint shooting star above the western White Mountains -->
      <g id="shooting-star" opacity="0.62"{calm_star_cls}>
        <g transform="translate(620,80)">
          <g class="shooting-star-streak">
            <line x1="0" y1="0" x2="62" y2="-23" stroke="url(#shootingStarTail)" stroke-width="1.35" stroke-linecap="round"/>
            <circle cx="0" cy="0" r="1.45" fill="#f7fbff"/>
          </g>
        </g>
      </g>"""
        dark_banners_xml = f"\n\n    <!-- 6. Subtle Sable Gondor Banners & Night Pelennor Patrol -->\n    {build_gondor_banners(is_dark=True, is_home=is_home)}\n    {build_night_pelennor_patrol(is_home)}"

        style_mode = f"""    /* Night Stars, High Mountain Mist, Asynchronous Torches and Beacons of Gondor */
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.28; transform: scale(0.82); }}
      50% {{ opacity: 1; transform: scale(1.22); }}
    }}
    @keyframes mistDrift {{
      0% {{ transform: translateX(-220px); opacity: 0; }}
      14% {{ opacity: 0.92; }}
      84% {{ opacity: 0.86; }}
      100% {{ transform: translateX(340px); opacity: 0; }}
    }}
    @keyframes torchA {{
      0%, 100% {{ opacity: 0.64; }}
      22% {{ opacity: 0.98; }}
      48% {{ opacity: 0.70; }}
      76% {{ opacity: 0.94; }}
    }}
    @keyframes torchB {{
      0%, 100% {{ opacity: 0.86; }}
      18% {{ opacity: 0.60; }}
      44% {{ opacity: 1.00; }}
      72% {{ opacity: 0.72; }}
    }}
    @keyframes torchC {{
      0%, 100% {{ opacity: 0.72; }}
      28% {{ opacity: 0.58; }}
      58% {{ opacity: 0.96; }}
      84% {{ opacity: 0.68; }}
    }}
    @keyframes beaconHaloFlicker {{
      0%, 100% {{ opacity: 0.84; }}
      42% {{ opacity: 1.0; }}
      76% {{ opacity: 0.89; }}
    }}
    @keyframes beaconCoreFlicker {{
      0%, 100% {{ transform: scale(0.96); opacity: 0.92; }}
      34% {{ transform: scale(1.04); opacity: 1.0; }}
      68% {{ transform: scale(0.96); opacity: 0.89; }}
    }}
{beacon_css}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.4s ease-in-out infinite; }}
    .mist-drift {{ animation: mistDrift 127s linear infinite; }}
    .torch-a {{ animation: torchA 4.9s ease-in-out infinite; }}
    .torch-b {{ animation: torchB 6.1s ease-in-out infinite; }}
    .torch-c {{ animation: torchC 5.5s ease-in-out infinite; }}
    .beacon-halo-flicker {{ animation: beaconHaloFlicker 4.1s ease-in-out infinite; }}
    .beacon-core-flicker {{ transform-box: fill-box; transform-origin: center; animation: beaconCoreFlicker 2.8s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .torch-a, .torch-b, .torch-c {{ opacity: 0.85; }}
      {reduced_beacons}
      .star-twinkle {{ opacity: 0.8; }}
      .mist-drift {{ transform: translateX(40px); opacity: 0.72; }}
    }}"""

        mode_fx = f"""
    <!-- 2. Cool Moonlit Night Glaze on limestone walls and plains -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightCityGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Starlit Sky and Drifting High Mountain Mist -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      {stars_xml}{shooting_star_xml}
    </g>
    {mist_xml}

    <!-- 4. Asynchronously Flickering White City Tier Torches -->
    <g id="city-torches" opacity="{torch_op}" style="mix-blend-mode:screen">
      {torches_xml}
    </g>

    <!-- 5. The Beacons of Gondor -->
    <g id="beacons-of-gondor" opacity="{beacon_op}" style="mix-blend-mode:screen">
      {beacons_xml}
    </g>{dark_banners_xml}"""
    else:
        defs_mode = f"""    <filter id="mountainCloud" x="-10%" y="-20%" width="120%" height="140%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.022" numOctaves="2" seed="18" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.1 0 0 0 -0.84" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.10" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.93" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>

{skyline_mask}

    <!-- Day Cloud Gradient -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.56"/>
      <stop offset="52%" stop-color="#eef5fc" stop-opacity="0.30"/>
      <stop offset="84%" stop-color="#d8e6f5" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#cfe2f5" stop-opacity="0"/>
    </radialGradient>
    <!-- Alpine Snow Spindrift, Feathered Sunbeams, Pelennor Grass Waves & Road Dust -->
    <radialGradient id="spindriftGrad" cx="22%" cy="50%" r="74%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.58"/>
      <stop offset="38%" stop-color="#f0f7ff" stop-opacity="0.28"/>
      <stop offset="76%" stop-color="#d4e4f5" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#c4d9f0" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="daySunbeamCross" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#fff6dc" stop-opacity="0"/>
      <stop offset="28%" stop-color="#fff4d2" stop-opacity="0.24"/>
      <stop offset="50%" stop-color="#fffbe8" stop-opacity="0.38"/>
      <stop offset="72%" stop-color="#ffefc4" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#ffe7b0" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="daySunbeamVert" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.16"/>
      <stop offset="26%" stop-color="#ffffff" stop-opacity="0.96"/>
      <stop offset="78%" stop-color="#ffffff" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <mask id="daySunbeamMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="680" fill="url(#daySunbeamVert)"/>
    </mask>
    <radialGradient id="pelennorShadowGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#5d6636" stop-opacity="0.34"/>
      <stop offset="58%" stop-color="#6d7644" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#7c8452" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="pelennorWaveGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff7cf" stop-opacity="0.54"/>
      <stop offset="56%" stop-color="#f0dc8c" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#d4c072" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="roadDustGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#d8ccb4" stop-opacity="0.78"/>
      <stop offset="58%" stop-color="#c8bca4" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#b8ac94" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="citySmokeGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#5d6b7d" stop-opacity="0.58"/>
      <stop offset="52%" stop-color="#788799" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#96a4b5" stop-opacity="0"/>
    </radialGradient>"""

        birds_xml = build_birds()
        spindrift_xml = build_day_spindrift(is_home)
        pelennor_waves_xml = build_pelennor_grass_waves(is_home)
        rider_xml = build_pelennor_rider(is_home)
        city_smoke_xml = build_day_city_smoke(is_home)
        banners_xml = build_gondor_banners(is_dark=False, is_home=is_home)
        calm_day_cls = "" if is_home else ' class="calm-hide"'
        home_day_css = """
    @keyframes birdGlideA {
      0% { transform: translate(-80px, 12px); opacity: 0; }
      14% { opacity: 0.9; }
      50% { transform: translate(110px, -18px); opacity: 0.9; }
      86% { opacity: 0.85; }
      100% { transform: translate(290px, 8px); opacity: 0; }
    }
    @keyframes birdGlideB {
      0% { transform: translate(260px, -10px); opacity: 0; }
      15% { opacity: 0.85; }
      55% { transform: translate(70px, 14px); opacity: 0.85; }
      85% { opacity: 0.8; }
      100% { transform: translate(-90px, -6px); opacity: 0; }
    }
    @keyframes birdFlap {
      0%, 100% { transform: scaleY(0.92); }
      6% { transform: scaleY(0.42); }
      12% { transform: scaleY(1.0); }
      18%, 94% { transform: scaleY(0.90); }
    }
    @keyframes bannerWave {
      0%, 100% { transform: skewY(0deg) scaleX(1); }
      38% { transform: skewY(3.5deg) scaleX(0.90); }
      72% { transform: skewY(1.2deg) scaleX(0.96); }
    }
    @keyframes spindriftBlowA {
      0% { transform: translate(0px, 2px) scaleX(0.55) scaleY(0.72); opacity: 0; }
      18% { transform: translate(34px, -4px) scaleX(1.02) scaleY(0.98); opacity: 0.90; }
      60% { transform: translate(102px, -14px) scaleX(1.52) scaleY(1.22); opacity: 0.52; }
      100% { transform: translate(168px, -23px) scaleX(1.92) scaleY(1.40); opacity: 0; }
    }
    @keyframes spindriftBlowB {
      0% { transform: translate(0px, 1px) scaleX(0.50) scaleY(0.68); opacity: 0; }
      20% { transform: translate(40px, -5px) scaleX(1.08) scaleY(1.00); opacity: 0.86; }
      62% { transform: translate(116px, -16px) scaleX(1.60) scaleY(1.26); opacity: 0.48; }
      100% { transform: translate(188px, -26px) scaleX(2.00) scaleY(1.44); opacity: 0; }
    }
    @keyframes dayBeamA {
      0%, 100% { transform: translateX(-16px); opacity: 0.30; }
      50% { transform: translateX(18px); opacity: 0.96; }
    }
    @keyframes dayBeamB {
      0%, 100% { transform: translateX(16px); opacity: 0.92; }
      52% { transform: translateX(-16px); opacity: 0.28; }
    }
    @keyframes pelennorWaveA {
      0% { transform: translateX(-120px) scaleX(0.90); opacity: 0; }
      22% { opacity: 0.92; }
      74% { opacity: 0.80; }
      100% { transform: translateX(165px) scaleX(1.10); opacity: 0; }
    }
    @keyframes pelennorWaveB {
      0% { transform: translateX(-110px) scaleX(0.92); opacity: 0; }
      26% { opacity: 0.88; }
      72% { opacity: 0.76; }
      100% { transform: translateX(155px) scaleX(1.08); opacity: 0; }
    }
    @keyframes pelennorRiderPath {
      0%, 6% { transform: translate(654px, 712px) scale(1.36); opacity: 0; }
      14% { transform: translate(672px, 698px) scale(1.26); opacity: 0.96; }
      38% { transform: translate(716px, 678px) scale(1.08); opacity: 0.98; }
      62% { transform: translate(768px, 662px) scale(0.92); opacity: 0.92; }
      78% { transform: translate(814px, 650px) scale(0.76); opacity: 0; }
      100% { transform: translate(814px, 650px) scale(0.76); opacity: 0; }
    }
    .spindrift-a { transform-box: fill-box; transform-origin: left center; animation: spindriftBlowA 7.9s ease-out infinite; }
    .spindrift-b { transform-box: fill-box; transform-origin: left center; animation: spindriftBlowB 9.7s ease-out infinite; }
    .day-beam-a { animation: dayBeamA 13.7s ease-in-out infinite; }
    .day-beam-b { animation: dayBeamB 17.3s ease-in-out infinite -5.2s; }
    .pelennor-wave-a { transform-box: fill-box; transform-origin: center; animation: pelennorWaveA 11.3s ease-in-out infinite; }
    .pelennor-wave-b { transform-box: fill-box; transform-origin: center; animation: pelennorWaveB 13.7s ease-in-out infinite; }
    @keyframes pelennorRiderWest {
      0%, 8% { transform: translate(260px, 616px) scale(0.84); opacity: 0; }
      16% { transform: translate(310px, 634px) scale(0.90); opacity: 0.88; }
      44% { transform: translate(435px, 668px) scale(1.00); opacity: 0.92; }
      68% { transform: translate(620px, 682px) scale(1.06); opacity: 0.86; }
      80%, 100% { transform: translate(678px, 692px) scale(1.08); opacity: 0; }
    }
    @keyframes citySmokeRise {
      0% { transform: translate(0px, 0px) scale(0.58); opacity: 0; }
      18% { transform: translate(11px, -14px) scale(0.96); opacity: 0.84; }
      58% { transform: translate(29px, -37px) scale(1.55); opacity: 0.44; }
      100% { transform: translate(48px, -58px) scale(2.05); opacity: 0; }
    }
    .pelennor-rider-path { animation: pelennorRiderPath 37s linear infinite -11s; }
    .pelennor-rider-west { animation: pelennorRiderWest 43s linear infinite -19s; }
    .city-smoke { transform-box: fill-box; transform-origin: center; animation: citySmokeRise 12.7s ease-out infinite; }
    .bird-a { animation: birdGlideA 43.9s ease-in-out infinite; }
    .bird-b { animation: birdGlideB 51.7s ease-in-out infinite; }
    .bird-flap { transform-box: fill-box; transform-origin: center; animation: birdFlap 6.7s ease-in-out infinite; }
    .banner-wave { transform-box: fill-box; transform-origin: left center; animation: bannerWave 4.4s ease-in-out infinite; }"""
        reduced_home_day = (
            "\n      .bird-a { transform: translate(65px, -8px); opacity: 0.85; }"
            "\n      .bird-b { transform: translate(115px, 4px); opacity: 0.80; }"
            "\n      .spindrift-a, .spindrift-b { opacity: 0.36; transform: translate(32px, -4px) scaleX(1.1); }"
            "\n      .day-beam-a, .day-beam-b { opacity: 0.54; transform: none; }"
            "\n      .pelennor-wave-a, .pelennor-wave-b, .pelennor-rider-path, .pelennor-rider-west { opacity: 0; }"
            "\n      .city-smoke { opacity: 0.28; transform: translate(12px, -15px); }"
        )
        home_day_fx = f"""

    <!-- 2b. Alpine Snow Spindrift Whipping Off the White Mountains -->
    {spindrift_xml}

    <!-- 2c. Feathered Morning Sunlight Shafts Slanting Over the Citadel & Pelennor -->
    <g id="day-sunbeams" mask="url(#daySunbeamMask)" opacity="{"0.90" if is_home else "0.74"}" style="mix-blend-mode:screen">
      <g transform="translate(1070,-30) rotate(26)">
        <rect x="0" y="0" width="230" height="740" fill="url(#daySunbeamCross)" class="day-beam-a"/>
      </g>
      <g transform="translate(840,-40) rotate(24)">
        <rect x="0" y="0" width="210" height="720" fill="url(#daySunbeamCross)" class="day-beam-b"/>
      </g>
      <g transform="translate(610,-45) rotate(23)">
        <rect x="0" y="0" width="185" height="700" fill="url(#daySunbeamCross)" class="day-beam-a" style="animation-delay:-6.8s"/>
      </g>
    </g>

    <!-- 2d. Sunlit Wind-Waves Across the Pelennor Fields -->
    {pelennor_waves_xml}

    <!-- 3. Distant Soaring Birds -->
    <g id="sky-birds" opacity="0.88"{calm_day_cls}>
      {birds_xml}
    </g>

    <!-- 4. Tiny Fluttering Sable Gondor Banners & Lower-City Hearth Smoke -->
    {banners_xml}
    {city_smoke_xml}

    <!-- 5. Distant Gondor Couriers on the Curving Pelennor Road -->
    {rider_xml}"""

        style_mode = f"""    /* Day Clouds, Banners and Distant Gliding Birds */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      88% {{ opacity: 0.88; }}
      100% {{ transform: translateX(1180px); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 83s linear infinite -21s; }}
    .cloud-2 {{ animation: cloudFloat 107s linear infinite -64s; }}{home_day_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(140px); opacity: 0.82; }}
      .cloud-2 {{ transform: translateX(520px); opacity: 0.74; }}{reduced_home_day}
    }}"""

        mode_fx = f"""
    <!-- 2. Soft Drifting Mountain Clouds behind the White Mountains -->
    <g id="day-clouds" mask="url(#mountainSkyMask)">
      <g class="cloud-1">
        <ellipse cx="145" cy="96" rx="145" ry="26" fill="url(#dayCloudGrad)"/>
        <ellipse cx="228" cy="84" rx="108" ry="28" fill="url(#dayCloudGrad)"/>
        <ellipse cx="305" cy="98" rx="92" ry="20" fill="url(#dayCloudGrad)"/>
      </g>
      <g class="cloud-2">
        <ellipse cx="130" cy="170" rx="132" ry="22" fill="url(#dayCloudGrad)" opacity="0.88"/>
        <ellipse cx="205" cy="158" rx="95" ry="24" fill="url(#dayCloudGrad)" opacity="0.92"/>
        <ellipse cx="272" cy="172" rx="76" ry="16" fill="url(#dayCloudGrad)" opacity="0.82"/>
      </g>
    </g>{home_day_fx}"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_mode}

    <!-- Surface Fade -->
{surface_grad}
  </defs>

  <style>
{style_mode}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Minas Tirith Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}
  </g>

  <!-- Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    for src in (SRC_DAY, SRC_NIGHT):
        if not src.is_file():
            print(f"ERROR: Missing source matte painting: {src}", file=sys.stderr)
            return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_day = base64.b64encode(SRC_DAY.read_bytes()).decode("ascii")
    b64_night = base64.b64encode(SRC_NIGHT.read_bytes()).decode("ascii")

    jobs = [
        (b64_day, "light", "home", "minas-tirith-light-home.svg"),
        (b64_day, "light", "chat", "minas-tirith-light-chat.svg"),
        (b64_night, "dark", "home", "minas-tirith-dark-home.svg"),
        (b64_night, "dark", "chat", "minas-tirith-dark-chat.svg"),
    ]
    for b64_img, variant, surface, fname in jobs:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
