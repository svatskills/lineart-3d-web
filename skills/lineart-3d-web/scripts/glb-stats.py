#!/usr/bin/env python3
"""Print the numbers that decide whether a GLB is suitable for line art.

Usage:  python3 glb-stats.py model.glb

No dependencies: reads the GLB container and its JSON chunk directly.
"""

import json
import struct
import sys


def read_glb(path):
    with open(path, "rb") as f:
        header = f.read(12)
        if len(header) < 12 or header[:4] != b"glTF":
            raise SystemExit(f"{path}: not a GLB (bad magic)")
        version, length = struct.unpack("<II", header[4:12])
        json_chunk = None
        while f.tell() < length:
            chunk_len, chunk_type = struct.unpack("<II", f.read(8))
            data = f.read(chunk_len)
            if chunk_type == 0x4E4F534A:  # JSON
                json_chunk = data
        if json_chunk is None:
            raise SystemExit(f"{path}: no JSON chunk")
        return version, json.loads(json_chunk.decode("utf-8"))


def tri_count(mode, count):
    # glTF primitive modes: 4 = TRIANGLES (default), 5 = TRIANGLE_STRIP, 6 = TRIANGLE_FAN
    if mode == 4:
        return count // 3
    if mode in (5, 6):
        return max(count - 2, 0)
    return 0


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    version, g = read_glb(path)

    accessors = g.get("accessors", [])
    meshes = g.get("meshes", [])
    nodes = g.get("nodes", [])
    materials = g.get("materials", [])
    images = g.get("images", [])

    triangles = 0
    indexed = 0
    primitives = 0
    for mesh in meshes:
        for prim in mesh.get("primitives", []):
            primitives += 1
            count = accessors[prim["indices"]]["count"] if "indices" in prim else \
                accessors[prim["attributes"]["POSITION"]]["count"]
            if "indices" in prim:
                indexed += 1
            triangles += tri_count(prim.get("mode", 4), count)

    # union of POSITION accessor bounds: cheap bbox, ignores node transforms
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for mesh in meshes:
        for prim in mesh.get("primitives", []):
            acc = accessors[prim["attributes"]["POSITION"]]
            if "min" not in acc or "max" not in acc:
                continue
            for i in range(3):
                lo[i] = min(lo[i], acc["min"][i])
                hi[i] = max(hi[i], acc["max"][i])
    size = [round(h - l, 3) for l, h in zip(lo, hi)] if hi[0] != float("-inf") else None

    print(f"file        {path}")
    print(f"glTF        {version}")
    print(f"nodes       {len(nodes)}")
    print(f"meshes      {len(meshes)}  ({primitives} primitives, {indexed} indexed)")
    print(f"triangles   {triangles}")
    print(f"materials   {len(materials)}")
    print(f"textures    {len(images)}")
    if size:
        print(f"size (x,y,z) {size[0]} {size[1]} {size[2]}   longest axis: {max(size):.3f}")
    else:
        print("size        unknown (no accessor bounds)")

    print()
    if triangles > 10000:
        print("note: over ~10k triangles — decimate before using this style")
    elif triangles > 0:
        print("note: triangle count is in range for line art")
    if len(images):
        print("note: textures are ignored by this style; they only add weight")
    if indexed < primitives:
        print("note: some primitives are unindexed — mergeVertices is mandatory before EdgesGeometry")


if __name__ == "__main__":
    main()
