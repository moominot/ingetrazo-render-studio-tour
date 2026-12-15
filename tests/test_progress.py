"""The modal of Generate: the step, what runs, the time spent and a rough guess of the time left."""
from PySide6.QtWidgets import QPushButton

from fakes import FakeApp, make_deps
from visita_virtual import flow, points as P, texts
from visita_virtual.panel import VisitPanel
from visita_virtual.progress import GenerateDialog, clock, left_text, stage_of


def test_stages_follow_the_flow_weights():
    assert [stage_of(f) for f in (0.0, 0.54, 0.55, 0.69, 0.70, 0.94, 0.95, 1.0)] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_the_time_left_is_a_guess_only_when_it_can_be():
    assert left_text(0.05, 120) == "" and left_text(0.5, 5) == "" and left_text(1.0, 100) == ""
    assert left_text(0.5, 120) == "about 2 min left"
    assert left_text(0.9, 120) == "less than a minute left"
    assert clock(75) == "1:15" and clock(5) == "0:05"


def test_the_time_left_in_catalan(monkeypatch):
    monkeypatch.setattr(texts, "LANGUAGE", lambda: "ca")
    assert left_text(0.5, 240) == "falten uns 4 min"


def test_dialog_says_the_step_and_what_runs(qapp):
    d = GenerateDialog(None)
    d.update_to(0.30, "Panorama 2 of 6: Hall")
    text = d.labelText()
    assert "Step 1 of 4: Panoramas" in text and "Panorama 2 of 6: Hall" in text and "hide this window" in text
    assert d.value() == 300
    d.update_to(0.60, "Working out the links…")
    assert "Step 2 of 4: Links" in d.labelText()
    d.finish()


def test_cancel_keeps_the_dialog_until_the_flow_stops(qapp):
    asked = []
    d = GenerateDialog(None, on_cancel=lambda: asked.append(1))
    d.cancel_button.click()
    assert asked == [1] and d.isVisible() and "Cancelling" in d.labelText() and not d.cancel_button.isEnabled()
    d.finish()


def test_the_x_and_escape_hide_it_and_do_not_cancel(qapp):
    asked, hidden = [], []
    d = GenerateDialog(None, on_cancel=lambda: asked.append(1), on_hidden=lambda: hidden.append(1))
    d.close()                                                      # the X
    assert not d.isVisible() and hidden == [1] and asked == []
    d.show()
    d.reject()                                                     # Esc
    assert not d.isVisible() and hidden == [1, 1] and asked == []
    d.show()
    d.hide_button.click()
    assert not d.isVisible() and asked == []
    d.finish()


def test_cancel_asks_only_after_a_minute(qapp):
    asked, said = [], []
    d = GenerateDialog(None, on_cancel=lambda: asked.append(1), confirm=lambda t: (said.append(t), False)[1])
    d.cancel_button.click()                                       # fresh: no question
    assert asked == [1] and said == []
    d.finish()
    d = GenerateDialog(None, on_cancel=lambda: asked.append(2), confirm=lambda t: (said.append(t), False)[1])
    d._t0 -= 61
    d.cancel_button.click()                                       # a minute in: it asks, and «no» keeps going
    assert asked == [1] and len(said) == 1 and d.cancel_button.isEnabled() and "Cancelling" not in d.labelText()
    d._confirm = lambda t: True
    d.cancel_button.click()
    assert asked == [1, 2]
    d.finish()


def test_generate_opens_and_closes_the_modal(qapp, tmp_path):
    app = FakeApp()
    deps, _calls = make_deps()
    panel = VisitPanel(app, deps=deps, deferred=False)
    panel.settings.out_dir = str(tmp_path / "out")
    panel.settings.save = lambda: None
    P.add_point(app.history, app.scene, app.viewport.camera, (1.0, 1.0, 0.0), None)
    seen = []
    real = panel._on_progress
    panel._on_progress = lambda f, t: (seen.append(panel._dialog is not None), real(f, t))
    panel.generate_clicked()
    assert seen and all(seen) and panel._dialog is None
