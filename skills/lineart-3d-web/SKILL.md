---
name: lineart-3d-web
description: Use when turning a 3D asset into white line-art on the web.
version: 1.0.0
license: MIT
metadata:
  hermes:
    tags: [three.js, 3d, line-art, webgl, glb, minimal-design]
    related_skills: [design-taste-frontend, claude-design]
---

# Line-art 3D on the web

Turn any low-poly model into a white page where the object is drawn as ink edges, with no shading,
no colour and no visible end of the mesh. Works for bridges, buildings, machines, oversized single
objects. The result is one HTML file, one GLB, and three.js.

`templates/index.html` is a complete, tested implementation. Start from it.

## When to Use

Trigger on any of these:

- "make this model look like line art / a drawing / a wireframe on white"
- "turn this FBX/OBJ/BLEND into a white line-art web page" or "portfolio page for this 3D asset"
- An existing page where a shaded model should become minimal ink-on-white
- The user rejects a photo, a render, or an SVG and points at a real mesh instead

Do **not** use it when the ask is a photoreal render, a product turntable, or an interactive
configurator — this style has deliberately no shading, no textures and no colour.

## Non-negotiables

1. **Faces are white and flat.** `MeshBasicMaterial({color:0xffffff, side:DoubleSide})`. No lights,
   no shadows, no tone mapping. Line art dies the moment anything is shaded.
2. **Lines come from the geometry, not a texture.** `EdgesGeometry` at 30 degrees.
3. **The model must be welded first.** Source meshes almost never share vertices, so
   `EdgesGeometry` on raw triangles returns per-triangle noise or nothing at all.
4. **Nothing is hidden with CSS.** Ends fade in the geometry via vertex colours. Gradients and
   overlays get caught immediately ("I meant editing the model").
5. **Keep the depth range tight** (`near 12, far 4000` for a ~400 unit model). `near 1/far 14000`
   makes edges blink against white faces.

## Step 1 — get a usable GLB

- `fbx2gltf -b -i model.fbx -o model` or `gltf-transform optimize in.glb out.glb`.
- Target under ~10k triangles and ~400 KB. Line art needs few polygons; density turns to mush.
- Keep node names, they help you find the pylon/mast/focal part later.
- Verify triangles, mesh count and material count. Those numbers belong in the page copy.

## Step 2 — white faces, inked edges

```js
const faceMat = new THREE.MeshBasicMaterial({
  color: 0xffffff, side: THREE.DoubleSide,
  polygonOffset: true, polygonOffsetFactor: 0.4, polygonOffsetUnits: 1,
});
const inkMat = new THREE.LineBasicMaterial({
  color: 0xffffff, vertexColors: true, transparent: true, opacity: 0.95, depthWrite: false,
});
```

For every mesh: keep the original as the white face body, then add
`new THREE.LineSegments(new THREE.EdgesGeometry(mergeVertices(geometry.clone()), 30), inkMat)` into
the same parent so it inherits the transform.

`polygonOffset` is what stops white faces fighting the ink and blinking. Too high and hidden edges
bleed through the far side of the object; `0.4/1` is the usual answer.

## Step 3 — camera framing by math, not by eye

Fixed vertical FOV (26), distance derived from the object's vertical extent:

```js
const headroom = focalTop - deckY;            // the part that should fill the frame
const vertical = headroom * 1.08;             // crop multiplier
const dist = vertical / (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2)));
base.z = aspect < 1.2 ? dist * 1.12 : dist;
```

Aim with an offset on the focal X (`focalX - 128`) and place the eye with
`base.y = lookAt.y - headroom * .38`. When the user says "bigger" or "smaller", move the crop
multiplier, not the model.

**Always add a portrait branch** (`aspect < 1.05`): a taller frame at fixed vertical FOV loses the
subject sideways. Portrait needs a wider pull-back and an aim much closer to the focal part.

## Step 4 — hide where the mesh ends

Fade per vertex toward white, inside the geometry:

1. Subdivide every `LineSegments` segment into ~12 sub-segments first. A 2-vertex segment fades as
   a whole and the entire line vanishes — this costs hours if you skip it.
2. Colour each vertex by distance from each end: `clamp((x - deadL) / fadeLen)` and mirror it.
3. Smoothstep it, lerp ink to white.
4. Anything hanging below the deck/body needs its own vertical fade, or the legs end in a flat cut.
5. Set `deadL`/`deadR` so the real terminus sits inside an already-white zone.

