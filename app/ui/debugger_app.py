"""
DebuggerApp: root Textual application.
Holds shared state across all screens and sets the initial screen.
"""

from pathlib import Path

from textual.app import App, ComposeResult

from app.agent.schemas import DebugAnalysisResult
from app.config import APP_TITLE, APP_VERSION
from app.ui.screens import FileSelectionScreen


class DebuggerApp(App):
    """
    Root application for the Code Debugger Assistant.

    Shared state (set by screens and passed between them):
      file_path        : resolved Path to the loaded source file
      source_code      : raw source code string
      language         : detected language label
      analysis_result  : DebugAnalysisResult from the LCEL chain
    """

    TITLE = f"{APP_TITLE}  v{APP_VERSION}"
    SUB_TITLE = "AI-powered debugging with human-in-the-loop approval"

    CSS = """
    Screen {
        background: $surface;
    }
    Header {
        background: $accent-darken-3;
    }
    Footer {
        background: $accent-darken-3;
    }
    Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("escape", "go_back", "Back"),
    ]

    # ── Shared state ──────────────────────────────────────────────────────────
    file_path: Path | None = None
    source_code: str = ""
    language: str = ""
    analysis_result: DebugAnalysisResult | None = None

    # ── Lifecycle ─────────────────────────────────────────────────────────────
    def on_mount(self) -> None:
        self.push_screen(FileSelectionScreen())

    # ── Key bindings ──────────────────────────────────────────────────────────
    def action_go_back(self) -> None:
        if len(self.screen_stack) > 1:
            self.pop_screen()

    def action_quit(self) -> None:
        self.exit()
