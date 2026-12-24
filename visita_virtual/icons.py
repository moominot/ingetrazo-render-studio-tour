# SPDX-License-Identifier: GPL-3.0-or-later
"""Icons in the style of IngeTrazo's own, drawn by code (the base is the
style guide's)."""
from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
    QColor, QIcon, QIconEngine, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF)
from PySide6.QtWidgets import QApplication

_PX = 48
#: Line width as IngeTrazo draws it (3.0 at 65 %): about 1 px at 24 px.
_WIDTH = 3.0 * 0.65


def _ink() -> QColor:
    try:
        from views.theme import icon_ink
        return icon_ink()
    except Exception:  # noqa: BLE001 - outside the app
        app = QApplication.instance()
        if app is not None:
            c = app.palette().windowText().color()
            return QColor(c.red(), c.green(), c.blue())
        return QColor(40, 44, 52)


def _accent() -> QColor:
    try:
        from views.theme import accent_color
        return accent_color()
    except Exception:  # noqa: BLE001
        return QColor(232, 116, 42)


def _pen(color: QColor, width: float = _WIDTH, style=Qt.SolidLine) -> QPen:
    pen = QPen(color, width, style)
    pen.setJoinStyle(Qt.RoundJoin)
    pen.setCapStyle(Qt.RoundCap)
    return pen


def _fill(p: QPainter, shape, alpha: int) -> None:
    """``shape`` (a polygon or path) filled with the accent, no outline."""
    p.save()
    p.setPen(Qt.NoPen)
    c = _accent()
    c.setAlpha(alpha)
    p.setBrush(c)
    if isinstance(shape, QPainterPath):
        p.drawPath(shape)
    else:
        p.drawPolygon(shape)
    p.restore()


def _dot(p: QPainter, x: float, y: float, r: float = 3.0) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(_accent())
    p.drawEllipse(QPointF(x, y), r, r)
    p.restore()


def _cube(p: QPainter, ink: QColor, cx: float, cy: float, r: float) -> None:
    """A cube seen corner-on, ``r`` from its centre to its top vertex,
    its faces tinted as IngeTrazo's boxes are."""
    k = 0.866 * r
    t, b = QPointF(cx, cy - r), QPointF(cx, cy + r)
    ul, ur = QPointF(cx - k, cy - r / 2), QPointF(cx + k, cy - r / 2)
    ll, lr = QPointF(cx - k, cy + r / 2), QPointF(cx + k, cy + r / 2)
    c = QPointF(cx, cy)
    left, right, lid = (QPolygonF([ul, c, b, ll]), QPolygonF([c, ur, lr, b]),
                        QPolygonF([t, ur, c, ul]))
    _fill(p, left, 150)
    _fill(p, right, 90)
    _fill(p, lid, 50)
    p.setBrush(Qt.NoBrush)
    for face in (left, right, lid):
        p.drawPolygon(face)


def _line(p, *pts):
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in pts]))


def _box(p, x, y, w, h, alpha=90):
    r = QRectF(x, y, w, h)
    _fill(p, QPolygonF([r.topLeft(), r.topRight(), r.bottomRight(), r.bottomLeft()]), alpha)
    p.drawRect(r)


def _poly(p, pts, alpha=90):
    shape = [QPointF(x, y) for x, y in pts]
    _fill(p, QPolygonF(shape), alpha)
    _line(p, *pts, pts[0])


_FLIGHT = [(6, 42), (6, 32), (16, 32), (16, 24), (26, 24), (26, 16),
           (36, 16), (36, 8), (42, 8)]

# ---- the drawings (a 48 × 48 box) ---------------------------------------------------------


def _visit(p, ink):                           # a panorama: a globe with its equator
    p.drawEllipse(QPointF(24, 24), 17, 17)
    p.drawEllipse(QRectF(7, 17, 34, 14))
    _dot(p, 24, 24, 3.5)


