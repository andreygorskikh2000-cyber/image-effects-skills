// use_figma, step 1: duplicate the linked layer 40 px to the right. The original is never changed.
const SOURCE_ID = "SOURCE_ID"; // the linked layer
const TARGET_ID = "TARGET_ID"; // the layer to replace: SOURCE_ID itself, or the image layer inside it
const LABEL = "dots";          // added to the copy's name
const GAP = 40;

const src = await figma.getNodeByIdAsync(SOURCE_ID);
const wanted = await figma.getNodeByIdAsync(TARGET_ID);
if (!src || !wanted) throw new Error("Layer not found");
if (["PAGE", "DOCUMENT", "SECTION", "COMPONENT_SET"].includes(src.type)) throw new Error("Link a single frame or image, not a " + src.type);

// Remember where the target sits, to find it again in the copy.
const path = [];
for (let n = wanted; n.id !== src.id; n = n.parent) {
  if (!n.parent || n.parent.type === "PAGE") throw new Error("TARGET_ID is not inside SOURCE_ID");
  path.unshift(n.parent.children.findIndex(c => c.id === n.id));
}

// The copy goes next to the outermost frame, so it never lands on top of the design or shifts an auto layout.
let top = src;
while (!["PAGE", "SECTION"].includes(top.parent.type)) top = top.parent;
const container = top.parent;
let page = container;
while (page.type !== "PAGE") page = page.parent;
await figma.setCurrentPageAsync(page);

// Copying a component would add a second main component to the library; take a plain copy instead.
let copy = src.type === "COMPONENT" ? src.createInstance() : src.clone();
container.appendChild(copy);
if (copy.type === "INSTANCE") copy = copy.detachInstance();
if (Math.abs(copy.width - src.width) > 0.01 || Math.abs(copy.height - src.height) > 0.01) copy.resize(src.width, src.height);
copy.name = src.name + " – " + LABEL;

// Layers inside an instance cannot be replaced, so detach the ones on the way (in the copy only).
let target = copy;
for (const i of path) {
  target = target.children[i];
  if (target.type === "INSTANCE") target = target.detachInstance();
}

const a = top.absoluteBoundingBox, s = src.absoluteBoundingBox;
let x = a.x + a.width + GAP;
const y = s.y;
const others = [...new Set([...container.children, ...page.children])]
  .filter(n => n.id !== copy.id && n.id !== container.id && n.absoluteBoundingBox).map(n => n.absoluteBoundingBox)
  .sort((p, q) => p.x - q.x);
let moved = false;
for (const o of others) {
  if (o.x < x + s.width && o.x + o.width > x && o.y < y + s.height && o.y + o.height > y) {
    x = o.x + o.width + GAP; // the spot is taken: go past it
    moved = true;
  }
}
const b = copy.absoluteBoundingBox;
copy.x += x - b.x;
copy.y += y - b.y;

return {
  copyId: copy.id, targetId: target.id, targetType: target.type, targetWidth: target.width, targetHeight: target.height,
  spotWasTaken: moved, pageId: page.id, pageChildIds: page.children.map(n => n.id),
};
