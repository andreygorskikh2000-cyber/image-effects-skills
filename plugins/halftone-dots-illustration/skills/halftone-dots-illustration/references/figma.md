# Working in Figma

Read this when the user gives a Figma link. The source is duplicated, the copy goes to its right with a 40 px gap, and the illustration is made inside the copy. The original stays untouched, so the user can compare the two.

The link is the user's go-ahead for adding this one copy. Don't change, move or delete anything else in the file.

## 1. Read the link

- `figma.com/design/FILEKEY/...?node-id=12-34` gives the file key and layer `12:34`. For `/branch/BRANCHKEY/`, use the branch key.
- No `node-id`, or it points at a page, a section or a component set: ask for a link to the frame or image itself (in Figma: right-click > Copy link to selection).
- If the Figma tools are missing or refuse access, say so, make the files in Claude if you have the image, and explain that the SVG can be dragged into Figma.

Load the `figma-use` skill, and the companion it asks for before edits, then call `create_session`. Pass its session id to every call.

## 2. Find the picture

Look at the layer with `get_screenshot`, and at its structure with `get_metadata` or a read-only `use_figma` (type, size, children, which layers have an IMAGE fill). Pick the target, the layer that will be replaced:

| The link points at | Target | `CLEAR` |
|---|---|---|
| An image layer | That layer | false |
| A frame with one image among text, buttons etc. | The image layer inside. Everything else stays | false |
| A frame that is itself the picture (a drawing, logo, or image and nothing else) | The frame | true |
| An empty frame, for an image the user uploaded in Claude | The frame | true |
| A frame with several images | Ask which one, unless the user said all; then repeat steps 5-6 per image in the same copy | false |

If the user already uploaded an image or approved an illustration in this conversation and then sent a link, use that picture, with the same settings.

## 3. Get the source image

Skip this for an uploaded image. Otherwise call `download_assets` on the target layer and download the `export`: it shows the picture as cropped in the design. If the layer is under about 800 px, use the original from `rawImages` instead when it isn't cropped differently.

## 4. Make the illustration

Run the script as usual, with `--size` equal to the target's width x height, rounded, and `--in-place`, so the subject stays where it was in the design. (Leave `--in-place` out for an uploaded image going into an empty frame.) Keep dots and cells at 4 px or more so they stay visible in a small layer. Check the PNG before touching the file.

## 5. Duplicate

Fill in the constants at the top of `scripts/figma_duplicate.js` and send it through `use_figma`. Keep the returned ids. For a layer nested in a bigger design, the copy goes 40 px to the right of the outermost frame, because right beside the layer it would cover the design. If that spot is taken, it goes past whatever is there, 40 px on.

## 6. Put the result in the copy

- **SVG (default, editable vectors).** Call `upload_assets` with `count: 1` and `currentPageId` = `pageId`, and POST the file to the returned URL within 10 minutes: `curl -F "file=@art.svg;type=image/svg+xml" "URL"`. The response gives `placedOnNodeId`: use it as `ART_ID`. Then fill in `scripts/figma_place.js` and run it through `use_figma`.
- **PNG, for more than about 15,000 dots**, which can make the file heavy (8,000 import fine), or when the user asks for an image. Make the PNG at 2x (double `--size` and the dot or cell size), then call `upload_assets` with `nodeIds: [targetId]` and POST it with `type=image/png`. It becomes the layer's image fill, and `figma_place.js` isn't needed. If `CLEAR` is true, remove the target's children in the copy first.

If a step fails halfway, remove only the copy and the uploaded layer you made, then start again from step 5.

## 7. Check and report

Take one `get_screenshot` of the copy. The picture should fill the same area as the original, with text and other layers still in place. Then send the user a link to the copy (`node-id` = `copyId` with `-` for `:`) and name the ink, ground and dot or cell size. Mention it if the 40 px spot was taken.
