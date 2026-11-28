# Tuning reference

Every constant that matters, what it does, and what happens when you get it wrong.

Naming: `focalX` / `focalTop` describe the part of the model you want the frame to fill (a tower,
a wheel, a chimney); `BODY_Y` is the height of the body or base the rest sits on.

## Framing (`resize()`)

| Constant | Start value | Effect |
|---|---|---|
| `FOV` | `26` | Long lens compresses the object; anything over ~35 bends lines like a wide angle |
| `vertical = headroom * 1.08` | `.9 – 1.3` | The crop. **Smaller = bigger subject.** This is the "make it bigger" dial |
| `lookAt.x = focalX - 128` | scale-dependent | Sideways aim. More negative pushes the subject **right** in frame |
| `lookAt.y = BODY_Y + headroom * .44` | `.2 – .8` | Higher value drops the subject in frame |
| `base.y = lookAt.y - headroom * .38` | `-.05 … -.95` | Negative = camera below the body (heroic), zero = eye level |
| `base.z = dist * 1.12` when `aspect < 1.2` | `1.0 – 1.2` | Extra pull-back for narrow desktop windows |

Landscape and portrait need different numbers. A portrait branch (`aspect < 1.05`) that worked on a
390×844 phone:

```
aim.x    = focalX - 26        (vs -128 landscape)
aim.y    = BODY_Y + headroom * .575   (vs .44)
vertical = headroom * 1.13            (vs 1.08)
eye drop = -headroom * .30            (vs -.38)
```

Without the branch the subject disappears sideways: vertical FOV is fixed, so the horizontal FOV
shrinks with the aspect ratio.

## Feathering

| Constant | Value | Notes |
|---|---|---|
| `SPLIT` | `ceil(len / 5)`, clamped `4–20` | Sub-segments per source segment. A fixed count steps in visible bands on long cables; scale it with length |
| `fadeLen` | `(x1-x0) * 0.034` | Length of the dissolve at each end |
| `deadL` | `x0 + span * 0.045` | Fully-white deadzone; keeps the real end inside it |
| `deadR` | `x1 - span * 0.065` | Usually a little larger than the left one |
| `yDead` | `min.y + ySpan * 0.30` | Vertical deadzone under the body |
| colours | `INK → 0xffffff` | Lerp after `smoothstep`, never linear — linear shows a visible edge |

Per vertex, in world space:

```
tl = clamp((x - deadL) / fadeLen)
tr = clamp((deadR - x) / fadeLen)
e  = min(tl, tr)
if (y < bodyTopY) e = min(e, clamp((y - yDead) / ySpan))   // vertical dissolve
c  = ink.lerp(white, 1 - smoothstep(e))
```

## Thin-element detection

```
sz = bbox size
isThin = sz.x / max(sz.y, 1e-6) > 20 && sz.y < 1.0
```

Widen the ratio for short members, tighten it if railings start classifying as thin elements (they
collapse to a single stroke and the deck looks empty).

Stroke endpoints: sweep from `points[0]` to find the farthest vertex `a`, then sweep from `a` to get
`b`. Bounding-box corners give strokes that miss their anchors.

## Materials

```
faceMat:  color 0xffffff, DoubleSide, polygonOffset .4 / 1
ghostMat: colorWrite false, depthWrite false          (carries thin-element transforms only)
thinInk:  white + vertexColors, depthWrite false, renderOrder 5
inkMat:   same, for all edge lines
```

## Motion

| Knob | Value | Feel |
|---|---|---|
| pointer swing | `mx * 0.14` rad | about a ±8° arc around the focal point |
| pointer lift | `my * 0.065` | vertical drift |
| model yaw | `mx * .045` | lean on top of the swing |
| scroll dolly | `1 - .16 * p` | close-in across the page |
| scroll aim | `-46 * p` | subject drifts toward the edge as you read |
| scroll yaw | `+0.26 * p` | slow turn while scrolling |

Halve all of these from what looks right on the first build. Cursor parallax is the single most
"too much" feature in pages like this.

## Perf

- One draw call per mesh plus one per edge set. A few hundred meshes is fine.
- Above ~300 meshes, merge static meshes by material before generating edges.
- `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))` — 3x on phones buys heat, not detail.
- Give line materials `depthWrite:false`; they only need to be depth-tested against faces.

## Mobile viewport

The browser hides and shows its address bar while you scroll. That changes `innerHeight`, and
anything measured from it re-lays-out mid-scroll. Four separate symptoms, one cause:

- Section height in `dvh` makes the whole document grow, so the scroll offset lands on shifted
  content and the page jumps. Capture `innerHeight` once into a custom property and use that:

```
document.documentElement.style.setProperty("--vh100", innerHeight + "px");
.sect{min-height:var(--vh100,100svh)}
```

- Camera aspect following `innerHeight` re-frames the drawing. Size the canvas once
  (`innerWidth` / `innerHeight`) and remember it; do not resize on every event.
- `renderer.setSize()` reallocates its buffers. Calling it on each resize event makes the canvas
  blink. Guard the whole function: if the remembered size is unchanged, return before it.
- Scroll progress divided by `sh - innerHeight` makes the camera step when the bar hides. Divide by
  the remembered height instead, and snap to `1` near the document end.

Two more that will show up as a white edge during scroll:

- A `position:fixed; inset:0` overlay (edge feather, vignette) is pinned to the layout viewport, so
  its edge detaches from the page while the bar animates. Give it an explicit height
  (`calc(var(--vh100) + 340px)`) so its bottom edge sits well below the fold.
- The canvas itself needs that headroom too. Render taller than the viewport (`+180px` is enough for
  a phone toolbar) or its bottom edge enters the frame.

Blur filters are not free: a `filter:blur()` plate behind every text block re-rasterises on each
scroll frame and competes with the 3D render. A `radial-gradient` looks the same and costs nothing.

On a 120Hz panel `requestAnimationFrame` paints every refresh. Gate the loop to ~70fps for a slow
parallax; the motion stays smooth with half the GPU work.
