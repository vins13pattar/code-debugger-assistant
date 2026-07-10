"""
Five Textual screens for the Code Debugger Assistant workflow:

  Screen 1 — FileSelectionScreen   : file path input + validation
  Screen 2 — CodePreviewScreen     : show source + language badge
  Screen 3 — AnalysisScreen        : run chain, show spinner → results
  Screen 4 — ApprovalScreen        : diff + issues + approval buttons
  Screen 5 — StatusScreen          : final outcome message
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    LoadingIndicator,
    ProgressBar,
    RichLog,
    Static,
)
from textual.containers import Center, Horizontal, ScrollableContainer, Vertical
from textual import work, on

from app.core.file_loader import load_file, FileLoaderError, EmptyFileError
from app.core.language_detector import detect_language
from app.core.diff_builder import build_diff_lines, has_changes
from app.core.patch_writer import overwrite_file, save_corrected_copy
from app.agent.debugger_chain import run_analysis, LLMAnalysisError
from app.agent.schemas import DebugAnalysisResult
from app.ui.widgets import CodeViewer, DiffViewer, SectionHeader
from app.config import APP_TITLE

if TYPE_CHECKING:
    from app.ui.debugger_app import DebuggerApp


# ═══════════════════════════════════════════════════════════════════════════════
# Screen 1 — File Selection
# ═══════════════════════════════════════════════════════════════════════════════

class FileSelectionScreen(Screen):
    """Accept a file path, validate it, and proceed to code preview."""

    CSS = """
    FileSelectionScreen {
        align: center middle;
    }
    #file-box {
        width: 70;
        height: auto;
        border: double $accent;
        padding: 2 3;
    }
    #title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    #subtitle {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }
    #file-input {
        margin-bottom: 1;
    }
    #error-msg {
        color: $error;
        margin-top: 1;
        display: none;
    }
    #load-btn {
        width: 100%;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Center():
            with Vertical(id="file-box"):
                yield Static(f"🐛  {APP_TITLE}", id="title")
                yield Static(
                    "Enter the path to your source file to begin debugging.",
                    id="subtitle",
                )
                yield Input(
                    placeholder="e.g. /path/to/buggy_script.py",
                    id="file-input",
                )
                yield Button("Load File  →", variant="primary", id="load-btn")
                yield Static("", id="error-msg")
        yield Footer()

    def _show_error(self, msg: str) -> None:
        err = self.query_one("#error-msg", Static)
        err.update(f"⚠️  {msg}")
        err.styles.display = "block"

    def _clear_error(self) -> None:
        err = self.query_one("#error-msg", Static)
        err.update("")
        err.styles.display = "none"

    @on(Button.Pressed, "#load-btn")
    def on_load(self) -> None:
        self._clear_error()
        path_str = self.query_one("#file-input", Input).value.strip()
        if not path_str:
            self._show_error("Please enter a file path.")
            return

        try:
            source_code, resolved_path = load_file(path_str)
        except FileNotFoundError as exc:
            self._show_error(str(exc))
            return
        except EmptyFileError as exc:
            self._show_error(str(exc))
            return
        except FileLoaderError as exc:
            self._show_error(str(exc))
            return

        language = detect_language(resolved_path)

        # Store on app state and navigate
        app: DebuggerApp = self.app  # type: ignore[assignment]
        app.file_path = resolved_path
        app.source_code = source_code
        app.language = language
        app.push_screen(CodePreviewScreen())

    @on(Input.Submitted, "#file-input")
    def on_enter(self) -> None:
        self.on_load()


# ═══════════════════════════════════════════════════════════════════════════════
# Screen 2 — Code Preview
# ═══════════════════════════════════════════════════════════════════════════════

class CodePreviewScreen(Screen):
    """Display the loaded source code and language before analysis."""

    CSS = """
    CodePreviewScreen {
        padding: 1 2;
    }
    #lang-badge {
        background: $accent;
        color: $text;
        width: auto;
        padding: 0 2;
        margin-bottom: 1;
    }
    #code-scroll {
        height: 1fr;
    }
    #btn-row {
        height: 3;
        margin-top: 1;
        align: right middle;
    }
    #back-btn { margin-right: 1; }
    """

    def compose(self) -> ComposeResult:
        app: DebuggerApp = self.app  # type: ignore[assignment]
        yield Header(show_clock=True)
        yield SectionHeader(f"📄  {app.file_path.name}")  # type: ignore[union-attr]
        yield Static(f" 🔍 Language: {app.language} ", id="lang-badge")

        with ScrollableContainer(id="code-scroll"):
            yield CodeViewer(
                code=app.source_code,
                language=app.language,
                id="code-viewer",
            )

        with Horizontal(id="btn-row"):
            yield Button("← Back", variant="default", id="back-btn")
            yield Button("Analyze with AI  →", variant="primary", id="analyze-btn")

        yield Footer()

    @on(Button.Pressed, "#back-btn")
    def go_back(self) -> None:
        self.app.pop_screen()

    @on(Button.Pressed, "#analyze-btn")
    def start_analysis(self) -> None:
        self.app.push_screen(AnalysisScreen())