def _points(p, ink):                          # a map pin
    path = QPainterPath()
    path.moveTo(24, 43)
    path.cubicTo(10, 27, 10, 24, 10, 19)
    path.cubicTo(10, 11, 17, 6, 24, 6)
    path.cubicTo(31, 6, 38, 11, 38, 19)
    path.cubicTo(38, 24, 38, 27, 24, 43)
    _fill(p, path, 70)
    p.drawPath(path)
    _dot(p, 24, 19, 4.5)


def _map(p, ink):                             # a folded map
    _poly(p, [(5, 12), (17, 8), (31, 12), (43, 8), (43, 36), (31, 40),
              (17, 36), (5, 40)], 60)
    _line(p, (17, 8), (17, 36))
    _line(p, (31, 12), (31, 40))
    _dot(p, 24, 24, 3.5)


def _floor(p, ink):                           # stacked slabs (floors)
    for k, y in enumerate((30, 20, 10)):
        _poly(p, [(6, y + 6), (24, y), (42, y + 6), (24, y + 12)], 40 + 25 * k)


def _add_zone(p, ink):                        # stacked slabs with a plus
    for k, y in enumerate((30, 20)):
        _poly(p, [(4, y + 6), (20, y), (36, y + 6), (20, y + 12)], 40 + 25 * k)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (34, 10), (44, 10))
    _line(p, (39, 5), (39, 15))
    p.restore()


def _edit(p, ink):                            # a pencil
    _poly(p, [(10, 38), (12, 28), (32, 8), (40, 16), (20, 36)], 60)
    _line(p, (27, 13), (35, 21))
    _line(p, (10, 38), (20, 36))
    _dot(p, 11, 37, 2.5)


def _export(p, ink):                          # a page with an arrow out
    _poly(p, [(9, 6), (30, 6), (38, 14), (38, 42), (9, 42)], 50)
    _line(p, (30, 6), (30, 14), (38, 14))
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (16, 31), (30, 31))
    _line(p, (25, 26), (30, 31), (25, 36))
    p.restore()


def _add_point(p, ink):                       # a pin with a plus
    _points(p, ink)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (34, 36), (44, 36))
    _line(p, (39, 31), (39, 41))
    p.restore()


def _look(p, ink):                            # an eye
    path = QPainterPath()
    path.moveTo(4, 24)
    path.cubicTo(12, 10, 36, 10, 44, 24)
    path.cubicTo(36, 38, 12, 38, 4, 24)
    _fill(p, path, 50)
    p.drawPath(path)
    _dot(p, 24, 24, 6)


def _move(p, ink):                            # a target, to move to the view
    p.drawEllipse(QPointF(24, 24), 12, 12)
    _line(p, (24, 4), (24, 14))
    _line(p, (24, 34), (24, 44))
    _line(p, (4, 24), (14, 24))
    _line(p, (34, 24), (44, 24))
    _dot(p, 24, 24, 3.5)


def _remove(p, ink):                          # a bin
    _box(p, 12, 16, 24, 26, 60)
    _line(p, (8, 16), (40, 16))
    _line(p, (19, 16), (19, 9), (29, 9), (29, 16))
    _line(p, (20, 23), (20, 36))
    _line(p, (28, 23), (28, 36))


def _light(p, ink):                           # a sun
    p.drawEllipse(QPointF(24, 24), 9, 9)
    _dot(p, 24, 24, 4)
    for k in range(8):
        a = k * math.pi / 4
        _line(p, (24 + 14 * math.cos(a), 24 + 14 * math.sin(a)),
              (24 + 19 * math.cos(a), 24 + 19 * math.sin(a)))


def _update(p, ink):                          # two arrows in a circle
    p.drawArc(QRectF(8, 8, 32, 32), 30 * 16, 140 * 16)
    p.drawArc(QRectF(8, 8, 32, 32), 210 * 16, 140 * 16)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (37, 8), (37, 17), (28, 17))
    _line(p, (11, 40), (11, 31), (20, 31))
    p.restore()


