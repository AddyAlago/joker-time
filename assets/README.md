# Card artwork: sizes, filenames, and installation

[Project README](../README.md) · [Build and install on a watch](../docs/INSTALL.md)

The project works with its original placeholder cards. Add only the images
you want to replace; missing files fall back to those placeholders.

## Image sizes

| Asset | Canvas size | Notes |
| --- | --- | --- |
| Playing card | **71 × 95 px**; **142 × 190 px** also supported | Complete upright card, border, rank, and pips. |
| Back or zero image | **71 × 95 px**; **142 × 190 px** also supported | Any readable card-like illustration; no numbered zero card required. |
| Modifier background | Same card canvas | Blank texture with no rank or pips. |
| Seal | Same card canvas | Transparent overlay, with the seal positioned where it belongs. |
| Finished-card override | Same card canvas | Complete card with its treatment already applied. |
| AM/PM blind badge | **44 × 44 px** or **88 × 88 px** | Square RGBA PNG; transparent outside the badge. |

Use **PNG**, preferably **RGBA**. Keep transparent outside corners if desired.
RGB PNGs are accepted and converted to RGBA. Every image is resized to
**71 × 95 px using nearest-neighbor sampling**; exact multiples preserve pixel
art most predictably. The width-to-height ratio is **71:95**. Supply separate
files, not a sprite sheet. Keep ranks legible at a small size and do not rotate
the artwork: the watch applies the card angles.

## Playing cards and zero images

Create this structure inside the repository:

```text
assets/local/
  cards/
    spades/
      1.png        # Ace
      2.png
      ...
      10.png
      11.png       # Jack
      12.png       # Queen
    hearts/
      1.png ... 12.png
    diamonds/
      1.png ... 12.png
  zeros/
    back.png
    joker_01.png
    joker_02.png
    joker_03.png
    joker_04.png
    joker_05.png
    joker_06.png
    joker_07.png
    joker_08.png
    joker_09.png
```

The `...` notation means individual files for each intermediate rank. Use
lowercase directory names and numeric filenames exactly as shown.

| Clock position | Default artwork |
| --- | --- |
| Hour | `cards/spades/1.png` through `12.png` |
| Minute tens | `cards/hearts/1.png` through `5.png` |
| Minute ones | `cards/diamonds/1.png` through `9.png` |
| Any zero | Random choice from `zeros/back.png` and the nine `joker_XX.png` slots |

Ace means 1, Jack means 11, and Queen means 12. Do not create `0.png`; zeros use
the separate pool. Supplying all 12 ranks of all three suits is optional but
useful if you later change position suits in [design.json](design.json).

The zero images can be any art you supply; their filenames are slot identifiers.
They stay fixed until that clock position changes, and a random choice can
repeat. Missing slots use the original geometric placeholder images.

### Add more than nine zero images

The default pool has nine custom images plus the back, but it is configurable.
Add entries to `zeroPool` in `assets/design.json`, then provide matching files
under `assets/local/zeros/`. For example, adding `"joker_10"` and `"joker_11"`
lets the watch select `zeros/joker_10.png` and `zeros/joker_11.png`. Use unique
lowercase names containing only letters, numbers, and underscores; keep `back`
in the pool. Every configured image has an equal chance. Rebuild and reinstall
after changing the pool. Larger art sets should be checked with the memory
validator before distribution. No third-party artwork is included or downloaded.

## Optional modifier artwork

### AM/PM blind badges

The badge to the right of the seconds counter shows **Small Blind for AM** and
**Big Blind for PM**. It changes at midnight and noon using the watch's local
time. Original procedural badges are included as fallbacks. To supply your own,
use square PNGs in these slots:

```text
assets/local/blinds/am.png
assets/local/blinds/pm.png
```

Use **44 × 44 px** or **88 × 88 px**, with a transparent background outside the
chip. Unlike cards, these images are square and are normalized to 44 × 44 px.
They are hidden in the low-power always-on view.

### Card treatments

```text
assets/local/
  backgrounds/
    bonus.png
    mult.png
    wild.png
    glass.png
    steel.png
    gold.png
    lucky.png
  seals/
    gold.png
    red.png
    blue.png
    purple.png
  overrides/
    card_spades_5_holographic.png
    card_hearts_3_mult.png
```

**Backgrounds:** provide a complete blank card texture. The generator extracts
the dark/colored rank and pips from the base card and places them over this
background. Light card backgrounds and dark pips work best with this process.

**Seals:** use a transparent full-card canvas, not just a tightly cropped seal.
Position the seal on that canvas so it does not obscure important time markings.

**Overrides:** for complex artwork or a precise finish, supply a complete
finished card. This bypasses automatic compositing for that card and treatment.
Names follow `card_<suit>_<rank>_<treatment>.png`. Supported suits are `spades`,
`hearts`, and `diamonds`; ranks are 1–12. Treatment IDs are:

```text
standard, bonus, mult, wild, glass, steel, gold, lucky,
foil, holographic, polychrome, gold_seal, red_seal, blue_seal, purple_seal
```

## Build and install your art

From the repository root, with the build tools configured:

```powershell
python tools/build.py
```

This includes your local art in `artifacts/joker-time-debug.apk`. Pair and
connect to the watch, then install it:

```powershell
.\tools\install.ps1 -Serial 'WATCH_IP:DEBUGGING_PORT' -Activate
```

See the **[installation guide](../docs/INSTALL.md)** for build prerequisites,
pairing, and the complete commands. Copying images into a folder does not
change an installed face: **rebuild and reinstall after every artwork change**.

For preview-only updates:

```powershell
python tools/make_assets.py
python tools/generate_wff.py
python -m http.server 8765 --bind 127.0.0.1
```

Open **http://127.0.0.1:8765/preview/** and refresh after regenerating images.

## Use an external art folder

Your folder should directly contain `cards/`, `zeros/`, and any optional
directories, rather than an extra `assets/local/` nesting layer.

```powershell
python tools/build.py --art-dir 'C:/MyPrivateArt'
```

For preview generation:

```powershell
$env:JOKER_TIME_ART_DIR = 'C:/MyPrivateArt'
python tools/make_assets.py
```

## Git and artwork ownership

`assets/local/`, generated watch resources, previews, packages, and signing
keys are excluded by `.gitignore`. Do not force-add them. This repository
includes no game artwork or download tool. Use art you own or have permission
to use; imported art keeps its own license. A built APK contains your supplied
images, so check those permissions before distributing it.