# ═══════════════════════════════════════════════════════════════════════════════
# Screen 3 — Analysis (spinner → results)
# ═══════════════════════════════════════════════════════════════════════════════

class AnalysisScreen(Screen):
    """Run the LCEL chain in a background worker and display results."""

    CSS = """
    AnalysisScreen {
        padding: 1 2;
    }
    #loading-box {
        align: center middle;
        height: 100%;
    }
    #loading-label {
        text-align: center;
        margin-bottom: 1;
        color: $accent;
        text-style: bold;
    }
    #results-container {
        display: none;
        height: auto;
    }
    #summary-box {
        border: round $accent-darken-2;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }
    #issues-content {
        border: round $accent-darken-2;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }
    #reasoning-box {
        border: round $accent-darken-2;
        padding: 1 2;
        margin-bottom: 1;
        color: $text-muted;
        height: auto;
    }
    #confidence-label {
        color: $text-muted;
        margin-bottom: 1;
    }
    #btn-row {
        height: 3;
        margin-top: 1;
        align: right middle;
    }
    #back-btn { margin-right: 1; }
    #error-box {
        border: round $error;
        padding: 1 2;
        color: $error;
        height: auto;
        display: none;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        with Vertical(id="loading-box"):
            yield Static("🤖  Analyzing your code with AI…", id="loading-label")
            yield LoadingIndicator()

        with ScrollableContainer(id="results-container"):
            yield SectionHeader("Analysis Results")
            yield Static("", id="error-box")
            yield Static("", id="summary-box")
            yield SectionHeader("Issues Found")
            yield Static("", id="issues-content")
            yield SectionHeader("AI Reasoning")
            yield Static("", id="reasoning-box")
            yield Static("", id="confidence-label")

        with Horizontal(id="btn-row"):
            yield Button("← Back", variant="default", id="back-btn")
            yield Button(
                "Review & Approve →", variant="primary", id="approve-btn", disabled=True
            )

        yield Footer()

    def on_mount(self) -> None:
        self._run_analysis()

    @work(exclusive=True, thread=True)
    def _run_analysis(self) -> None:
        """Run LCEL chain in a background thread to keep UI responsive."""
        app: DebuggerApp = self.app  # type: ignore[assignment]
        try:
            result = run_analysis(
                source_code=app.source_code,
                language=app.language,
            )
            app.analysis_result = result
            # call_from_thread must be called on app, not screen
            app.call_from_thread(self._show_results, result)
        except LLMAnalysisError as exc:
            app.call_from_thread(self._show_error, str(exc))

    def _show_results(self, result: DebugAnalysisResult) -> None:
        # Hide spinner, reveal results pane
        self.query_one("#loading-box").styles.display = "none"
        self.query_one("#results-container").styles.display = "block"

        # ── Summary ───────────────────────────────────────────────────────────
        self.query_one("#summary-box", Static).update(
            f"[bold]Summary:[/bold]\n{result.error_summary}"
        )

        # ── Issues (rendered as Rich markup — no dynamic mount needed) ────────
        SEVERITY_COLOR = {"high": "red", "medium": "yellow", "low": "cyan"}
        if result.issues:
            lines: list[str] = []
            for i, issue in enumerate(result.issues, start=1):
                color = SEVERITY_COLOR.get(issue.severity, "white")
                badge = f"[bold {color}] {issue.severity.upper()} [/bold {color}]"
                line_info = f"  (Line {issue.line_number})" if issue.line_number else ""
                lines.append(
                    f"{badge} [bold]{i}. {issue.title}[/bold]{line_info}"
                )
                lines.append(f"  {issue.description}")
                lines.append(f"  [green]💡 Fix: {issue.suggested_fix}[/green]")
                lines.append("")  # spacer between issues
            self.query_one("#issues-content", Static).update("\n".join(lines))
        else:
            self.query_one("#issues-content", Static).update(
                "✅ No issues found — code looks correct!"
            )

        # ── Reasoning ─────────────────────────────────────────────────────────
        self.query_one("#reasoning-box", Static).update(
            f"[bold]Reasoning:[/bold]\n{result.reasoning}"
        )

        # ── Confidence ────────────────────────────────────────────────────────
        pct = int(result.confidence_score * 100)
        self.query_one("#confidence-label", Static).update(
            f"🎯 Confidence: {pct}%"
        )

        # Enable next button
        self.query_one("#approve-btn", Button).disabled = False

    def _show_error(self, message: str) -> None:
        self.query_one("#loading-box").styles.display = "none"
        self.query_one("#results-container").styles.display = "block"
        err = self.query_one("#error-box", Static)
        err.update(f"❌ Analysis failed:\n{message}")
        err.styles.display = "block"

    @on(Button.Pressed, "#back-btn")
    def go_back(self) -> None:
        self.app.pop_screen()

    @on(Button.Pressed, "#approve-btn")
    def go_to_approval(self) -> None:
        self.app.push_screen(ApprovalScreen())


# ═══════════════════════════════════════════════════════════════════════════════
# Screen 4 — Human Approval
# ═══════════════════════════════════════════════════════════════════════════════

class ApprovalScreen(Screen):
    """Show the diff and corrected code; ask the user what to do."""

    CSS = """
    ApprovalScreen {
        padding: 1 2;
    }
    #change-summary {
        border: round $accent-darken-2;
        padding: 1 2;
        margin-bottom: 1;
    }
    #btn-row {
        height: 3;
        margin-top: 1;
        dock: bottom;
    }
    #btn-row Button {
        margin-right: 1;
    }
    """

    def compose(self) -> ComposeResult:
        app: DebuggerApp = self.app  # type: ignore[assignment]
        result: DebugAnalysisResult = app.analysis_result  # type: ignore[assignment]

        yield Header(show_clock=True)
        yield SectionHeader("📋  Review Proposed Changes")

        with ScrollableContainer():
            # Change summary bullets
            if result.change_summary:
                bullets = "\n".join(f"• {c}" for c in result.change_summary)
                yield Static(
                    f"[bold]Changes:[/bold]\n{bullets}", id="change-summary"
                )

            # Diff viewer
            yield SectionHeader("Diff  (red = removed, green = added)")
            diff_lines = build_diff_lines(
                original=app.source_code,
                corrected=result.corrected_code,
                filename=app.file_path.name,  # type: ignore[union-attr]
            )
            yield DiffViewer(diff_lines=diff_lines, id="diff-viewer")

            # Corrected code preview
            yield SectionHeader("Corrected Code Preview")
            yield CodeViewer(
                code=result.corrected_code,
                language=app.language,
                id="corrected-viewer",
            )

        with Horizontal(id="btn-row"):
            yield Button("← Back", variant="default", id="back-btn")
            yield Button("💾 Save Corrected Copy", variant="success", id="save-copy-btn")
            yield Button("✅ Approve & Overwrite", variant="primary", id="overwrite-btn")
            yield Button("❌ Reject", variant="error", id="reject-btn")

        yield Footer()

    @on(Button.Pressed, "#back-btn")
    def go_back(self) -> None:
        self.app.pop_screen()

    @on(Button.Pressed, "#overwrite-btn")
    def approve_overwrite(self) -> None:
        app: DebuggerApp = self.app  # type: ignore[assignment]
        success, msg = overwrite_file(
            file_path=app.file_path,  # type: ignore[arg-type]
            corrected_code=app.analysis_result.corrected_code,  # type: ignore[union-attr]
            create_backup=True,
        )
        app.push_screen(StatusScreen(success=success, message=msg))

    @on(Button.Pressed, "#save-copy-btn")
    def save_copy(self) -> None:
        app: DebuggerApp = self.app  # type: ignore[assignment]
        success, msg = save_corrected_copy(
            file_path=app.file_path,  # type: ignore[arg-type]
            corrected_code=app.analysis_result.corrected_code,  # type: ignore[union-attr]
        )
        app.push_screen(StatusScreen(success=success, message=msg))

    @on(Button.Pressed, "#reject-btn")
    def reject(self) -> None:
        self.app.push_screen(
            StatusScreen(success=True, message="🚫 Changes rejected. Original file unchanged.")
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Screen 5 — Status / Result
# ═══════════════════════════════════════════════════════════════════════════════

class StatusScreen(Screen):
    """Final screen: show success/failure message and offer to start over."""

    CSS = """
    StatusScreen {
        align: center middle;
    }
    #status-box {
        width: 60;
        border: double $accent;
        padding: 3 4;
        height: auto;
    }
    #status-icon {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }
    #status-msg {
        text-align: center;
        margin-bottom: 2;
    }
    #btn-row {
        align: center middle;
        height: 3;
    }
    #btn-row Button {
        margin: 0 1;
    }
    """

    def __init__(self, success: bool, message: str, **kwargs):
        super().__init__(**kwargs)
        self.success = success
        self.message = message

    def compose(self) -> ComposeResult:
        icon = "✅" if self.success else "❌"
        yield Header(show_clock=True)
        with Center():
            with Vertical(id="status-box"):
                yield Static(icon, id="status-icon")
                yield Static(self.message, id="status-msg")
                with Horizontal(id="btn-row"):
                    yield Button("Debug Another File", variant="primary", id="restart-btn")
                    yield Button("Quit", variant="default", id="quit-btn")
        yield Footer()

    @on(Button.Pressed, "#restart-btn")
    def restart(self) -> None:
        app: DebuggerApp = self.app  # type: ignore[assignment]
        # Clear shared state
        app.file_path = None
        app.source_code = ""
        app.language = ""
        app.analysis_result = None
        # Pop screens until only [base_screen, FileSelectionScreen] remain.
        # Stopping at > 2 (not > 1) avoids removing FileSelectionScreen itself.
        while len(app.screen_stack) > 2:
            app.pop_screen()
        # Reset the file input so it appears fresh
        try:
            app.screen.query_one("#file-input").clear()  # type: ignore[union-attr]
            app.screen.query_one("#error-msg").styles.display = "none"  # type: ignore[union-attr]
        except Exception:
            pass

    @on(Button.Pressed, "#quit-btn")
    def quit_app(self) -> None:
        self.app.exit()
