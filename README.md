# lineart-3d-web

Turns a low-poly 3D asset into a white page where the model is drawn as ink edges: flat white faces,
inked edges, no visible end, pointer parallax and a scroll dolly. No shading, no textures, no colour.

![the asset, and the same asset drawn](docs/preview.png)

Framing is derived, not hand-set: the camera is fitted from the model's bounding box at load, so any
GLB lands in frame the same way. This is what those rules produce for a 430 m bridge:

![the page as it draws it](docs/preview-page.png)

Both ends of the model feather into the paper, so no terminus is ever visible:

![deck lines dissolving into white](docs/preview-fade.png)

## Install

Claude Code:

```
/plugin marketplace add svatskills/lineart-3d-web
/plugin install lineart-3d-web@svatskills
```

Hermes Agent:

```bash
hermes skills install svatskills/lineart-3d-web/skills/lineart-3d-web
```

Then give your agent a GLB and ask for the page. The procedure, the tuning numbers and a working
template are inside the skill.

MIT licensed — see [LICENSE](LICENSE).
