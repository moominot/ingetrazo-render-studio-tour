# SPDX-License-Identifier: GPL-3.0-or-later
"""The modal that says a visit is being made: the step (of four), what is running now, the time spent and a rough guess of the time
left. Two buttons: «Hide» (also the X and Esc: the work goes on, the panel shows a bar and a message, a click on either brings the
modal back) and «Cancel» (asks first when it has been going for more than a minute). The work goes on while it is up (Blender
renders, the window keeps answering)."""
from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton,
                               QVBoxLayout)

from .flow import STAGES
from .texts import tr

#: Not before this much of the bar and of time: a guess from less would be wild.
MIN_FRACTION, MIN_SECONDS = 0.08, 15.0
#: Cancelling asks first once it has been going for this long (seconds).
CONFIRM_AFTER = 60.0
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


class GenerateDialog(QDialog):
    def __init__(self, parent=None, on_cancel=None, confirm=None, on_hidden=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Render Studio 360 Tour"))
        self.setWindowModality(Qt.WindowModal)
        self.setMinimumWidth(400)
        self._on_cancel, self._on_hidden = on_cancel, on_hidden
        self._confirm = confirm or self._ask
        self._cancelled = False
        self._finished = False
        self._t0 = time.monotonic()
        self._fraction, self._text = 0.0, tr("Starting…")
        lay = QVBoxLayout(self)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setTextFormat(Qt.RichText)
        lay.addWidget(self.label)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)
        row = QHBoxLayout()
        row.addStretch(1)
        self.hide_button = QPushButton(tr("Hide"))
        self.hide_button.setToolTip(tr("Close this window: the work goes on and the panel shows how far it is. Click the "
                                       "message or the bar there to see this window again."))
        self.cancel_button = QPushButton(tr("Cancel"))
        self.cancel_button.setToolTip(tr("Stop making the visit. What was already rendered is kept for next time."))
        self.hide_button.clicked.connect(self.hide_it)
        self.cancel_button.clicked.connect(self._cancel_asked)
        row.addWidget(self.hide_button)
        row.addWidget(self.cancel_button)
        lay.addLayout(row)
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._paint)               # the clock moves in the long silent steps too
        self._tick.start()
        self._paint()
        self.show()
        QApplication.processEvents()

    # (the old QProgressDialog's names, which the panel's tests read)
    def labelText(self) -> str:  # noqa: N802
        return self.label.text()

    def value(self) -> int:
        return self.bar.value()

    def elapsed(self) -> float:
        return time.monotonic() - self._t0

    def update_to(self, fraction: float, text: str) -> None:
        self._fraction = max(0.0, min(1.0, float(fraction)))
        self._text = text or self._text
        self.bar.setValue(int(self._fraction * 1000))
        self._paint()
        QApplication.processEvents()

    def _paint(self) -> None:
        k = stage_of(self._fraction)
        name = tr(_NAMES.get(STAGES[k][0], STAGES[k][0]))
        elapsed = self.elapsed()
        parts = [tr("Elapsed {time}", time=clock(elapsed))]
        guess = "" if self._cancelled else left_text(self._fraction, elapsed)
        if guess:
            parts.append(guess)
        head = tr("Step {k} of {n}: {name}", k=k + 1, n=len(STAGES), name=name)
        detail = tr("Cancelling…") if self._cancelled else self._text
        self.label.setText(f"<b>{head}</b><br>{detail}<br><span style='color:gray'>{' · '.join(parts)}</span><br>"
                           f"<span style='color:gray'>{tr('It goes on if you hide this window. Do not edit the model meanwhile: it is being exported.')}</span>")

    def hide_it(self) -> None:
        """Hide the window; the work does not stop."""
        self.hide()
        if self._on_hidden is not None and not self._finished:
            self._on_hidden()

    def reject(self) -> None:                                  # the X and Esc: hide, not cancel
        self.hide_it()

    def closeEvent(self, ev) -> None:  # noqa: N802 (Qt)
        ev.ignore()
        self.hide_it()

    def _ask(self, text: str) -> bool:
        return QMessageBox.question(self, tr("Render Studio 360 Tour"), text) == QMessageBox.Yes

    def _cancel_asked(self) -> None:
        """Cancel was pressed: sure? (after a minute); the window stays until the flow really stops."""
        if self._cancelled:
            return
        if self.elapsed() > CONFIRM_AFTER and not self._confirm(
                tr("Cancel the visit? It has been working for {time}. What was already rendered is kept for next time.",
                   time=clock(self.elapsed()))):
            return
        self._cancelled = True
        if self._on_cancel is not None:
            self._on_cancel()
        self.cancel_button.setEnabled(False)
        self._paint()

    def finish(self) -> None:
        self._finished = True
        self._tick.stop()
        self.hide()
        self.deleteLater()