def _generate(p, ink):                        # a play triangle in a round frame
    p.drawEllipse(QPointF(24, 24), 18, 18)
    _fill(p, QPolygonF([QPointF(19, 14), QPointF(19, 34), QPointF(35, 24)]), 160)
    _line(p, (19, 14), (19, 34), (35, 24), (19, 14))


def _cancel(p, ink):                          # a cross
    p.save()
    p.setPen(_pen(ink, 4.0))
    _line(p, (12, 12), (36, 36))
    _line(p, (36, 12), (12, 36))
    p.restore()


def _open_file(p, ink):                       # a folder
    _poly(p, [(5, 12), (19, 12), (23, 17), (43, 17), (43, 38), (5, 38)], 70)
    _line(p, (5, 22), (43, 22))


def _make_map(p, ink):                        # a map with a plus
    _map(p, ink)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (34, 36), (44, 36))
    _line(p, (39, 31), (39, 41))
    p.restore()


def _up(p, ink):                              # an arrow up
    p.save()
    p.setPen(_pen(ink, 4.0))
    _line(p, (24, 38), (24, 11))
    _line(p, (12, 22), (24, 10), (36, 22))
    p.restore()


def _down(p, ink):                            # an arrow down
    p.save()
    p.setPen(_pen(ink, 4.0))
    _line(p, (24, 10), (24, 37))
    _line(p, (12, 26), (24, 38), (36, 26))
    p.restore()


def _link_auto(p, ink):                       # two points joined by a dashed line: the program decides
    p.save()
    p.setPen(_pen(ink, 3.5, Qt.DashLine))
    _line(p, (11, 36), (37, 12))
    p.restore()
    _dot(p, 10, 37, 5)
    _dot(p, 38, 11, 5)


def _link_always(p, ink):                     # two points joined by a solid line
    p.save()
    p.setPen(_pen(_accent(), 4.5))
    _line(p, (11, 36), (37, 12))
    p.restore()
    _dot(p, 10, 37, 5.5)
    _dot(p, 38, 11, 5.5)


def _link_never(p, ink):                      # two points, no line, a bar across
    _dot(p, 10, 37, 4.5)
    _dot(p, 38, 11, 4.5)
    p.save()
    p.setPen(_pen(ink, 4.0))
    _line(p, (15, 15), (33, 33))
    p.restore()


def _label(p, ink):                           # a tag with a hole (a label)
    path = QPainterPath()
    path.moveTo(6, 8)
    path.lineTo(24, 8)
    path.lineTo(42, 26)
    path.lineTo(26, 42)
    path.lineTo(6, 22)
    path.closeSubpath()
    _fill(p, path, 70)
    p.drawPath(path)
    _dot(p, 15, 17, 3.0)


def _add_label(p, ink):                       # a label with a plus
    _label(p, ink)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (34, 36), (44, 36))
    _line(p, (39, 31), (39, 41))
    p.restore()


def _preview(p, ink):                         # a screen with a play mark: the same icon as Render Studio's preview
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(7, 10, 34, 24), 3, 3)
    _line(p, (17, 41), (31, 41))
    _line(p, (24, 34), (24, 41))
    _fill(p, QPolygonF([QPointF(20, 16), QPointF(31, 22), QPointF(20, 28)]), 220)


def _t_info(p, ink):                          # «i» in a circle
    p.drawEllipse(QPointF(24, 24), 17, 17)
    _dot(p, 24, 15, 2.6)
    _line(p, (24, 22), (24, 33))


def _t_material(p, ink):                      # a swatch: a square with a diagonal hatch
    _box(p, 8, 8, 32, 32, 60)
    _line(p, (8, 28), (28, 8))
    _line(p, (16, 40), (40, 16))


def _t_door(p, ink):                          # a door with its handle
    _box(p, 12, 6, 24, 36, 60)
    _dot(p, 31, 25, 2.2)
    _line(p, (6, 42), (42, 42))


