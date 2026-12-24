"""What an AI agent can do with the tour: the actions on the panel, against a registry like IngeTrazo's."""
import pytest

from fakes import FakeApp, make_deps, point_ids
from visita_virtual import ai, flow, points as P
from visita_virtual.panel import VisitPanel


class AgentApp(FakeApp):
    """The two methods IngeTrazo gives the extensions, and a floor for every ray (the fake has no 3D view)."""

    def __init__(self) -> None:
        super().__init__()
        self.guide, self.offered = "", {}

    def set_ai_guide(self, text, title=None):
        self.guide = text

    def add_ai_action(self, name, fn, description, *, params=None, changes="document", confirm=None):
        self.offered[name] = (fn, params, changes, confirm)

    def cast_ray(self, origin, direction, reach=None, passable=None):
        x, y, z = origin
        if direction[2] < 0 and z > 0:
            return z
        if direction[2] > 0:
            return None
        return 0.8 if direction[0] > 0.99 else None


@pytest.fixture()
def made(qapp, tmp_path):
    app = AgentApp()
    deps, calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    out = tmp_path / "out"
    out.mkdir()
    panel.settings.out_dir = str(out)
    panel.settings.save = lambda: None
    return ai.register(app, panel), app, panel, calls


def _add(tour, n=2, **more):
    return tour.add_points([{"x": 1.0 + 3 * k, "y": 2.0, "z": 0.0, "name": f"Room {k + 1}", **more} for k in range(n)])["added"]


def test_an_older_ingetrazo_has_nothing_to_offer_to(qapp):
    app = FakeApp()
    assert ai.register(app, VisitPanel(app, deferred=False)) is None


def test_every_action_is_offered_with_the_arguments_it_takes(made):
    import inspect
    _tour, app, _panel, _ = made
    for name, (fn, params, _changes, confirm) in app.offered.items():
        takes = set(inspect.signature(fn).parameters)
        described = set((params or {}).get("properties", {}))
        assert described == takes, name
        if callable(confirm):
            assert set(inspect.signature(confirm).parameters) == takes, name
    for word in ("get_tour", "find_floors", "add_points", "show_point", "edit_point", "generate", "generation_status"):
        assert word in app.guide and word in app.offered
    assert len(app.guide) < 6000


def test_ingetrazo_takes_the_schemas(made):
    actions = pytest.importorskip("core.ai_actions")
    _tour, app, _panel, _ = made
    offer = actions.AIActions()
    offer.set_guide("visita_virtual", app.guide)
    for name, (fn, params, changes, confirm) in app.offered.items():
        offer.add("visita_virtual", actions.Action(name, fn, "x", params or {"type": "object"}, changes, confirm))


def test_points_and_zones(made):
    tour, _app, panel, _ = made
    zone = tour.add_zone("Garden", color="#112233")["id"]
    a, b = _add(tour, zone=zone, text="Hello", look_at=[5.0, 2.0, 1.6])
    assert point_ids(panel) == [a["id"], b["id"]]              # the panel shows them at once
    assert a["eye"] == pytest.approx([1.0, 2.0, 1.6]) and a["heading"] == 90.0 and a["text"] == "Hello" and a["zone"] == zone
    got = tour.get_tour()
    assert [p["name"] for p in got["points"]] == ["Room 1", "Room 2"]
    assert got["zones"][0]["color"] == "#112233" and not got["generating"]
    assert tour.edit_zone(zone, name="Patio")["name"] == "Patio"
    with pytest.raises(ValueError, match="rrggbb"):
        tour.edit_zone(zone, color="red")
    with pytest.raises(ValueError, match="no zone"):
        _add(tour, 1, zone="f9")


def test_a_new_point_looks_like_the_nearest_or_the_one_given(made):
    tour, app, _panel, _ = made
    a, b = _add(tour)
    for pid, sky in ((a["id"], "dawn"), (b["id"], "noon")):
        view = tour._view(pid)
        view.extras = {**view.extras, P.RS_KEY: {"sky": sky}}
        view.hidden_layers = [sky]
    near, given = tour.add_points([{"x": 4.5, "y": 2.0, "z": 0.0, "name": "Near"},
                                   {"x": 4.5, "y": 3.0, "z": 0.0, "name": "Given", "like": a["id"]}])["added"]
    got = [tour._view(p["id"]) for p in (near, given)]
    assert [v.extras[P.RS_KEY]["sky"] for v in got] == ["noon", "dawn"]
    assert [v.hidden_layers for v in got] == [["noon"], ["dawn"]]
    assert [P.data_of(v)["nom"] for v in got] == ["Near", "Given"]
    with pytest.raises(ValueError, match="no point"):
        tour.add_points([{"x": 0.0, "y": 0.0, "z": 0.0, "name": "x", "like": "p99"}])


