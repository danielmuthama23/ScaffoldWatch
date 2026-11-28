"""Generate a printable carrier for a sealed 2 mL sample vial and a swab tube. Units: mm.

This is a protective outer holder for authorised drug-checking programmes. It is NOT
certified packaging and does not make shipping a controlled substance lawful.
"""
import pathlib
import numpy as np
import trimesh
from trimesh.creation import box, cylinder

HERE = pathlib.Path(__file__).resolve().parent
OUT_L, OUT_W, BASE_H, WALL = 100.0, 60.0, 24.0, 2.4
FLOOR = 2.4
VIAL_D, VIAL_L = 12.0, 32.0          # nominal 2 mL autosampler vial, 12 x 32
SWAB_D, SWAB_L = 14.0, 80.0          # nominal swab transport tube
CLEAR = 0.6                          # radial printing clearance
LIP_H, LIP_T, FIT = 4.0, 1.2, 0.25   # lid friction lip


def block(size, centre):
    return box(extents=size, transform=trimesh.transformations.translation_matrix(centre))


def lying_cylinder(d, length, centre):
    m = cylinder(radius=d / 2, height=length, sections=96)
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    m.apply_translation(centre)
    return m


def base():
    outer = block((OUT_L, OUT_W, BASE_H), (0, 0, BASE_H / 2))
    inner_l, inner_w = OUT_L - 2 * WALL, OUT_W - 2 * WALL
    cavity = block((inner_l, inner_w, BASE_H), (0, 0, FLOOR + BASE_H / 2))
    shell = outer.difference(cavity)
    # Insert block with two cradles; absorbent padding goes in the remaining space.
    insert_h = 14.0
    insert = block((inner_l, inner_w, insert_h), (0, 0, FLOOR + insert_h / 2))
    top = FLOOR + insert_h
    vial = lying_cylinder(VIAL_D + 2 * CLEAR, VIAL_L + 2 * CLEAR, (0, 13, top))
    swab = lying_cylinder(SWAB_D + 2 * CLEAR, SWAB_L + 2 * CLEAR, (0, -12, top))
    grips = [block((14, 24, 18), (x, y, top)) for x, y in ((0, 13), (0, -12))]
    return shell.union(insert.difference(vial.union(swab).union(grips[0]).union(grips[1])))


def lid():
    plate = block((OUT_L, OUT_W, WALL), (0, 0, WALL / 2))
    lip_l, lip_w = OUT_L - 2 * (WALL + FIT), OUT_W - 2 * (WALL + FIT)
    lip = block((lip_l, lip_w, LIP_H), (0, 0, WALL + LIP_H / 2)).difference(
        block((lip_l - 2 * LIP_T, lip_w - 2 * LIP_T, LIP_H + 2), (0, 0, WALL + LIP_H / 2)))
    label = block((60, 28, 0.8), (0, 0, 0))   # shallow recess for a sample-code label
    return plate.union(lip).difference(label)


def preview(parts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(10, 4.6), dpi=170)
    for i, (title, mesh, elev) in enumerate((("Base: vial and swab cradles", parts["base"], 48),
                                             ("Lid: underside with friction lip", parts["lid"], 48)), 1):
        ax = fig.add_subplot(1, 2, i, projection="3d")
        light = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
        shade = 0.35 + 0.65 * np.clip(mesh.face_normals @ light, 0, 1)
        colours = np.outer(shade, [0.36, 0.70, 0.68])
        # Subdivide so that painter's-order drawing hides rear faces correctly.
        v, f = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge=4, max_iter=20)
        m = trimesh.Trimesh(v, f, process=False)
        shade = 0.35 + 0.65 * np.clip(m.face_normals @ light, 0, 1)
        colours = np.outer(shade, [0.36, 0.70, 0.68])
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=colours,
                                             edgecolors=colours, linewidths=0.15))
        ax.set_xlim(-52, 52); ax.set_ylim(-52, 52); ax.set_zlim(-30, 60)
        ax.set_box_aspect((104, 104, 90), zoom=1.45); ax.view_init(elev=elev, azim=-62)
        ax.set_axis_off(); ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / "kit_preview.png")


def main():
    parts = {"base": base(), "lid": lid()}
    for name, mesh in parts.items():
        if not (mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0):
            raise SystemExit(f"{name}: mesh is not a printable solid")
        mesh.export(HERE / f"{name}.stl")
        print(name, "watertight, bodies", len(mesh.split()), "size", np.round(mesh.extents, 2),
              "volume cm3", round(mesh.volume / 1000, 1))
    preview(parts)


if __name__ == "__main__":
    main()
