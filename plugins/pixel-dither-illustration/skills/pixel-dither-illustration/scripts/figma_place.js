// use_figma, step 2: move the uploaded SVG into the copy, in place of the original picture.
const COPY_ID = "COPY_ID";     // from step 1
const TARGET_ID = "TARGET_ID"; // targetId from step 1
const PAGE_ID = "PAGE_ID";
const ART_ID = "";             // the imported SVG's layer, if the upload response named it
const KNOWN = [];              // otherwise pageChildIds from step 1: the one new layer is the SVG
const CLEAR = false;           // true = the whole target was the picture, so remove everything in it

const page = await figma.getNodeByIdAsync(PAGE_ID);
await figma.setCurrentPageAsync(page);
let art = ART_ID ? await figma.getNodeByIdAsync(ART_ID) : null;
if (!art) {
  const fresh = page.children.filter(n => !KNOWN.includes(n.id));
  if (!KNOWN.length || fresh.length !== 1) throw new Error("Cannot tell which layer is the SVG: " + JSON.stringify(fresh.slice(0, 10).map(n => [n.id, n.name])));
  art = fresh[0];
}
const target = await figma.getNodeByIdAsync(TARGET_ID);
const W = target.width, H = target.height;
let copyId = COPY_ID, host = target;

if (target.type === "FRAME") {
  if (CLEAR) for (const c of [...target.children]) c.remove();
  if (Array.isArray(target.fills)) target.fills = target.fills.filter(f => f.type !== "IMAGE");
} else {
  // A rectangle, vector or group cannot hold the result: put a frame of the same size in its place.
  host = figma.createFrame();
  host.resize(W, H);
  host.name = target.name;
  host.fills = [];
  const parent = target.parent;
  parent.insertChild(parent.children.findIndex(c => c.id === target.id), host);
  if (parent.layoutMode && parent.layoutMode !== "NONE") {
    host.layoutPositioning = target.layoutPositioning;
    if (target.layoutPositioning === "AUTO") {
      for (const k of ["layoutSizingHorizontal", "layoutSizingVertical"]) if (target[k] === "FILL") host[k] = "FILL";
    }
  }
  if (target.rotation) host.rotation = target.rotation;
  host.x = target.x;
  host.y = target.y;
  if (target.type === "ELLIPSE") host.cornerRadius = Math.max(W, H);
  else for (const k of ["topLeftRadius", "topRightRadius", "bottomLeftRadius", "bottomRightRadius"]) if (target[k]) host[k] = target[k];
  if ("constraints" in target) host.constraints = target.constraints;
  if (target.opacity !== undefined) host.opacity = target.opacity;
  if (target.id === COPY_ID) copyId = host.id;
  target.remove();
}

host.clipsContent = true;
host.insertChild(0, art); // behind any text or buttons
if (host.layoutMode && host.layoutMode !== "NONE") art.layoutPositioning = "ABSOLUTE";
if (Math.abs(art.width - W) > 0.5) art.rescale(W / art.width);
art.x = 0;
art.y = 0;
art.name = "Illustration";
const box = (await figma.getNodeByIdAsync(copyId)).absoluteBoundingBox;
return { copyId, hostId: host.id, artId: art.id, art: [art.width, art.height], host: [host.width, host.height], copyAt: [box.x, box.y] };
