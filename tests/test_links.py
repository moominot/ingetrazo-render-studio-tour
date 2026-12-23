# SPDX-License-Identifier: GPL-3.0-or-later
"""Links by visibility and tags: the graph logic alone, the numpy rays on the test house, and (with Blender) the same answer from the BVH."""
from __future__ import annotations

import math

import pytest

import house_model as H  # sets sys.path (INGETRAZO_SRC) and the offscreen platform

H.qapp()
from visita_virtual import links  # noqa: E402
from visita_virtual.model import Link, Point  # noqa: E402


def pts(**eyes):
    return [Point(id=k, name=k, scene_name=k, eye=v) for k, v in eyes.items()]


def all_visible(eyes):
    return {(a, b) for a in eyes for b in eyes if a != b}


# ---- pure logic ---------------------------------------------------------------------------------

def test_yaw_pitch_convention():
    assert links.yaw_pitch((0, 0, 0), (0, 5, 0)) == (0.0, 0.0)            # +Y = yaw 0
    assert links.yaw_pitch((0, 0, 0), (5, 0, 0))[0] == pytest.approx(90.0)  # +X = clockwise seen from above
    assert links.yaw_pitch((0, 0, 0), (-5, 0, 0))[0] == pytest.approx(-90.0)
    assert abs(links.yaw_pitch((0, 0, 0), (0, -5, 0))[0]) == pytest.approx(180.0)
    assert links.yaw_pitch((0, 0, 0), (0, 3, 3))[1] == pytest.approx(45.0)


def test_nearest_k_and_redundant_removed():
    eyes = {"a": (0, 0, 1.6), "n": (3, 0, 1.6), "far_same_dir": (7, 0.5, 1.6), "up": (0, 4, 1.6), "w": (-5, 0, 1.6), "s": (0, -6, 1.6)}
    res = links.build_links(eyes, all_visible(eyes), max_links=4)
    to = [l.to for l in res["a"]]
    assert "far_same_dir" not in to                       # behind "n", 4° apart: redundant
    assert set(to) == {"n", "up", "w", "s"}
    assert [l.dist for l in res["a"]] == sorted(l.dist for l in res["a"])
    res2 = links.build_links(eyes, all_visible(eyes), max_links=2)
    assert {l.to for l in res2["a"]} >= {"n", "up"}       # the nearest two stay (the others come back as reverse links of their own)


def test_links_come_back_both_ways():
    eyes = {"a": (0, 0, 1.6), "b": (5, 0, 1.6), "c": (0, 5, 1.6), "d": (-5, 0, 1.6), "e": (0, -5, 1.6), "f": (9, 9, 1.6)}
    res = links.build_links(eyes, all_visible(eyes), max_links=2)
    for a, ls in res.items():
        for l in ls:
            assert any(x.to == a for x in res[l.to]), (a, l.to)


def test_manual_and_excluded():
    eyes = {"a": (0, 0, 1.6), "b": (4, 0, 1.6), "c": (0, 4, 1.6)}
    vis = all_visible(eyes)
    res = links.build_links(eyes, vis, excluded={"a": ["c"], "c": ["a"]})
    assert [l.to for l in res["a"]] == ["b"]                           # a and c refused each other; c reaches the rest through b
    assert "a" not in [l.to for l in res["c"]]
    assert [l.to for l in res["c"]] == ["b"]
    # a link added by hand is there even if nothing is seen, and comes back
    res = links.build_links(eyes, {("a", "b"), ("b", "a")}, manual={"a": ["c"]})
    assert {l.to for l in res["a"]} == {"b", "c"} and "a" in [l.to for l in res["c"]]


def test_manual_link_without_sight_across_floors():
    eyes = {"ground": (0, 0, 1.6), "upper": (0, 0.5, 4.6)}
    res = links.build_links(eyes, set(), manual={"ground": ["upper"], "upper": ["ground"]})
    up = res["ground"][0]
    assert up.to == "upper" and up.pitch > 60.0 and res.proposed == []


def test_disconnected_graph_joined_and_warned():
    eyes = {"a": (0, 0, 1.6), "b": (4, 0, 1.6), "c": (20, 0, 1.6), "d": (24, 0, 1.6)}
    res = links.build_links(eyes, {("a", "b"), ("b", "a"), ("c", "d"), ("d", "c")})
    assert res.proposed == [("b", "c")]                     # the nearest pair between the two pieces
    assert res.warnings and "«b» and «c»" in res.warnings[0]
    assert "c" in [l.to for l in res["b"]] and "b" in [l.to for l in res["c"]]
    assert len(res.components) == 2


