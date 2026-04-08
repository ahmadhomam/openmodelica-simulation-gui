"""
OpenModelica Simulation Runner
================================
A PyQt6 desktop application to launch and monitor OpenModelica
compiled simulation executables with configurable time parameters.

Author  : <Your Name>
License : MIT
"""

import sys
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QLabel, QLineEdit, QPushButton,
    QFileDialog, QVBoxLayout, QHBoxLayout,
    QTextEdit, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
# from PyQt6.QtGui import QFont, QColor, QPalette, QIcon


# ---------------------------------------------------------------------------
# Palette & Style
# ---------------------------------------------------------------------------

STYLESHEET = """
/* ── Window ───────────────────────────────────────────────────── */
QMainWindow, QWidget#root {
    background-color: #0f1117;
}

/* ── Section card ─────────────────────────────────────────────── */
QFrame#card {
    background-color: #1a1d27;
    border: 1px solid #2a2d3e;
    border-radius: 10px;
}

/* ── Labels ───────────────────────────────────────────────────── */
QLabel#heading {
    color: #e2e8f0;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.5px;
}
QLabel#sub {
    color: #64748b;
    font-size: 12px;
}
QLabel#field-label {
    color: #94a3b8;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}
QLabel#badge {
    color: #38bdf8;
    background-color: #0c2a3e;
    border: 1px solid #1e4a6e;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}

/* ── Inputs ───────────────────────────────────────────────────── */
QLineEdit {
    background-color: #0f1117;
    border: 1px solid #2a2d3e;
    border-radius: 6px;
    color: #e2e8f0;
    font-size: 13px;
    padding: 8px 12px;
    selection-background-color: #38bdf8;
}
QLineEdit:focus {
    border: 1px solid #38bdf8;
}
QLineEdit:disabled {
    color: #475569;
}

/* ── Buttons ──────────────────────────────────────────────────── */
QPushButton#browse-btn {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 6px;
    color: #94a3b8;
    font-size: 12px;
    font-weight: 600;
    padding: 8px 16px;
    min-width: 80px;
}
QPushButton#browse-btn:hover {
    background-color: #263045;
    border-color: #38bdf8;
    color: #e2e8f0;
}

QPushButton#run-btn {
    background-color: #0ea5e9;
    border: none;
    border-radius: 8px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.5px;
    padding: 12px 0;
}
QPushButton#run-btn:hover {
    background-color: #38bdf8;
}
QPushButton#run-btn:pressed {
    background-color: #0284c7;
}
QPushButton#run-btn:disabled {
    background-color: #1e3a4a;
    color: #475569;
}

QPushButton#clear-btn {
    background-color: transparent;
    border: 1px solid #2a2d3e;
    border-radius: 6px;
    color: #64748b;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 12px;
}
QPushButton#clear-btn:hover {
    border-color: #475569;
    color: #94a3b8;
}

/* ── Output box ───────────────────────────────────────────────── */
QTextEdit#output {
    background-color: #080b10;
    border: 1px solid #1e293b;
    border-radius: 8px;
    color: #7dd3fc;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
    padding: 10px;
    selection-background-color: #1e3a4a;
}

/* ── Divider ──────────────────────────────────────────────────── */
QFrame#divider {
    background-color: #2a2d3e;
    max-height: 1px;
    border: none;
}

/* ── Scrollbar ────────────────────────────────────────────────── */
QScrollBar:vertical {
    background: transparent;
    width: 6px;
}
QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 3px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""


# ---------------------------------------------------------------------------
# Worker thread — keeps the UI responsive during simulation
# ---------------------------------------------------------------------------

class SimulationWorker(QThread):
    """
    Runs the simulation executable in a background thread so the UI
    never freezes, even for long-running models.
    """

    output_ready = pyqtSignal(str)   # emits stdout/stderr lines
    finished_ok = pyqtSignal()       # emits when returncode == 0
    finished_err = pyqtSignal(str)   # emits with error description

    TIMEOUT_SECONDS = 60

    def __init__(self, command: list[str]) -> None:
        super().__init__()
        self._command = command

    def run(self) -> None:
        """Execute the simulation command and emit progress signals."""
        try:
            # 1. Get the directory where the executable is located
            exe_dir = str(Path(self._command[0]).parent)
            result = subprocess.run(
                self._command,
                capture_output=True,
                text=True,
                timeout=self.TIMEOUT_SECONDS,
                cwd=exe_dir
            )
            combined = (result.stdout + result.stderr).strip()
            if combined:
                self.output_ready.emit(combined)

            if result.returncode == 0:
                self.finished_ok.emit()
            else:
                self.finished_err.emit(
                    f"Process exited with code {result.returncode}."
                )

        except subprocess.TimeoutExpired:
            self.finished_err.emit(
                f"Simulation timed out after {self.TIMEOUT_SECONDS} seconds."
            )
        except FileNotFoundError:
            self.finished_err.emit(
                "Executable not found. Please check the path and try again."
            )
        except OSError as exc:
            self.finished_err.emit(f"OS error: {exc}")


# ---------------------------------------------------------------------------
# Input validator
# ---------------------------------------------------------------------------

class InputValidator:
    """
    Validates simulation parameters against the task specification:
        0 <= startTime < stopTime < 5
    """

    @staticmethod
    def validate(
        exe_path: str,
        start_raw: str,
        stop_raw: str
    ) -> tuple[str, int, int]:
        """
        Parse and validate all three inputs.

        Returns:
            (exe_path, start_time, stop_time) if valid.

        Raises:
            ValueError with a descriptive message if any check fails.
        """
        if not exe_path:
            raise ValueError(
                "No executable selected. Use 'Browse' to choose one."
                )

        resolved = Path(exe_path)
        if not resolved.exists():
            raise ValueError(f"File not found:\n{exe_path}")

        try:
            start = int(start_raw.strip())
        except ValueError:
            raise ValueError("Start Time must be a whole number (e.g. 0).")

        try:
            stop = int(stop_raw.strip())
        except ValueError:
            raise ValueError("Stop Time must be a whole number (e.g. 3).")

        if start < 0:
            raise ValueError(
                "Start Time must be ≥ 0."
                )
        if start >= stop:
            raise ValueError(
                "Start Time must be strictly less than Stop Time."
                )
        if stop >= 5:
            raise ValueError("Stop Time must be less than 5.")

        return str(resolved), start, stop


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------

class SimulationApp(QMainWindow):
    """
    Main window for the OpenModelica Simulation Runner.

    Layout
    ------
    ┌─────────────────────────────────────────┐
    │  Header (title + badge)                 │
    ├─────────────────────────────────────────┤
    │  Card: Executable path  [Browse]        │
    │  Card: Start Time │ Stop Time           │
    │  [▶ Run Simulation]                     │
    ├─────────────────────────────────────────┤
    │  Output log                  [Clear]    │
    └─────────────────────────────────────────┘
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("OpenModelica Simulation Runner")
        self.setMinimumSize(580, 620)
        self.resize(640, 700)
        self._worker: SimulationWorker | None = None
        self._build_ui()

    # ------------------------------------------------------------------ UI --

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main = QVBoxLayout(root)
        main.setContentsMargins(24, 24, 24, 24)
        main.setSpacing(16)

        main.addWidget(self._make_header())
        main.addWidget(self._make_divider())
        main.addWidget(self._make_exe_card())
        main.addWidget(self._make_time_card())
        main.addWidget(self._make_run_button())
        main.addWidget(self._make_output_section())

    def _make_header(self) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)

        title = QLabel("Simulation Runner")
        title.setObjectName("heading")

        badge = QLabel("OpenModelica")
        badge.setObjectName("badge")

        row.addWidget(title)
        row.addStretch()
        row.addWidget(badge)
        return container

    def _make_divider(self) -> QFrame:
        line = QFrame()
        line.setObjectName("divider")
        line.setFrameShape(QFrame.Shape.HLine)
        return line

    def _make_exe_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        lbl = QLabel("EXECUTABLE")
        lbl.setObjectName("field-label")

        row = QHBoxLayout()
        row.setSpacing(8)

        self.exe_field = QLineEdit()
        self.exe_field.setPlaceholderText("Select simulation executable...")

        browse_btn = QPushButton("Browse")
        browse_btn.setObjectName("browse-btn")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self._on_browse)

        row.addWidget(self.exe_field)
        row.addWidget(browse_btn)

        layout.addWidget(lbl)
        layout.addLayout(row)
        return card

    def _make_time_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        header_lbl = QLabel("SIMULATION TIME RANGE")
        header_lbl.setObjectName("field-label")
        layout.addWidget(header_lbl)

        row = QHBoxLayout()
        row.setSpacing(16)

        # Start time
        start_col = QVBoxLayout()
        start_col.setSpacing(6)
        start_lbl = QLabel("Start Time  (integer ≥ 0)")
        start_lbl.setObjectName("sub")
        self.start_field = QLineEdit()
        self.start_field.setPlaceholderText("0")
        start_col.addWidget(start_lbl)
        start_col.addWidget(self.start_field)

        # Stop time
        stop_col = QVBoxLayout()
        stop_col.setSpacing(6)
        stop_lbl = QLabel("Stop Time  (integer < 5)")
        stop_lbl.setObjectName("sub")
        self.stop_field = QLineEdit()
        self.stop_field.setPlaceholderText("3")
        stop_col.addWidget(stop_lbl)
        stop_col.addWidget(self.stop_field)

        row.addLayout(start_col)
        row.addLayout(stop_col)
        layout.addLayout(row)

        # Constraint hint
        hint = QLabel("Constraint:  0  ≤  startTime  <  stopTime  <  5")
        hint.setObjectName("sub")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        return card

    def _make_run_button(self) -> QPushButton:
        self.run_btn = QPushButton("▶   Run Simulation")
        self.run_btn.setObjectName("run-btn")
        self.run_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_btn.setFixedHeight(46)
        self.run_btn.clicked.connect(self._on_run)
        return self.run_btn

    def _make_output_section(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header_row = QHBoxLayout()
        out_lbl = QLabel("OUTPUT")
        out_lbl.setObjectName("field-label")

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("clear-btn")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self._on_clear)

        header_row.addWidget(out_lbl)
        header_row.addStretch()
        header_row.addWidget(self.clear_btn)

        self.output_box = QTextEdit()
        self.output_box.setObjectName(
            "output")
        self.output_box.setReadOnly(True)
        self.output_box.setPlaceholderText(
            "Simulation output will appear here…")
        self.output_box.setMinimumHeight(160)

        layout.addLayout(header_row)
        layout.addWidget(self.output_box)
        return container

    # --------------------------------------------------------------- Slots --

    def _on_browse(self) -> None:
        """Open a file dialog and populate the executable field."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Simulation Executable",
            "",
            "Executables (*.exe);;All Files (*)",
        )
        if path:
            self.exe_field.setText(path)

    def _on_run(self) -> None:
        """Validate inputs and launch the simulation worker thread."""
        try:
            exe, start, stop = InputValidator.validate(
                self.exe_field.text(),
                self.start_field.text(),
                self.stop_field.text(),
            )
        except ValueError as exc:
            self._append_output(f"⚠  Validation error: {exc}", color="#f87171")
            return

        command = [exe, f"-override=startTime={start},stopTime={stop}"]
        self._append_output(f"$ {' '.join(command)}", color="#94a3b8")
        self._set_running(True)

        self._worker = SimulationWorker(command)
        self._worker.output_ready.connect(self._on_worker_output)
        self._worker.finished_ok.connect(self._on_worker_success)
        self._worker.finished_err.connect(self._on_worker_failure)
        self._worker.start()

    def _on_clear(self) -> None:
        self.output_box.clear()

    # --------------------------------------------------------- Worker slots --

    def _on_worker_output(self, text: str) -> None:
        self._append_output(
            text)

    def _on_worker_success(self) -> None:
        self._append_output(
            "✔  Simulation finished successfully.", color="#4ade80")

        # Show where results were saved
        exe_dir = Path(self.exe_field.text()).parent
        self._append_output(
            f"📁  Results saved to: {exe_dir}", color="#a3e635"
        )
        self._set_running(False)

    def _on_worker_failure(self, error: str) -> None:
        self._append_output(f"✘  {error}", color="#f87171")
        self._set_running(False)

    # ------------------------------------------------------------ Helpers ---

    def _set_running(self, running: bool) -> None:
        """Toggle UI state between idle and running."""
        self.run_btn.setEnabled(not running)
        self.run_btn.setText(
            "⏳  Running…" if running else "▶   Run Simulation"
        )

    def _append_output(self, text: str, color: str = "#7dd3fc") -> None:
        """Append a coloured line to the output log and auto-scroll."""
        self.output_box.append(
            f'<span style="color:{color};">{text}</span>'
        )
        self.output_box.verticalScrollBar().setValue(
            self.output_box.verticalScrollBar().maximum()
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Application entry point."""
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    app.setStyle("Fusion")

    window = SimulationApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
