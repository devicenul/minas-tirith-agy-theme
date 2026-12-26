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
        "sidebar": "#dfe4ec",
        "card": "#e4e8f0",
        "homeGlow": "#4070a824",
        "border": "#26314224",
        "cardBorder": "#2631422e",
        "link": "#175285",
        "success": "#1f5e3b",
        "warning": "#824f05",
        "error": "#a62d26",
        "sidebarStrong": "#d5dce6",
        "cardStrong": "#dbe1eb",
        "borderStrong": "#1e293b4a",
        "cardBorderStrong": "#1e293b59",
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
            "opacity": 0.34,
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
            "opacity": 0.58,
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
        (828, 198, 34, 6.2, "beacon-1", 1.63, -0.41, 1.39, -0.83),  # Citadel Prow
        (840, 108, 28, 5.2, "beacon-2", 2.11, -1.17, 1.79, -0.52),  # High Mindolluin peak
        (462, 250, 26, 4.6, "beacon-3", 1.87, -0.73, 1.57, -1.11),  # Mid-left White Mountain peak
        (322, 294, 22, 4.0, "beacon-4", 2.33, -1.61, 1.99, -0.29),  # Far-mid peak
        (116, 354, 19, 3.5, "beacon-5", 1.73, -0.94, 1.49, -0.67),  # Distant snow-capped peak
        (36, 368, 15, 2.8, "beacon-6", 2.51, -1.89, 2.19, -1.34),   # Far horizon peak toward Rohan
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
    # 2 faint wind-blown ember sparks peeling off lit Citadel Prow & Mindolluin beacons
    # Outer gate class syncs strictly to each beacon's 70s lit window so sparks never drift while unlit.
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
    """Drifting high mountain mist along the White Mountains ridge in Dark mode."""
    op = "0.88" if is_home else "0.52"
    wisps = [
        (195, 340, 175, 28, 47.3, -11.4),
        (430, 268, 195, 32, 61.7, -29.8),
        (670, 196, 160, 26, 73.1, -44.2),
    ]
    inner = "\n        ".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#mountainMistGrad)" '
        f'class="mist-drift" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for cx, cy, rx, ry, dur, delay in wisps
    )
    return f'<g id="mountain-mist" opacity="{op}" style="mix-blend-mode:screen">\n        {inner}\n      </g>'