def _t_window(p, ink):                        # a window with its bars
    _box(p, 8, 8, 32, 32, 40)
    _line(p, (24, 8), (24, 40))
    _line(p, (8, 24), (40, 24))


def _t_light(p, ink):                         # a bulb
    p.drawEllipse(QPointF(24, 19), 11, 11)
    _line(p, (19, 33), (29, 33))
    _line(p, (20, 38), (28, 38))
    _line(p, (24, 5), (24, 2))


def _t_plant(p, ink):                         # a stem with two leaves
    _line(p, (24, 42), (24, 18))
    _poly(p, [(24, 28), (10, 24), (12, 12), (24, 22)], 70)
    _poly(p, [(24, 22), (36, 8), (40, 20), (24, 28)], 70)


def _t_stairs(p, ink):                        # steps
    _poly(p, [(6, 42), (6, 32), (16, 32), (16, 22), (26, 22), (26, 12), (42, 12), (42, 42)], 60)


def _t_star(p, ink):                          # a star
    pts = []
    for k in range(10):
        r = 18 if k % 2 == 0 else 8
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((24 + r * math.cos(a), 25 + r * math.sin(a)))
    _poly(p, pts, 70)


def _t_lift(p, ink):                          # a cabin with an arrow up and another down
    _poly(p, [(10, 5), (38, 5), (38, 43), (10, 43)], 60)
    _line(p, (18, 20), (24, 13), (30, 20))
    _line(p, (18, 28), (24, 35), (30, 28))


def _t_arrow(p, ink):                         # an arrow: this way
    _poly(p, [(6, 18), (24, 18), (24, 8), (42, 24), (24, 40), (24, 30), (6, 30)], 70)


def _t_place(p, ink):                         # a map's pin
    path = QPainterPath(QPointF(24, 43))
    path.cubicTo(QPointF(12, 28), QPointF(10, 24), QPointF(10, 19))
    path.arcTo(QRectF(10, 5, 28, 28), 180, -180)
    path.cubicTo(QPointF(38, 24), QPointF(36, 28), QPointF(24, 43))
    _fill(p, path, 60)
    p.drawPath(path)
    _dot(p, 24, 19, 4.5)


def _t_bed(p, ink):                           # a bed from its side
    _poly(p, [(6, 24), (42, 24), (42, 35), (6, 35)], 60)
    _line(p, (6, 10), (6, 41))
    _line(p, (42, 24), (42, 41))
    _line(p, (11, 24), (11, 18), (21, 18), (21, 24))


def _t_bath(p, ink):                          # a bathtub with its tap
    _poly(p, [(5, 25), (43, 25), (39, 38), (9, 38)], 60)
    _line(p, (12, 25), (12, 9), (21, 9), (21, 14))
    _line(p, (13, 38), (13, 43))
    _line(p, (35, 38), (35, 43))


def _t_kitchen(p, ink):                       # a pot with its lid
    _poly(p, [(10, 20), (38, 20), (38, 40), (10, 40)], 60)
    _line(p, (4, 26), (10, 26))
    _line(p, (38, 26), (44, 26))
    _line(p, (12, 14), (36, 14))
    _line(p, (24, 14), (24, 9))


def _t_water(p, ink):                         # waves
    for y in (14, 25, 36):
        path = QPainterPath(QPointF(6, y))
        path.cubicTo(QPointF(12, y - 9), QPointF(18, y + 9), QPointF(24, y))
        path.cubicTo(QPointF(30, y - 9), QPointF(36, y + 9), QPointF(42, y))
        p.drawPath(path)


# ---- the buttons of the text editor of a label (the ones every word processor has) ------------------------------


def _glyph(p, ink, text, size=38, bold=False, italic=False, serif=False, box=(0, 0, 48, 44)):
    """A letter drawn as a button's icon."""
    from PySide6.QtGui import QFont
    f = QFont("Times New Roman" if serif else p.font().family())
    f.setPixelSize(size)
    f.setBold(bold)
    f.setItalic(italic)
    p.save()
    p.setFont(f)
    p.setPen(QPen(ink))
    p.drawText(QRectF(*box), int(Qt.AlignCenter), text)
    p.restore()


