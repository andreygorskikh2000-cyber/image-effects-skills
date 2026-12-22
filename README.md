# Image effects skills

Two Claude skills that turn a photo, logo or icon into a flat, one-colour illustration.

| Dotted: `halftone-dots-illustration` | Pixelized: `pixel-dither-illustration` |
|---|---|
| ![Heart made of round yellow dots on blue](examples/dots.png) | ![Heart made of blue square pixels on beige](examples/pixels.png) |
| Round dots on a 45-degree grid; bigger dots mean more ink | Equal square cells; shade comes from how densely they are packed |

Each skill makes a matching PNG and SVG. With a Figma link, it builds the result in a copy beside the original.

## Install

In Claude Code, run these one at a time:

```
/plugin marketplace add andreygorskikh2000-cyber/image-effects-skills
/plugin install halftone-dots-illustration@image-effects-skills
/plugin install pixel-dither-illustration@image-effects-skills
```

You can install just one of them. If the skills don't show up, start a new session.

**Without the plugin system:** download this repository (Code > Download ZIP) and copy the folders `plugins/halftone-dots-illustration/skills/halftone-dots-illustration` and `plugins/pixel-dither-illustration/skills/pixel-dither-illustration` into `~/.claude/skills/`.

## Use

Attach an image, or paste a link to a Figma frame, and ask in your own words:

- "Make this photo dotted"
- "Turn this logo into pixel art, white on black"

Or start a skill by typing `/` and choosing its name. You can ask for other colours, sizes, bigger or smaller dots, or a layout with several copies.

## Requirements

- Python 3 with Pillow and numpy. Claude installs them if they are missing.
- Optional: the Figma connector, for working from Figma links.
- Optional: macOS 14 or later with Xcode Command Line Tools, for cutting an object out of a busy background automatically. Elsewhere, use an image with a plain or transparent background, or give Claude a mask.

## Update

```
/plugin marketplace update image-effects-skills
```
