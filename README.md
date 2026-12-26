# Minas Tirith (The White City)

A paired **Light & Dark** Antigravity UI theme set at the seven-tiered White City of Gondor — crisp limestone ivory and royal Gondor blue by day, moonlit storm-slate and blazing beacon-fire amber by night, backed by photorealistic animated SVG wallpapers.

| Light Mode | Dark Mode |
| :---: | :---: |
| ![Minas Tirith — Light](docs/preview-light.jpg) | ![Minas Tirith — Dark](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, Gondor banners flutter in the mountain wind by day, and by night the Beacons of Gondor ignite peak-by-peak along the White Mountains toward Rohan.*

## What's Inside

- **Light Mode (`minas-tirith-light`)** — Bright limestone ivory (`#eaedf2`), deep slate ink (`#191f28`), royal Gondor blue primary (`#1a477d`), bronze-steel inline code (`#63440e`), and crisp mountain-sky links (`#175285`).
  - Soft fractal-noise mountain clouds drifting behind Mount Mindolluin and the White Mountains.
  - Tiny white Gondor banners fluttering along the battlements and distant white birds/eagles gliding in the upper sky.
- **Dark Mode (`minas-tirith-dark`)** — Midnight storm-slate (`#0c1017`), cool silver-white text (`#e4eaf2`), beacon-fire amber primary (`#f09432`), torchlight-gold inline code (`#f5cf7d`), and moonlit steel-blue links (`#84bde8`).
  - **The Beacons of Gondor:** On a slow ~70s cycle, the beacon on the Citadel prow ignites first — then fires cascade peak-by-peak across all five receding White Mountain summits toward Rohan before fading back into the starry night!
  - Asynchronously flickering torchlight tucked across the seven tiers of the White City, plus twinkling stars and drifting mountain mist.

All color pairs pass WCAG 2.1 contrast checks automatically, all four SVGs stay well under `400 KiB` (zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `minas-tirith-theme.zip` from the [Releases](https://github.com/devicenul/minas-tirith-agy-theme/releases) page — or grab all nine realms in one install with the [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/minas-tirith/
     plugin.json
     README.md
     themes/
       minas-tirith-light.json
       minas-tirith-dark.json
     assets/
       minas-tirith-light-home.svg
       minas-tirith-light-chat.svg
       minas-tirith-dark-home.svg
       minas-tirith-dark-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/minas-tirith-agy-theme.git
mkdir -p ~/.gemini/config/plugins/minas-tirith
cp -r minas-tirith-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/minas-tirith/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **Minas Tirith**, and click **Apply** on the theme card (or pick **Minas Tirith** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to preview both Light and Dark scenes.
- **Revert:** Switch back to `Default` under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/minas-tirith/`.

## Tweaking & Rebuilding

Built deterministically with stdlib Python 3:

```bash
python3 -B tools/generate.py
```

Regenerates both theme JSONs and all four animated SVGs while enforcing WCAG contrast, XML well-formedness, and the `<= 400 KiB` SVG budget (identical to [CI](.github/workflows/build.yml)).