def build_birds() -> str:
    """Distant white birds/eagles gliding slowly across the upper-left cerulean sky (Light Home)."""
    # (x, y, scale, glide_dur, glide_delay, cls, flap_dur, flap_delay)
    birds = [
        (180, 128, 1.00, 37.3, -5.2, "bird-a", 1.13, -0.21),
        (215, 142, 0.82, 43.9, -16.8, "bird-b", 1.31, -0.64),
        (520, 96, 0.75, 51.7, -27.4, "bird-a", 1.49, -0.97),
        (555, 112, 0.68, 59.3, -41.1, "bird-b", 1.67, -0.38),
    ]
    out = []
    for x, y, sc, g_dur, g_del, cls, f_dur, f_del in birds:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{g_dur:.1f}s;animation-delay:{g_del:.1f}s">'
            f'<path d="M -6 1 Q -3 -2.5 0 0 Q 3 -2.5 6 1" fill="none" stroke="#f5f8fc" '
            f'stroke-width="1.3" stroke-linecap="round" class="bird-flap" '
            f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -46 if is_home else 0

    base_bg = "#0c1017" if is_dark else "#eaedf2"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    if is_home:
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        surface_grad = f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.22 if is_dark else 0.05}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.34 if is_dark else 0.12}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.58 if is_dark else 0.24}"/>
    </radialGradient>"""

    if is_dark:
        beacons_xml = build_beacons_of_gondor(is_home)
        torches_xml = build_city_torches()
        stars_xml = build_stars()
        mist_xml = build_mountain_mist(is_home)
        torch_op = "1" if is_home else "0.74"
        beacon_op = "1" if is_home else "0.52"

        defs_mode = """    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>

    <!-- Night Twilight, Mist, Torch & Beacon Gradients -->
    <linearGradient id="nightCityGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="28%" stop-color="#4e6485" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#2c3f5e" stop-opacity="0.56"/>
    </linearGradient>
    <radialGradient id="mountainMistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#a8c0de" stop-opacity="0.16"/>
      <stop offset="58%" stop-color="#6e89ad" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#334866" stop-opacity="0"/>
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
    </radialGradient>
    <linearGradient id="shootingStarTail" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f4f9ff" stop-opacity="0.92"/>
      <stop offset="30%" stop-color="#c8e2ff" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#8eb8eb" stop-opacity="0"/>
    </linearGradient>"""

        calm_only_css = "" if is_home else "\n    .calm-only { display: none; }\n    .beacon-ambient { opacity: 0.85; }"
        beacon_css = f"""    @keyframes beacon1 {{
      0%, 8% {{ opacity: 0; transform: scale(0.75); }}
      10.5% {{ opacity: 1; transform: scale(1.18); }}
      13%, 80% {{ opacity: 0.95; transform: scale(1); }}
      90%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    @keyframes beacon2 {{
      0%, 14% {{ opacity: 0; transform: scale(0.75); }}
      16.5% {{ opacity: 1; transform: scale(1.18); }}
      19%, 82% {{ opacity: 0.95; transform: scale(1); }}
      91%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    @keyframes beacon3 {{
      0%, 23% {{ opacity: 0; transform: scale(0.75); }}
      25.5% {{ opacity: 1; transform: scale(1.18); }}
      28%, 84% {{ opacity: 0.95; transform: scale(1); }}
      92%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    @keyframes beacon4 {{
      0%, 30% {{ opacity: 0; transform: scale(0.75); }}
      32.5% {{ opacity: 1; transform: scale(1.18); }}
      35%, 86% {{ opacity: 0.95; transform: scale(1); }}
      93%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    @keyframes beacon5 {{
      0%, 40% {{ opacity: 0; transform: scale(0.75); }}
      42.5% {{ opacity: 1; transform: scale(1.18); }}
      45%, 88% {{ opacity: 0.95; transform: scale(1); }}
      94%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    @keyframes beacon6 {{
      0%, 49% {{ opacity: 0; transform: scale(0.75); }}
      51.5% {{ opacity: 1; transform: scale(1.18); }}
      54%, 90% {{ opacity: 0.95; transform: scale(1); }}
      96%, 100% {{ opacity: 0; transform: scale(0.85); }}
    }}
    .beacon-1 {{ transform-box: fill-box; transform-origin: center; animation: beacon1 70s ease-in-out infinite -7s; }}
    .beacon-2 {{ transform-box: fill-box; transform-origin: center; animation: beacon2 70s ease-in-out infinite -7s; }}
    .beacon-3 {{ transform-box: fill-box; transform-origin: center; animation: beacon3 70s ease-in-out infinite -7s; }}
    .beacon-4 {{ transform-box: fill-box; transform-origin: center; animation: beacon4 70s ease-in-out infinite -7s; }}
    .beacon-5 {{ transform-box: fill-box; transform-origin: center; animation: beacon5 70s ease-in-out infinite -7s; }}
    .beacon-6 {{ transform-box: fill-box; transform-origin: center; animation: beacon6 70s ease-in-out infinite -7s; }}
    @keyframes beaconSparkGate1 {{
      0%, 11% {{ opacity: 0; }}
      14%, 79% {{ opacity: 1; }}
      88%, 100% {{ opacity: 0; }}
    }}
    @keyframes beaconSparkGate2 {{
      0%, 17% {{ opacity: 0; }}
      20%, 81% {{ opacity: 1; }}
      89%, 100% {{ opacity: 0; }}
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
    .beacon-spark-gate-1 {{ animation: beaconSparkGate1 70s ease-in-out infinite -7s; }}
    .beacon-spark-gate-2 {{ animation: beaconSparkGate2 70s ease-in-out infinite -7s; }}
    .beacon-spark-a {{ transform-box: fill-box; transform-origin: center; animation: beaconSparkA 6.7s ease-out infinite -1.9s; }}
    .beacon-spark-b {{ transform-box: fill-box; transform-origin: center; animation: beaconSparkB 8.3s ease-out infinite -4.3s; }}
    /* Faint Shooting Star High Above Mindolluin (47s cycle, -11s delay, ~1.3s streak) */
    @keyframes shootingStar {{
      0%, 38.0% {{ transform: translate(0px, 0px); opacity: 0; }}
      38.6% {{ transform: translate(-36px, 13.5px); opacity: 0.78; }}
      39.9% {{ transform: translate(-128px, 48px); opacity: 0.58; }}
      40.8%, 100% {{ transform: translate(-185px, 69px); opacity: 0; }}
    }}
    .shooting-star-streak {{ animation: shootingStar 47s linear infinite -11s; }}{calm_only_css}"""

        reduced_beacons = (
            ".beacon-1, .beacon-2, .beacon-3, .beacon-4, .beacon-5, .beacon-6 { opacity: 0.92; transform: none; }\n"
            "      .beacon-spark-a, .beacon-spark-b { opacity: 0; display: none; }\n"
            "      .shooting-star-streak { opacity: 0; display: none; }"
            + ("" if is_home else "\n      .beacon-ambient { opacity: 0.72; }")
        )

        style_mode = f"""    /* Night Stars, High Mountain Mist, Asynchronous Torches and Beacons of Gondor */
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.28; transform: scale(0.82); }}
      50% {{ opacity: 1; transform: scale(1.22); }}
    }}
    @keyframes mistDrift {{
      0%, 100% {{ transform: translate(-26px, 2px); opacity: 0.42; }}
      50% {{ transform: translate(34px, -4px); opacity: 0.86; }}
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
      0%, 100% {{ transform: scale(0.93); opacity: 0.84; }}
      38% {{ transform: scale(1.09); opacity: 1.0; }}
      72% {{ transform: scale(0.97); opacity: 0.89; }}
    }}
    @keyframes beaconCoreFlicker {{
      0%, 100% {{ transform: scale(0.95); opacity: 0.90; }}
      31% {{ transform: scale(1.06); opacity: 1.0; }}
      64% {{ transform: scale(0.92); opacity: 0.86; }}
      84% {{ transform: scale(1.04); opacity: 0.98; }}
    }}
{beacon_css}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.4s ease-in-out infinite; }}
    .mist-drift {{ animation: mistDrift 53s ease-in-out infinite; }}
    .torch-a {{ animation: torchA 4.9s ease-in-out infinite; }}
    .torch-b {{ animation: torchB 6.1s ease-in-out infinite; }}
    .torch-c {{ animation: torchC 5.5s ease-in-out infinite; }}
    .beacon-halo-flicker {{ transform-box: fill-box; transform-origin: center; animation: beaconHaloFlicker 1.9s ease-in-out infinite; }}
    .beacon-core-flicker {{ transform-box: fill-box; transform-origin: center; animation: beaconCoreFlicker 1.7s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .torch-a, .torch-b, .torch-c {{ opacity: 0.85; }}
      {reduced_beacons}
      .star-twinkle {{ opacity: 0.8; }}
      .mist-drift {{ opacity: 0.58; }}
    }}"""

        calm_star_cls = "" if is_home else ' class="calm-hide"'
        shooting_star_xml = f"""
      <!-- Faint shooting star above Mindolluin -->
      <g id="shooting-star" opacity="0.62"{calm_star_cls}>
        <g transform="translate(620,80)">
          <g class="shooting-star-streak">
            <line x1="0" y1="0" x2="62" y2="-23" stroke="url(#shootingStarTail)" stroke-width="1.35" stroke-linecap="round"/>
            <circle cx="0" cy="0" r="1.45" fill="#f7fbff"/>
          </g>
        </g>
      </g>"""

        mode_fx = f"""
    <!-- 2. Cool Moonlit Night Glaze on limestone walls and plains -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightCityGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Starlit Sky & Drifting High Mountain Mist -->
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
    </g>"""
    else:
        defs_mode = """    <filter id="mountainCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.022" numOctaves="3" seed="18" result="rawNoise"/>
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

    <!-- Mountain Skyline Mask (clouds pass cleanly behind the White Mountains and Citadel spire) -->
    <mask id="mountainSkyMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1070 0 L 975 110 L 950 48 L 938 115 L 880 120 L 840 105 L 745 180 L 580 265 L 462 248 L 322 290 L 185 375 L 116 350 L 36 365 L 0 385 Z"
            fill="#ffffff"/>
    </mask>

    <!-- Day Cloud Gradient -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="44%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.94"/>
      <stop offset="50%" stop-color="#f2f7fc" stop-opacity="0.78"/>
      <stop offset="80%" stop-color="#dceaf7" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#cfe2f5" stop-opacity="0"/>
    </radialGradient>
    <!-- Soft Pelennor Fields Cloud Shadow Gradient -->
    <radialGradient id="pelennorShadowGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#28384a" stop-opacity="0.11"/>
      <stop offset="56%" stop-color="#2c3e52" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#2c3e52" stop-opacity="0"/>
    </radialGradient>"""

        birds_xml = build_birds()
        calm_day_cls = "" if is_home else ' class="calm-hide"'
        home_day_css = """    @keyframes birdGlideA {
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
      0%, 100% { transform: scaleY(1); }
      22% { transform: scaleY(0.32); }
      44% { transform: scaleY(0.96); }
      65%, 88% { transform: scaleY(0.82); }
    }
    @keyframes bannerWave {
      0%, 100% { transform: skewY(0deg) scaleX(1); }
      38% { transform: skewY(6deg) scaleX(0.86); }
      72% { transform: skewY(2deg) scaleX(0.95); }
    }
    .bird-a { animation: birdGlideA 43.9s ease-in-out infinite; }
    .bird-b { animation: birdGlideB 51.7s ease-in-out infinite; }
    .bird-flap { transform-box: fill-box; transform-origin: center; animation: birdFlap 1.31s ease-in-out infinite; }
    .banner-wave { transform-box: fill-box; transform-origin: left center; animation: bannerWave 2.53s ease-in-out infinite; }"""
        home_day_fx = f"""
    <!-- 3. Distant Gliding White Birds / Eagles -->
    <g id="sky-birds" opacity="0.82"{calm_day_cls}>
      {birds_xml}
    </g>

    <!-- 4. Tiny Fluttering White Gondor Banners -->
    <g id="gondor-banners" fill="#f7f9fc" opacity="0.9"{calm_day_cls}>
      <path d="M 949 58 L 958 55 L 956 60 L 949 61 Z" class="banner-wave" style="animation-duration:2.17s;animation-delay:-0.31s"/>
      <path d="M 828 196 L 836 193 L 835 198 L 828 199 Z" class="banner-wave" style="animation-duration:2.53s;animation-delay:-1.14s"/>
      <path d="M 800 594 L 807 592 L 806 596 L 800 597 Z" class="banner-wave" style="animation-duration:2.89s;animation-delay:-1.87s"/>
      <path d="M 846 594 L 853 592 L 852 596 L 846 597 Z" class="banner-wave" style="animation-duration:3.19s;animation-delay:-0.73s"/>
    </g>"""

        style_mode = f"""    /* Day Clouds, Pelennor Cloud Shadows, Banners and Distant Gliding Birds */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-320px); opacity: 0; }}
      10% {{ opacity: 0.9; }}
      88% {{ opacity: 0.9; }}
      100% {{ transform: translateX(1220px); opacity: 0; }}
    }}
    @keyframes pelennorShadowDrift {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      12% {{ opacity: 1; }}
      86% {{ opacity: 1; }}
      100% {{ transform: translateX(1260px); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 149s linear infinite -37s; }}
    .cloud-2 {{ animation: cloudFloat 181s linear infinite -109s; }}
    .cloud-shadow-1 {{ animation: pelennorShadowDrift 79s linear infinite -23s; }}
    .cloud-shadow-2 {{ animation: pelennorShadowDrift 113s linear infinite -67s; }}
{home_day_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(140px); opacity: 0.82; }}
      .cloud-2 {{ transform: translateX(520px); opacity: 0.74; }}
      .cloud-shadow-1 {{ transform: translateX(180px); opacity: 0.72; }}
      .cloud-shadow-2 {{ transform: translateX(620px); opacity: 0.64; }}
      .bird-a {{ transform: translate(65px, -8px); opacity: 0.85; }}
      .bird-b {{ transform: translate(115px, 4px); opacity: 0.80; }}
    }}"""

        shadow_op = "0.95" if is_home else "0.68"
        mode_fx = f"""
    <!-- 2. Soft Drifting Mountain Clouds behind the White Mountains (static inner filter for GPU cache) -->
    <g id="day-clouds" mask="url(#mountainSkyMask)">
      <g class="cloud-1">
        <g filter="url(#mountainCloud)">
          <ellipse cx="160" cy="94" rx="165" ry="38" fill="url(#dayCloudGrad)"/>
          <ellipse cx="235" cy="78" rx="115" ry="42" fill="url(#dayCloudGrad)"/>
        </g>
      </g>
      <g class="cloud-2">
        <g filter="url(#mountainCloud)">
          <ellipse cx="140" cy="168" rx="145" ry="30" fill="url(#dayCloudGrad)" opacity="0.88"/>
          <ellipse cx="205" cy="154" rx="95" ry="32" fill="url(#dayCloudGrad)" opacity="0.92"/>
        </g>
      </g>
    </g>

    <!-- 2b. Ultra-Subtle Drifting Cloud Shadows across the Pelennor Plains -->
    <g id="pelennor-cloud-shadows" opacity="{shadow_op}" style="mix-blend-mode:multiply">
      <ellipse cx="140" cy="642" rx="235" ry="42" fill="url(#pelennorShadowGrad)" class="cloud-shadow-1"/>
      <ellipse cx="180" cy="702" rx="285" ry="50" fill="url(#pelennorShadowGrad)" class="cloud-shadow-2"/>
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
