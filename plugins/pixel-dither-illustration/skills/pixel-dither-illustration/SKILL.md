---
name: pixel-dither-illustration
description: Turn an image into a static one-colour pixel illustration made of equal square cells with ordered Bayer 8x8 dithering, exported as matching PNG and SVG. Works on images uploaded in Claude and on Figma links, where it builds the result in a copy beside the original. Use whenever the user wants a square, pixel, pixelated, dithered, 1-bit, bitmap, 8-bit or retro-computer look from a photo, logo, icon or object, asks for the square effect or filter like the blue key on beige, or wants a poster, hero or cover picture in this pixel style, even if they never say dither. For round dots or halftone, use halftone-dots-illustration instead.
---

# Pixel dither illustration

Turns source images into a flat, one-colour print made of equal square cells, each fully on or off. The bundled script does the drawing, so results are repeatable and the PNG and SVG match. Your part is choosing the picture, the cutout and the layout, then looking at the result.

The style: every cell is the same size and either inked or empty. Shade comes only from how densely the cells are packed: solid, then checkerboard, then scattered squares. Defaults are blue `#0C0BDC` on warm beige `#EDE7DA`.

## Where the picture comes from

- **An image uploaded in Claude (or a local file):** make the illustration here with the workflow below. When you deliver it, add that you can also build it in Figma, and ask for a link to the frame if they want that. Offer this once, and don't touch Figma until they send a link.
- **A link to a Figma frame or image:** follow [references/figma.md](references/figma.md). The source is duplicated, the copy goes to its right with a 40 px gap, and the result is made inside the copy.

## Workflow

1. **Look at the source image.** Decide what the subject is and whether it should be cut out (an object: the usual case) or printed edge to edge (a scene: `--cutout none`). If there is no image, ask for one, or for a Figma link.
2. **Run the script.** It needs Python 3 with Pillow and numpy. If they are missing, install them in a virtual environment outside the user's project.

   ```bash
   python3 <skill-dir>/scripts/dither.py photo.jpg -o out/key
   ```

   This writes `key.png` and `key.svg`.
3. **Open the PNG and check it** against the list below. Adjust and rerun; expect one to three rounds.
4. **Deliver both files**, and state the ink, the ground and the cell size so the user can match them in the next picture. For an uploaded image, end with the Figma offer, for example: "I can also build this in Figma. If you'd like that, send me a link to the frame."

## Settings

| Need | Option |
|---|---|
| Canvas | `--size 1600x1600` |
| Colours | `--ink "#0C0BDC" --ground "#EDE7DA"`; `--ground none` for transparent |
| Cell size | `--cell 16`: whole px (default 1% of the long side). About 100 cells across suits one simple object; scenes need 200 or more, so use `--cell 8` on a 1600 px canvas |
| Subject size, centred | `--scale 0.86` (share of the canvas) |
| Subject exactly where it is in the source | `--in-place` |
| Scattered or cropped layout | `--place X,Y,SCALE[,ROT[,N]]`, repeatable |
| Less / more ink in the midtones | `--gamma 1.6` / `--gamma 0.7` (default 1) |
| Clearer small features (a face, a logo) | `--detail 1` (0-3, default 0) |
| Simpler shapes, less texture | `--blur 1.2` (in grid steps) |
| Swap which tones get ink | `--polarity light` or `dark` |

**Layout.** `--place` puts a copy at centre X,Y (0-1), with its longest side SCALE x the canvas width, rotated ROT degrees clockwise, from image N (1-based, in the order given). Later copies sit on top. Centres near or past the edge bleed off, and varied sizes and angles keep repeats from looking stamped. Leave an open area if text will go over the picture:

```bash
python3 <skill-dir>/scripts/dither.py lemon.png -o out/poster --size 980x1372 \
  --place 0.2,0.32,0.46 --place 0.93,0.21,0.62,-50 --place 0.05,0.52,0.42,10 --place 0.65,0.11,0.17,-60
```

**Cutout.** `auto` tries transparency, then a flat background, then (on macOS 14+) Apple's on-device subject detection. The script prints which one it used.
- Background-coloured holes, such as a key ring or a mug handle, need `--holes`. Leave it off when the subject has highlights in the background colour, because they would be punched out too.
- A shadow left under the object: raise `--tol` (default 28). Parts of the object missing: lower it.
- Scraps such as part of a chair, or a wrong cutout: save it with `--save-mask mask.png`, paint over it (white = subject) and pass `--cutout mask.png`.

**Flat art.** Logos, icons and silhouettes have no light and shade, so the script models them as an inflated 3D form (`--relief`, switched on automatically). Turn the light with `--light DEGREES` (clockwise from the top). Use `--relief 0` for a plain flat print, or about `0.4` to add volume to a dull photo.

**People and other detailed subjects.** With the defaults a face turns into one solid blob. Use a finer grid, less smoothing and local contrast. Start from `--cell` at 0.3% of the long side with `--blur 0.3 --detail 2 --floor 0.05`. Then zoom in on the face: eyes, nose and mouth should be readable.

**Ink direction.** By default light ink on a dark ground prints the highlights, and dark ink on a light ground prints the shadows. Either way the picture reads as a positive.

HEIC and SVG sources need converting to PNG first.

## Check the PNG

- The subject is recognisable at thumbnail size. If not, use a closer crop, a larger `--scale`, or a slightly smaller cell.
- It has all three tones: sparse, middle and solid. The script prints the split. If nearly everything is one tone, change `--gamma` or `--contrast`.
- The outline is complete, with no background scraps. Fix the cutout, or raise `--floor` if the faint side disappears.
- Cells are crisp squares with no smoothing. View and export at 100% or a whole multiple, because resizing by other amounts makes cells uneven. For another size, rerun with a new `--size` or use the SVG.

## Keep the look

One ink on one flat ground, no gradients, soft edges, outlines or drop shadows. Use the same canvas size and cell size for every picture in a set, since a changing grid is what makes a set look mismatched. The SVG holds all the ink as one path, so it can be recoloured with a single fill.
