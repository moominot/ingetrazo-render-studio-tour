# SPDX-License-Identifier: GPL-3.0-or-later
"""The modal that says a visit is being made: the step (of four), what is running now, the time spent and a rough guess of the time
left. Like Render Studio's, a window-modal ``QProgressDialog`` with Cancel; the work goes on in the background while it is up
(Blender renders, the window keeps answering)."""
from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QProgressDialog

from .flow import STAGES
from .texts import tr

#: Not before this much of the bar and of time: a guess from less would be wild.
MIN_FRACTION, MIN_SECONDS = 0.08, 15.0
_NAMES = {"Panoramas": "Panoramas", "Links": "Links", "Maps": "Maps", "Page": "Page"}


def stage_of(fraction: float) -> int:
    """0-based index of the stage the bar's ``fraction`` is in."""
    for k, (_name, end) in enumerate(STAGES):
        if fraction < end:
            return k
    return len(STAGES) - 1


def clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def left_text(fraction: float, elapsed: float) -> str:
    """«about 4 min left» from the share done and the time spent so far; ``""`` while it would be a wild guess."""
    if fraction < MIN_FRACTION or elapsed < MIN_SECONDS or fraction >= 1.0:
        return ""
    left = elapsed * (1.0 - fraction) / fraction
    if left < 60:
        return tr("less than a minute left")
    return tr("about {n} min left", n=int(round(left / 60.0)))


class GenerateDialog(QProgressDialog):
    def __init__(self, parent=None, on_cancel=None) -> None:
        super().__init__("", tr("Cancel"), 0, 1000, parent)
        self.setWindowTitle(tr("Visita virtual"))
        self.setWindowModality(Qt.WindowModal)
        self.setMinimumDuration(0)
        self.setAutoClose(False)
        self.setAutoReset(False)
        self.setMinimumWidth(400)
        self._on_cancel = on_cancel
        self._cancelled = False
        self._t0 = time.monotonic()
        self._fraction, self._text = 0.0, tr("Starting…")
        self.canceled.connect(self._cancel_asked)
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._paint)               # the clock moves in the long silent steps too
        self._tick.start()
        self._paint()
        self.setValue(0)
        self.show()
        QApplication.processEvents()

    def update_to(self, fraction: float, text: str) -> None:
        self._fraction = max(0.0, min(1.0, float(fraction)))
        self._text = text or self._text
        self.setValue(int(self._fraction * 1000))
        self._paint()
        QApplication.processEvents()

    def _paint(self) -> None:
        k = stage_of(self._fraction)
        name = tr(_NAMES.get(STAGES[k][0], STAGES[k][0]))
        elapsed = time.monotonic() - self._t0
        parts = [tr("Elapsed {time}", time=clock(elapsed))]
        guess = "" if self._cancelled else left_text(self._fraction, elapsed)
        if guess:
            parts.append(guess)
        head = tr("Step {k} of {n}: {name}", k=k + 1, n=len(STAGES), name=name)
        detail = tr("Cancelling…") if self._cancelled else self._text
        self.setLabelText(f"<b>{head}</b><br>{detail}<br><span style='color:gray'>{' · '.join(parts)}</span><br>"
                          f"<span style='color:gray'>{tr('It works in the background: you can wait here.')}</span>")

    def _cancel_asked(self) -> None:
        """Cancel was pressed: the dialog stays until the flow really stops."""
        self._cancelled = True
        if self._on_cancel is not None:
            self._on_cancel()
        self.setCancelButton(None)
        self.show()
        self._paint()

    def finish(self) -> None:
        self._tick.stop()
        self.canceled.disconnect(self._cancel_asked)
        self.reset()
        self.hide()
        self.deleteLater()