def _f_bold(p, ink):                          # B
    _glyph(p, ink, "B", bold=True)


def _f_italic(p, ink):                        # I
    _glyph(p, ink, "I", italic=True, serif=True)


def _f_underline(p, ink):                     # U with its line
    _glyph(p, ink, "U", box=(0, -3, 48, 42))
    p.save()
    p.setPen(_pen(_accent(), 3.4))
    p.drawLine(QPointF(10, 41), QPointF(38, 41))
    p.restore()


def _f_list(p, ink):                          # bullets and lines
    for y in (13, 24, 35):
        _dot(p, 9, y, 3.2)
        _line(p, (18, y), (42, y))


def _f_olist(p, ink):                         # numbers and lines
    for n, y in enumerate((13, 24, 35), 1):
        _glyph(p, ink, str(n), size=13, bold=True, box=(2, y - 7, 14, 14))
        _line(p, (20, y), (42, y))


def _f_link(p, ink):                          # two links of a chain
    p.save()
    p.translate(24, 24)
    p.rotate(-45)
    p.drawRoundedRect(QRectF(-20, -7.5, 22, 15), 7.5, 7.5)
    p.setPen(_pen(_accent()))
    p.drawRoundedRect(QRectF(-2, -7.5, 22, 15), 7.5, 7.5)
    p.restore()


def _f_image(p, ink):                         # a frame, a hill and a sun
    p.drawRoundedRect(QRectF(6, 9, 36, 30), 4, 4)
    _line(p, (8, 35), (19, 22), (27, 30), (33, 25), (41, 34))
    _dot(p, 33, 17, 3.4)


def _f_heading(p, ink):                       # H
    _glyph(p, ink, "H", bold=True, box=(0, 0, 40, 44))
    _glyph(p, _accent(), "3", size=15, bold=True, box=(30, 22, 16, 20))


def _f_clear(p, ink):                         # a letter with a cross: take the format off
    _glyph(p, ink, "T", serif=True, size=34, box=(0, 0, 38, 44))
    p.save()
    p.setPen(_pen(_accent(), 3.4))
    p.drawLine(QPointF(30, 28), QPointF(43, 41))
    p.drawLine(QPointF(43, 28), QPointF(30, 41))
    p.restore()


def _f_video(p, ink):                         # a frame with a play mark
    p.drawRoundedRect(QRectF(5, 9, 38, 30), 5, 5)
    _fill(p, QPolygonF([QPointF(20, 17), QPointF(20, 31), QPointF(32, 24)]), 220)


def _act_sun(p, ink):                         # a sun
    p.drawEllipse(QPointF(24, 24), 8, 8)
    for k in range(8):
        a = k * math.pi / 4
        _line(p, (24 + 13 * math.cos(a), 24 + 13 * math.sin(a)), (24 + 19 * math.cos(a), 24 + 19 * math.sin(a)))
    _dot(p, 24, 24, 4)


def _act_furniture(p, ink):                   # an armchair
    _poly(p, [(12, 26), (12, 10), (36, 10), (36, 26)], 60)
    _poly(p, [(5, 20), (12, 20), (12, 28), (36, 28), (36, 20), (43, 20), (43, 38), (5, 38)], 60)
    _line(p, (10, 38), (10, 43))
    _line(p, (38, 38), (38, 43))


def _act_swap(p, ink):                        # two arrows, one each way
    _line(p, (8, 17), (38, 17))
    _line(p, (30, 9), (38, 17))
    _line(p, (38, 17), (30, 25))
    _line(p, (40, 32), (10, 32))
    _line(p, (18, 24), (10, 32))
    _line(p, (10, 32), (18, 40))