Fractions that worked: side fade ~3.4% of the span, deadzones 4.5%/6.5%, vertical 30% of the drop.
Tighter reads as a hard cut, longer reads as fog.

## Step 5 — thin elements (cables, wires, rails)

1-px WebGL lines cannot be thickened, and cylinder replacements read as "too thick". Keep hairline
strokes but draw each thin element as **one** stroke between its two farthest vertices:

- Classify by bounding box, e.g. `sz.x / sz.y > 20 && sz.y < 1.0`.
- Hide the real tube with `MeshBasicMaterial({colorWrite:false, depthWrite:false})` so it only
  carries the transform, then draw the stroke with `depthWrite:false` and a normal depth test, so
  the pylon still occludes it. Turning `depthTest` off makes the object look transparent.
- Order them after the faces with `renderOrder = 5`.

## Step 6 — motion, twice: pointer and scroll

- Pointer: swing a few degrees around the focal point plus a small model yaw. Start at roughly half
  what feels right — the user will ask for "weaker" after living with it.
- Scroll: map document progress to a dolly (`zoom = 1 - .16 * p`), a small aim drift and a slow yaw.
  This is what stops the phone version being a static image.
- Respect `prefers-reduced-motion`: zero the pointer, freeze the scroll progress.
- Keep a `requestAnimationFrame` loop with a `setInterval` watchdog that redraws when a frame stalls.

## Step 7 — page layout

- `canvas{position:fixed;inset:0}` behind in-flow sections; `html,body` must **not** be `overflow:hidden`.
- Section height `min-height:100svh; min-height:100dvh` — svh alone clips when a phone collapses
  its toolbars.
- Long copy needs a **solid white panel** with a soft halo; a gradient that reaches transparency
  lets hairlines cross the text ("text clips the bridge").
- Short display copy (hero) gets **no** mask: move the text up and the model down instead. A
  full-width white panel on mobile erases the object entirely.
- Suppress scrollbars (`scrollbar-width:none`, `::-webkit-scrollbar{display:none}`) — on mobile a
  native scrollbar narrows the viewport and reads as a clipped model.
- Size the renderer from `canvas.clientWidth/clientHeight`, never `innerHeight`, and listen to
  `visualViewport.resize` so the drawing cannot stretch when browser chrome moves.
- Menu padding wants `env(safe-area-inset-bottom)`.

## Step 8 — ship it

- Self-host three: `js/three.module.js`, `js/jsm/loaders/GLTFLoader.js`,
  `js/jsm/utils/BufferGeometryUtils.js`; importmap `"three": "./js/three.module.js"`.
- CSP `default-src 'none'; script-src 'self' 'unsafe-inline'` is then enough — no CDN host.
- Cache: HTML 5 min + revalidate, `js/` 30 days, GLB 7 days.
- Generate a 1200x630 share image from the finished page, with the scrollbar hidden.

## Verify before saying done

- `canvas` aspect equals `canvas.width / canvas.height` (no stretch) and `scrollWidth == innerWidth`
  (no horizontal overflow) at 1440x900, 390x844 and 360x640.
- No text pixel sits on an ink line at any breakpoint.
- Render a frame with the cursor pushed to each extreme — the model's end must never enter frame.
- White faces, ink around `#0c1620` at 0.9 opacity.

## Pitfalls that cost real time

| Symptom | Cause |
|---|---|
| No lines at all | triangles unindexed — `mergeVertices` first |
| Lines blink | depth range too wide; tighten `near`/`far` |
| Whole deck disappears | 2-vertex segments fade as one; subdivide before colouring |
| Only horizontal ends fade | fade is 1-D; add a vertical fade below the deck |
| Cables see-through the pylon | `depthTest:false` on the ink |
| Cables look fat | cylinder geometry; revert to hairline strokes |
| Model cut at screen edge | native scrollbar; hide it |
| Text over drawing | needs a solid panel, not a gradient |
| Hero erased on phone | full-width white panel behind the page |
| Content clipped by phone chrome | `100svh` instead of `100dvh` |

## Files

- `templates/index.html` — working single-page implementation, knobs commented at the top.
- `scripts/glb-stats.py` — dependency-free GLB inspector: triangle/mesh/material counts and bbox.
- `references/tuning.md` — what each constant does and the framing maths.