def test_excluded_pair_is_not_proposed():
    eyes = {"a": (0, 0, 1.6), "b": (4, 0, 1.6), "c": (6, 0, 1.6)}
    res = links.build_links(eyes, {("a", "b"), ("b", "a")}, excluded={"b": ["c"], "c": ["b"]})
    assert res.proposed == [("a", "c")]                     # b-c is the nearest but both ends refused it


# ---- rays on the test house ---------------------------------------------------------------------

@pytest.fixture(scope="module")
def house():
    sc = H.build_house()
    return sc, H.add_point_scenes(sc)


def test_house_links_numpy(house):
    sc, points = house
    res = links.compute_links(points, links.scene_triangles(sc))
    assert [(l.to, l.yaw) for l in res["sala_a"]] == [("sala_c", 0.0), ("sala_b", 90.0)]   # the doors, found by themselves
    assert [(l.to, l.yaw) for l in res["sala_b"]] == [("sala_a", -90.0)]
    assert [(l.to, l.yaw) for l in res["sala_c"]] == [("sala_a", 180.0)]
    assert res.warnings == [] and res.proposed == []        # B and C never see each other: they are not linked
    assert [l.dist for l in res["sala_a"]] == [4.0, 5.0]


def test_house_links_from_the_scene_itself(house):
    sc, points = house
    res = links.compute_links(points, sc)
    assert {l.to for l in res["sala_a"]} == {"sala_b", "sala_c"}


def test_wall_blocks_and_door_lets_pass(house):
    sc, _ = house
    g = links.as_geometry(links.scene_triangles(sc))
    eyes = {"a": H.EYES["sala_a"], "b": H.EYES["sala_b"], "c": H.EYES["sala_c"]}
    vis = links.visible_pairs(eyes, g)
    assert ("a", "b") in vis and ("a", "c") in vis and ("b", "c") not in vis


def test_door_head_blocks_the_high_ray(house):
    """A low door (1.2 m high) at the eye height of 1.6 m: the rays at 1.1 m pass, those at 1.6 and 2.1 do not: 1 of 3 is clear, so no link."""
    sc = H.build_house()
    H.add_box(sc.mesh, (4.8, 1.2, 1.2), (5.2, 2.4, 2.1), (0.5, 0.5, 0.5))      # a lintel dropped to 1.2 m
    eyes = {"a": H.EYES["sala_a"], "b": H.EYES["sala_b"]}
    vis = links.visible_pairs(eyes, links.as_geometry(links.scene_triangles(sc)))
    assert ("a", "b") not in vis


def test_max_dist_limits(house):
    sc, points = house
    res = links.compute_links(points, links.scene_triangles(sc), max_dist=4.5)
    assert [l.to for l in res["sala_a"]] == ["sala_c", "sala_b"]    # 5 m > 4.5: B is out of reach, and the graph needs it: joined and said
    assert res.proposed == [("sala_a", "sala_b")] and "«sala_a» and «sala_b»" in res.warnings[0]


def test_manual_and_excluded_on_points(house):
    sc, points = house
    a, b, c = points
    pa = Point(a.id, a.name, a.scene_name, a.eye, links_excluded=["sala_b"])
    res = links.compute_links([pa, b, c], links.scene_triangles(sc))
    assert "sala_b" not in [l.to for l in res["sala_a"]]
    assert "sala_a" in [l.to for l in res["sala_b"]]       # an exclusion is the point's own: b still sees a
    assert res.proposed == []                              # (the graph is in one piece)
    assert any("«sala_b» cannot be reached" in w for w in res.warnings)       # ...but nobody can arrive at B: said


# ---- tags ---------------------------------------------------------------------------------------

def test_project_tags_visibility_and_angles(house):
    sc, points = house
    tris = links.scene_triangles(sc)
    anchors = [
        {"pos": (4.0, 0.4, 0.75), "text": "table"},                   # red table in A (top face)
        {"pos": (7.5, 1.0, 0.5), "text": "chest"},                    # blue chest in B (top face)
    ]
    tags = links.project_tags(points, anchors, tris)
    a_tags = {t["text"]: t for t in tags["sala_a"]}
    assert "table" in a_tags and "chest" in a_tags                     # the chest is seen from A through the door (y 1.2..2.4)
    t = a_tags["table"]
    assert t["yaw"] == pytest.approx(math.degrees(math.atan2(1.5, -1.6)), abs=0.01)
    assert t["pitch"] < 0 and t["dist"] == pytest.approx(math.dist(H.EYES["sala_a"], (4.0, 0.4, 0.75)), abs=0.01)
    assert [x["text"] for x in tags["sala_c"]] == ["table"]            # C sees the table through the north door, not the chest
    assert [x["text"] for x in tags["sala_b"]] == ["chest"]


