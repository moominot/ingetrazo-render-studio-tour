# Generates the synthetic example (3 rooms in a row) used to check the viewer.
# Needs numpy and Pillow (only for this script, not for the exporter).
# Usage: python genera_exemple.py <output folder>
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W, H = 2048, 1024
ROOM, HEIGHT, DOOR_W, DOOR_H, EYE = 5.0, 2.7, 1.2, 2.1, 1.6
COLORS = [(222, 205, 170), (170, 200, 215), (200, 215, 175)]        # wall colour per room
FLOORS = [(150, 105, 65), (95, 105, 120), (120, 130, 90)]
EYES = [(2.5, 2.5), (7.5, 2.5), (12.5, 2.5)]


def pano(eye):
    ex, ey = eye
    u = (np.arange(W) + .5) / W; v = (np.arange(H) + .5) / H
    yaw = (u[None, :] - .5) * 2 * np.pi; pit = (.5 - v[:, None]) * np.pi
    dx = np.cos(pit) * np.sin(yaw); dy = np.cos(pit) * np.cos(yaw); dz = np.sin(pit) + 0 * yaw
    inf = np.inf; best = np.full((H, W), inf); kind = np.zeros((H, W), int); hx = np.zeros((H, W)); hy = np.zeros((H, W)); hz = np.zeros((H, W))

    def plane(axis, val, k, door=False):
        d = (dx, dy, dz)[axis]; o = (ex, ey, EYE)[axis]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (val - o) / d
        px, py, pz = ex + t * dx, ey + t * dy, EYE + t * dz
        ok = (t > 1e-4) & np.isfinite(t)
        if axis == 0:
            ok &= (py >= 0) & (py <= ROOM) & (pz >= 0) & (pz <= HEIGHT)
            if door: ok &= ~((np.abs(py - ROOM / 2) < DOOR_W / 2) & (pz < DOOR_H))
        elif axis == 1:
            ok &= (px >= 0) & (px <= 3 * ROOM) & (pz >= 0) & (pz <= HEIGHT)
        else:
            ok &= (px >= 0) & (px <= 3 * ROOM) & (py >= 0) & (py <= ROOM)
        better = ok & (t < best)
        best[better] = t[better]; kind[better] = k; hx[better] = px[better]; hy[better] = py[better]; hz[better] = pz[better]

    plane(2, 0, 1); plane(2, HEIGHT, 2); plane(1, 0, 3); plane(1, ROOM, 3)
    plane(0, 0, 4); plane(0, 3 * ROOM, 4); plane(0, ROOM, 4, True); plane(0, 2 * ROOM, 4, True)
    room = np.clip((hx // ROOM).astype(int), 0, 2)
    wall = np.array(COLORS, float)[room]; floor = np.array(FLOORS, float)[room]
    img = np.zeros((H, W, 3))
    chk = ((np.floor(hx / .5) + np.floor(hy / .5)) % 2)[..., None]
    img[kind == 1] = (floor * (.78 + .22 * chk))[kind == 1]
    img[kind == 2] = np.array([238, 238, 234.])
    line = ((np.abs(hz % .9) < .02) | (np.abs(((hx if True else hy) % 1.0)) < .015))[..., None]
    img[(kind == 3) | (kind == 4)] = (wall * (1 - .1 * line))[(kind == 3) | (kind == 4)]
    # door frames: darker band around the openings of the inner walls
    for xw in (ROOM, 2 * ROOM):
        m = (kind == 4) & (np.abs(hx - xw) < .01) & (np.abs(np.abs(hy - ROOM / 2) - DOOR_W / 2) < .09) & (hz < DOOR_H + .09)
        m |= (kind == 4) & (np.abs(hx - xw) < .01) & (np.abs(hy - ROOM / 2) < DOOR_W / 2 + .09) & (np.abs(hz - DOOR_H) < .09)
        img[m] = (90, 60, 40)
    shade = np.clip(1.15 - best / 14, .55, 1)[..., None]
    img *= shade
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8"))


def plan():
    im = Image.new("RGB", (1200, 800), (236, 233, 226)); d = ImageDraw.Draw(im)
    x0, y0, s = 60, 270, 360 / 1.0 * 1.0
    k = 1080 / 15
    for i in range(3):
        d.rectangle([60 + i * 5 * k, 250, 60 + (i + 1) * 5 * k, 250 + 5 * k], fill=tuple(int(c * .9) for c in COLORS[i]), outline=(60, 55, 50), width=6)
    for i in (1, 2):
        d.rectangle([60 + i * 5 * k - 6, 250 + 2.5 * k - 1.2 * k / 2, 60 + i * 5 * k + 6, 250 + 2.5 * k + 1.2 * k / 2], fill=(236, 233, 226))
    return im


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    names = ["Entrada", "Saló", "Habitació"]
    for i, e in enumerate(EYES):
        pano(e).save(out / f"p{i+1}.jpg", quality=85)
    plan().save(out / "mapa.jpg", quality=88)
    k = 1080 / 15
    pts = []
    for i, e in enumerate(EYES):
        links = []
        if i > 0: links.append({"to": f"p{i}", "yaw": -90, "pitch": 0, "dist": 5})
        if i < 2: links.append({"to": f"p{i+2}", "yaw": 90, "pitch": 0, "dist": 5})
        pts.append({"id": f"p{i+1}", "name": names[i], "text": f"Estança {i+1} de la casa d'exemple.",
                    "map": [round((60 + e[0] * k) / 1200, 4), round((250 + e[1] * k) / 800, 4)], "links": links, "tags": []})
    pts[0]["tags"] = [{"yaw": 0, "pitch": 4, "text": "Pintura plàstica blanca trencada", "icon": "material"},
                      {"yaw": 180, "pitch": 10, "text": "Finestra de fusta", "icon": "window"}]
    pts[1]["tags"] = [{"yaw": 20, "pitch": -35, "text": "Paviment ceràmic gris", "icon": "material"}]
    pts[2]["tags"] = [{"yaw": -60, "pitch": 15, "text": "Llum d'obra", "icon": "light"}, {"yaw": 130, "pitch": 0, "text": "Nota sense icona"}]
    manifest = {"lang": "ca", "title": "Casa d'exemple", "subtitle": "Visita virtual (exemple sintètic)",
                "info": "Tres estances en fila. Dades sintètiques per provar el visor.", "map": {"image": True}, "points": pts}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