def _add_action(p, ink):                      # a switch with a plus
    p.drawRoundedRect(QRectF(4, 10, 40, 20), 10, 10)
    _dot(p, 34, 20, 6.5)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (34, 39), (44, 39))
    _line(p, (39, 34), (39, 44))
    p.restore()


def _f_view(p, ink):                          # a 360 point with an arrow that goes to it
    p.drawEllipse(QPointF(30, 24), 13, 13)
    _dot(p, 30, 24, 4.0)
    p.save()
    p.setPen(_pen(_accent(), 3.6))
    _line(p, (3, 24), (19, 24))
    _line(p, (13, 17), (20, 24), (13, 31))
    p.restore()


_DRAW = {
    "tag_lift": _t_lift, "tag_arrow": _t_arrow, "tag_place": _t_place, "tag_furniture": _act_furniture, "tag_bed": _t_bed,
    "tag_bath": _t_bath, "tag_kitchen": _t_kitchen, "tag_water": _t_water, "fmt_view": _f_view,
    "add_action": _add_action, "act_light": _t_light, "act_sun": _act_sun, "act_furniture": _act_furniture,
    "act_material": _t_material, "act_plant": _t_plant, "act_swap": _act_swap,
    "up": _up, "down": _down, "link_auto": _link_auto, "link_always": _link_always, "link_never": _link_never,
    "visit": _visit, "points": _points, "map": _map, "export": _export,
    "add_point": _add_point, "look": _look, "move": _move,
    "remove": _remove, "light": _light, "update": _update,
    "generate": _generate, "cancel": _cancel, "open_file": _open_file,
    "make_map": _make_map, "floor": _floor, "add_zone": _add_zone, "edit": _edit,
    "label": _label, "add_label": _add_label, "preview": _preview,
    "tag_info": _t_info, "tag_material": _t_material, "tag_door": _t_door, "tag_window": _t_window,
    "fmt_bold": _f_bold, "fmt_italic": _f_italic, "fmt_underline": _f_underline, "fmt_list": _f_list, "fmt_olist": _f_olist,
    "fmt_link": _f_link, "fmt_image": _f_image, "fmt_heading": _f_heading, "fmt_clear": _f_clear, "fmt_video": _f_video,
    "tag_light": _t_light, "tag_plant": _t_plant, "tag_stairs": _t_stairs, "tag_star": _t_star,
}


class _Engine(QIconEngine):
    """Paints the drawing at whatever size is asked, with the ink and the
    accent of the moment (so a theme change needs no redrawing)."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self._key = key

    def clone(self):
        return _Engine(self._key)

    def key(self):
        return "ingetrazo-ext-icon"

    def paint(self, painter, rect, mode, state):
        draw = _DRAW.get(self._key)
        if draw is None:
            return
        ink = _ink() if mode != QIcon.Selected else QColor(255, 255, 255)        # on a selected row: the row's own white
        painter.save()
        if mode == QIcon.Disabled:
            painter.setOpacity(painter.opacity() * 0.35)      # all of it, the accent too: half of it lit looked usable
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.translate(rect.x(), rect.y())
        painter.scale(rect.width() / _PX, rect.height() / _PX)
        painter.setPen(_pen(ink))
        painter.setBrush(Qt.NoBrush)
        draw(painter, ink)
        painter.restore()

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(QPoint(0, 0), size), mode, state)
        p.end()
        return pm


def icon(key: str) -> QIcon:
    """The icon for ``key`` (a null icon for an unknown key)."""
    if key not in _DRAW:
        return QIcon()
    return QIcon(_Engine(key))


def panel_icon(app, key: str) -> dict:
    """``{"icon": icon(key)}`` to splat into ``app.add_panel(...)`` when
    this IngeTrazo takes one (older versions would refuse the argument
    and keep showing the title's initial)."""
    import inspect
    try:
        if "icon" in inspect.signature(app.add_panel).parameters:
            return {"icon": icon(key)}
    except (TypeError, ValueError):
        pass
    return {}