def test_edit_moves_and_turns_the_point_and_nothing_else(made):
    tour, app, _panel, _ = made
    pid = _add(tour, 1, look_at=[5.0, 2.0, 1.6])[0]["id"]
    moved = tour.edit_point(pid, position=[4.0, 4.0, 3.0])
    assert moved["eye"] == pytest.approx([4.0, 4.0, 4.6]) and moved["heading"] == 90.0
    turned = tour.edit_point(pid, look_at=[4.0, 9.0, 4.6], name="Door", eye_height=1.2)
    assert turned["eye"] == pytest.approx([4.0, 4.0, 4.2]) and turned["heading"] == pytest.approx(0.0, abs=0.5)
    assert turned["name"] == "Door" and P.is_point(P.point_views(app.scene)[0])
    with pytest.raises(ValueError, match="no point"):
        tour.edit_point(pid, links_by_hand=["p99"])


def test_show_point_is_there_at_once_with_no_glide(made):
    from types import SimpleNamespace
    tour, app, _panel, _ = made
    pid = _add(tour, 1)[0]["id"]
    tour.show_point(pid)                                        # no scenes tray: the camera goes there
    assert tuple(app.viewport.camera.eye().toTuple()) == pytest.approx((1.0, 2.0, 1.6), abs=1e-4)
    seen = []
    app.window = SimpleNamespace(tray=SimpleNamespace(scenes=SimpleNamespace(
        show_view=lambda view, animate=True: seen.append((view.name, animate)))))
    tour.show_point(pid)
    assert seen == [("Room 1", False)]


def test_removing_names_what_goes(made):
    tour, app, _panel, _ = made
    a, b = _add(tour)
    confirm = app.offered["remove_points"][3]
    assert "Room 1" in confirm([a["id"]]) and "Room 2" not in confirm([a["id"]])
    assert tour.remove_points([a["id"], a["id"]]) == {"points_left": 1}


def test_find_floors(made):
    tour, _app, _panel, _ = made
    assert tour.find_floors(1.0, 1.0)["floors"] == [{"z": 0.0, "headroom_m": None, "clearance_m": 0.8, "water": False}]


def test_find_floors_says_which_is_water(made):
    tour, app, _panel, _ = made
    app.face_finish = lambda face, placement=None: face
    solid = app.cast_ray

    def cast(origin, direction, reach=None, passable=None):
        if passable is not None and passable("water" if origin[0] > 5 else "matte", None):
            return None
        return solid(origin, direction, reach)
    app.cast_ray = cast
    assert [tour.find_floors(x, 1.0)["floors"][0]["water"] for x in (1.0, 9.0)] == [False, True]


def test_set_tour_keeps_what_is_not_given(made):
    tour, _app, _panel, _ = made
    tour.set_tour(title="House", file_name="my house")
    got = tour.set_tour(theme="fosc", picture_width=4096)
    assert (got["title"], got["theme"], got["picture_width"], got["file_name"]) == ("House", "fosc", 4096, "my house.html")


def test_generate_says_the_file_and_asks_before_replacing_it(made, tmp_path):
    tour, app, panel, calls = made
    _add(tour)
    mine = panel.settings.out_dir
    other = tmp_path / "other"
    other.mkdir()
    ask = app.offered["generate"][3]
    assert ask(quality="final", folder=str(other)) is None
    out = tour.generate(quality="final", folder=str(other))
    assert out["state"] == "done" and out["file"] == str(other / "visita.html") and (other / "visita.html").is_file()
    assert panel.settings.out_dir == mine                                  # the user's folder is still theirs
    assert "already exists" in ask(quality="final", folder=str(other))
    assert ask(quality="preview", folder=str(other)) is None
    assert tour.generate()["file"].endswith("visita-preview.html")
    with pytest.raises(ValueError, match="absolute"):
        tour.generate(folder="here")


def test_a_preview_of_some_points_only(made):
    tour, _app, _panel, _ = made
    a, _b, c = _add(tour, 3)
    done = tour.generate(points=[a["id"], c["id"]])
    assert done["state"] == "done" and set(done["pictures"]) == {a["id"], c["id"]}
    assert len(tour.get_tour()["points"]) == 3
    with pytest.raises(ValueError, match="only for a preview"):
        tour.generate(quality="final", points=[a["id"]])
    with pytest.raises(ValueError, match="no point"):
        tour.generate(points=["p99"])


def test_a_generation_that_cannot_start_or_fails_says_why(made):
    tour, _app, panel, _ = made
    with pytest.raises(RuntimeError, match="no points"):
        tour.generate()
    assert tour.generation_status() == {"state": "idle"}
    _add(tour)

    def broken(*_a, **_k):
        raise flow.FlowError("No Blender at {where}", where="home")
    panel.deps = flow.Deps(render_panos=broken)
    assert tour.generate()["state"] == "failed"
    assert "home" in tour.generation_status()["message"]


def test_while_it_runs_it_is_followed_and_cancelled_and_nothing_is_edited(made):
    tour, _app, panel, _ = made
    _add(tour)
    panel.deferred = True                      # started, not yet running: what the agent finds between its calls
    assert tour.generate()["state"] == "running"
    assert tour.get_tour()["generating"]
    for edit in (lambda: _add(tour, 1), lambda: tour.generate(), lambda: tour.set_tour(title="x")):
        with pytest.raises(RuntimeError, match="being generated"):
            edit()
    assert tour.cancel_generation()["state"] == "cancelling"
    panel._run_flow()
    assert tour.generation_status()["state"] == "cancelled"
