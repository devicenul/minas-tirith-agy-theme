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
        "background": "#f6f7f9",
        "foreground": "#1c222b",
        "primary": "#1d4f8a",
        "primaryForeground": "#f9fbfd",
        "codeForeground": "#6e4d12",
        "sidebar": "#eceff4",
        "card": "#f0f2f6",
        "homeGlow": "#4a7eb824",
        "border": "#2c384a1f",
        "cardBorder": "#2c384a29",
        "link": "#1b5c94",
        "success": "#246942",
        "warning": "#915808",
        "error": "#b5332b",
        "sidebarStrong": "#e2e7ef",
        "cardStrong": "#e7ebf2",
        "borderStrong": "#222e4045",
        "cardBorderStrong": "#222e4054",
    },
    "syntax": {
        "comment": "#5b6676",
        "punctuation": "#525c6b",
        "property": "#1b5c94",
        "deleted": "#b5332b",
        "inserted": "#246942",
        "tag": "#1d4f8a",
        "constant": "#874e0c",
        "number": "#915808",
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
            "opacity": 0.42,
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
            "opacity": 0.74,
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
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
        ("syntax.comment / background", syntax["comment"], seeds["background"], 3.0),
        ("syntax.comment / card", syntax["comment"], seeds["card"], 3.0),
    ]
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_beacons_of_gondor() -> str:
    """Sequential chain-ignition of the Beacons of Gondor from Minas Tirith prow across the White Mountains!"""
    # (cx, cy, r_halo, r_core, cls)
    peaks = [
        (828, 198, 34, 6.2, "beacon-1"),  # Citadel Prow (ignites first!)
        (840, 108, 28, 5.2, "beacon-2"),  # High Mindolluin peak
        (462, 250, 26, 4.6, "beacon-3"),  # Mid-left White Mountain peak
        (322, 294, 22, 4.0, "beacon-4"),  # Far-mid peak
        (116, 354, 19, 3.5, "beacon-5"),  # Distant snow-capped peak
        (36, 368, 15, 2.8, "beacon-6"),   # Far horizon peak toward Rohan
    ]
    out = []
    for cx, cy, rh, rc, cls in peaks:
        out.append(
            f'<g class="{cls}">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#beaconHalo)" class="beacon-flicker" filter="url(#blurGlow)"/>'
            f'<ellipse cx="{cx}" cy="{cy - 1}" rx="{rc:.1f}" ry="{rc * 1.35:.1f}" fill="url(#beaconCore)" class="beacon-flicker" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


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
    out = []
    for cx, cy, rc, rh, dur, delay, cls in torches:
        out.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#torchHalo)" filter="url(#blurGlow)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="#ffe094" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_stars() -> str:
    stars = [
        (68, 42, 1.2, 4.7, -0.6), (144, 86, 1.0, 6.1, -2.9), (218, 34, 1.3, 5.3, -1.4),
        (292, 108, 1.0, 7.0, -4.2), (366, 52, 1.2, 4.5, -3.1), (442, 28, 1.1, 5.9, -0.9),
        (518, 92, 1.0, 6.7, -2.3), (594, 44, 1.3, 5.1, -3.8), (668, 76, 1.0, 7.3, -1.7),
        (742, 32, 1.2, 4.9, -4.5), (108, 162, 0.9, 6.3, -2.1), (254, 178, 1.0, 5.5, -0.4),
        (398, 146, 0.9, 6.9, -3.6), (556, 152, 0.9, 4.6, -1.9), (866, 36, 1.1, 5.7, -2.8),
    ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#edf4ff" class="star-twinkle" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay in stars
    )


def build_birds() -> str:
    """Distant white birds/eagles gliding slowly across the upper-left cerulean sky (Light mode)."""
    birds = [
        (180, 128, 1.0, 38.0, -4.0, "bird-a"),
        (215, 142, 0.82, 44.0, -14.0, "bird-b"),
        (520, 96, 0.75, 48.0, -22.0, "bird-a"),
        (555, 112, 0.68, 52.0, -31.0, "bird-b"),
    ]
    out = []
    for x, y, sc, dur, delay, cls in birds:
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<path d="M -6 1 Q -3 -2.5 0 0 Q 3 -2.5 6 1" fill="none" stroke="#f5f8fc" stroke-width="1.3" stroke-linecap="round" class="bird-flap"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    y_shift = -46 if surface == "home" else 0

    beacons_xml = build_beacons_of_gondor() if is_dark else ""
    torches_xml = build_city_torches() if is_dark else ""
    stars_xml = build_stars() if is_dark else ""
    birds_xml = "" if is_dark else build_birds()

    base_bg = "#0c1017" if is_dark else "#f6f7f9"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    if surface == "home":
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    if is_dark:
        mode_fx = f"""
    <!-- 2. Cool Moonlit Night Glaze on limestone walls and plains -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightCityGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Starlit Sky & Subtle High Mountain Mist -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      {stars_xml}
    </g>

    <!-- 4. Asynchronously Flickering White City Tier Torches -->
    <g id="city-torches" style="mix-blend-mode:screen">
      {torches_xml}
    </g>

    <!-- 5. The Beacons of Gondor (Sequential Peak-by-Peak Chain Ignition!) -->
    <g id="beacons-of-gondor" style="mix-blend-mode:screen">
      {beacons_xml}
    </g>"""
    else:
        mode_fx = f"""
    <!-- 2. Soft Drifting Mountain Clouds behind the White Mountains -->
    <g id="day-clouds" mask="url(#mountainSkyMask)">
      <g class="cloud-1" filter="url(#mountainCloud)">
        <ellipse cx="160" cy="94" rx="165" ry="38" fill="url(#dayCloudGrad)"/>
        <ellipse cx="235" cy="78" rx="115" ry="42" fill="url(#dayCloudGrad)"/>
      </g>
      <g class="cloud-2" filter="url(#mountainCloud)">
        <ellipse cx="140" cy="168" rx="145" ry="30" fill="url(#dayCloudGrad)" opacity="0.88"/>
        <ellipse cx="205" cy="154" rx="95" ry="32" fill="url(#dayCloudGrad)" opacity="0.92"/>
      </g>
    </g>

    <!-- 3. Distant Gliding White Birds / Eagles -->
    <g id="sky-birds" opacity="0.82">
      {birds_xml}
    </g>

    <!-- 4. Tiny Fluttering White Gondor Banners -->
    <g id="gondor-banners" fill="#f7f9fc" opacity="0.9">
      <path d="M 949 58 L 958 55 L 956 60 L 949 61 Z" class="banner-wave"/>
      <path d="M 828 196 L 836 193 L 835 198 L 828 199 Z" class="banner-wave" style="animation-delay:-0.8s"/>
      <path d="M 800 594 L 807 592 L 806 596 L 800 597 Z" class="banner-wave" style="animation-delay:-1.5s"/>
      <path d="M 846 594 L 853 592 L 852 596 L 846 597 Z" class="banner-wave" style="animation-delay:-0.4s"/>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
    <filter id="blurSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="16"/>
    </filter>
    <filter id="blurGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>
    <filter id="mountainCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.022" numOctaves="5" seed="18" result="rawNoise"/>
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
        <feFuncR type="linear" slope="1.03" intercept="-0.02"/>
        <feFuncG type="linear" slope="1.03" intercept="-0.02"/>
        <feFuncB type="linear" slope="1.04" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>

    <!-- Mountain Skyline Mask (clouds pass cleanly behind the White Mountains and Citadel spire) -->
    <mask id="mountainSkyMask">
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

    <!-- Night Twilight, Torch & Beacon Gradients -->
    <linearGradient id="nightCityGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="28%" stop-color="#4e6485" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#2c3f5e" stop-opacity="0.56"/>
    </linearGradient>
    <radialGradient id="beaconHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffcf5c" stop-opacity="0.95"/>
      <stop offset="35%" stop-color="#ff6b1a" stop-opacity="0.58"/>
      <stop offset="72%" stop-color="#b82406" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#6e0e02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="beaconCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="1"/>
      <stop offset="48%" stop-color="#ffb43b" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#e84a0c" stop-opacity="0.3"/>
    </radialGradient>
    <radialGradient id="torchHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd479" stop-opacity="0.82"/>
      <stop offset="45%" stop-color="#e88224" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#9e3808" stop-opacity="0"/>
    </radialGradient>

    <!-- Surface Fades -->
    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.14 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.24 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.52 if is_dark else 0.22}"/>
    </radialGradient>
  </defs>

  <style>
    /* Day Clouds, Banners and Distant Gliding Birds */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-320px); opacity: 0; }}
      10% {{ opacity: 0.9; }}
      88% {{ opacity: 0.9; }}
      100% {{ transform: translateX(1220px); opacity: 0; }}
    }}
    @keyframes birdGlideA {{
      0% {{ transform: translate(-80px, 12px); opacity: 0; }}
      14% {{ opacity: 0.9; }}
      50% {{ transform: translate(110px, -18px); opacity: 0.9; }}
      86% {{ opacity: 0.85; }}
      100% {{ transform: translate(290px, 8px); opacity: 0; }}
    }}
    @keyframes birdGlideB {{
      0% {{ transform: translate(260px, -10px); opacity: 0; }}
      15% {{ opacity: 0.85; }}
      55% {{ transform: translate(70px, 14px); opacity: 0.85; }}
      85% {{ opacity: 0.8; }}
      100% {{ transform: translate(-90px, -6px); opacity: 0; }}
    }}
    @keyframes birdFlap {{
      0%, 100% {{ transform: scaleY(1); }}
      50% {{ transform: scaleY(0.35); }}
    }}
    @keyframes bannerWave {{
      0%, 100% {{ transform: skewY(0deg) scaleX(1); }}
      50% {{ transform: skewY(6deg) scaleX(0.86); }}
    }}
    .cloud-1 {{ animation: cloudFloat 148s linear infinite -32s; }}
    .cloud-2 {{ animation: cloudFloat 176s linear infinite -104s; }}
    .bird-a {{ animation: birdGlideA 42s ease-in-out infinite; }}
    .bird-b {{ animation: birdGlideB 48s ease-in-out infinite; }}
    .bird-flap {{ transform-box: fill-box; transform-origin: center; animation: birdFlap 1.2s ease-in-out infinite; }}
    .banner-wave {{ transform-box: fill-box; transform-origin: left center; animation: bannerWave 2.4s ease-in-out infinite; }}

    /* Night Stars, Asynchronous Torches and Sequential Beacons of Gondor (70s cycle) */
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.28; transform: scale(0.82); }}
      50% {{ opacity: 1; transform: scale(1.22); }}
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
    @keyframes beaconFlicker {{
      0%, 100% {{ transform: scale(0.94); }}
      40% {{ transform: scale(1.08); }}
      75% {{ transform: scale(0.98); }}
    }}
    @keyframes beacon1 {{
      0%, 10% {{ opacity: 0; }}
      14%, 80% {{ opacity: 1; }}
      90%, 100% {{ opacity: 0; }}
    }}
    @keyframes beacon2 {{
      0%, 17% {{ opacity: 0; }}
      21%, 82% {{ opacity: 1; }}
      91%, 100% {{ opacity: 0; }}
    }}
    @keyframes beacon3 {{
      0%, 24% {{ opacity: 0; }}
      28%, 84% {{ opacity: 1; }}
      92%, 100% {{ opacity: 0; }}
    }}
    @keyframes beacon4 {{
      0%, 31% {{ opacity: 0; }}
      35%, 86% {{ opacity: 1; }}
      93%, 100% {{ opacity: 0; }}
    }}
    @keyframes beacon5 {{
      0%, 38% {{ opacity: 0; }}
      42%, 88% {{ opacity: 1; }}
      94%, 100% {{ opacity: 0; }}
    }}
    @keyframes beacon6 {{
      0%, 45% {{ opacity: 0; }}
      49%, 90% {{ opacity: 1; }}
      96%, 100% {{ opacity: 0; }}
    }}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.4s ease-in-out infinite; }}
    .torch-a {{ animation: torchA 4.9s ease-in-out infinite; }}
    .torch-b {{ animation: torchB 6.1s ease-in-out infinite; }}
    .torch-c {{ animation: torchC 5.5s ease-in-out infinite; }}
    .beacon-flicker {{ transform-box: fill-box; transform-origin: center; animation: beaconFlicker 1.9s ease-in-out infinite; }}
    .beacon-1 {{ animation: beacon1 70s ease-in-out infinite; }}
    .beacon-2 {{ animation: beacon2 70s ease-in-out infinite; }}
    .beacon-3 {{ animation: beacon3 70s ease-in-out infinite; }}
    .beacon-4 {{ animation: beacon4 70s ease-in-out infinite; }}
    .beacon-5 {{ animation: beacon5 70s ease-in-out infinite; }}
    .beacon-6 {{ animation: beacon6 70s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(140px); opacity: 0.82; }}
      .cloud-2 {{ transform: translateX(520px); opacity: 0.74; }}
      .torch-a, .torch-b, .torch-c {{ opacity: 0.85; }}
      .beacon-1, .beacon-2, .beacon-3, .beacon-4, .beacon-5, .beacon-6 {{ opacity: 0.92; }}
      .star-twinkle {{ opacity: 0.8; }}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Minas Tirith Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}
  </g>

  <!-- 6. Surface-specific edge glaze / Home bottom fade -->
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