def test_project_tags_normal_and_range(house):
    sc, points = house
    tris = links.scene_triangles(sc)
    anchor = {"pos": (4.0, 0.4, 0.75), "text": "table", "normal": (0, 0, -1)}   # looks down: never seen from above the eye
    assert links.project_tags(points, [anchor], tris)["sala_a"] == []
    near = {"pos": (4.0, 0.4, 0.75), "text": "table", "normal": (0, 0, 1)}
    assert [t["text"] for t in links.project_tags(points, [near], tris, max_dist=1.0)["sala_a"]] == []
    assert [t["text"] for t in links.project_tags(points, [near], tris)["sala_a"]] == ["table"]


def test_project_tags_without_geometry_counts_all(house):
    _, points = house
    tags = links.project_tags(points, [{"pos": (2.5, 7.9, 1.0), "text": "far wall"}])
    assert all(len(v) == 1 for v in tags.values())


# ---- Blender BVH agrees --------------------------------------------------------------------------

def _blender():
    from visita_virtual.blender import jobs
    return jobs.find_blender()


@pytest.mark.skipif(_blender() is None, reason="Blender not found")
def test_blender_backend_matches_numpy(house, tmp_path):
    from formats.gltf import save_glb
    sc, points = house
    glb = tmp_path / "model.glb"
    save_glb(sc, glb)
    ref = links.compute_links(points, links.scene_triangles(sc))
    got = links.compute_links(points, glb)
    assert got == ref
    anchors = [{"pos": (4.0, 0.4, 0.75), "text": "table"}, {"pos": (7.5, 1.0, 0.5), "text": "chest"}]
    assert links.project_tags(points, anchors, glb) == links.project_tags(points, anchors, links.scene_triangles(sc))


# ---- layers the links see through, and manual links -----------------------------------------------

def _door_scene(layer_name):
    """A closed door (a group on ``layer_name``) in the way between x 0 and x 4."""
    from core.group import Group
    from core.layers import Layer
    from core.mesh import Mesh
    from core.scene import Scene
    sc = Scene()
    m = Mesh()
    H.add_box(m, (1.9, -1.0, 0.0), (2.1, 1.0, 2.5), (0.5, 0.3, 0.2))
    g = Group(m, name="Door")
    g.layer = layer_name
    sc.groups.append(g)
    sc.layers.append(Layer(layer_name))
    return sc


def test_closed_door_on_a_door_layer_is_a_link():
    sc = _door_scene("Porta")
    points = pts(a=(0.0, 0.0, 1.6), b=(4.0, 0.0, 1.6))
    assert links.default_open_layers(sc) == ["Porta"]
    res = links.compute_links(points, sc)                       # by the name: the door is no wall
    assert [l.to for l in res["a"]] == ["b"] and res.proposed == []
    res = links.compute_links(points, sc, open_layers=[])       # told otherwise: it is a wall, the points are joined for reachability only
    assert res.proposed == [("a", "b")]


def test_other_layer_names_block():
    sc = _door_scene("Paret")
    points = pts(a=(0.0, 0.0, 1.6), b=(4.0, 0.0, 1.6))
    assert links.default_open_layers(sc) == []
    assert links.compute_links(points, sc).proposed == [("a", "b")]
    assert links.compute_links(points, sc, open_layers=["Paret"]).proposed == []


def test_bim_door_is_a_link_without_naming_any_layer():
    from core.group import Group
    from core.mesh import Mesh
    from core.scene import Scene
    sc = Scene()
    m = Mesh()
    H.add_box(m, (1.9, -1.0, 0.0), (2.1, 1.0, 2.5), (0.5, 0.3, 0.2))
    g = Group(m, name="Door")
    g.ifc = {"class": "IfcDoor", "name": "D1"}
    sc.groups.append(g)
    points = pts(a=(0.0, 0.0, 1.6), b=(4.0, 0.0, 1.6))
    assert links.compute_links(points, sc).proposed == []                 # tagged IfcDoor: no wall
    g.ifc = {"class": "IfcWall", "name": "W"}
    assert links.compute_links(points, sc).proposed == [("a", "b")]       # any other class blocks
