"""
Reusable Textual widgets for the Code Debugger Assistant.

Widgets:
  - IssueCard     : renders a single CodeIssue with severity badge
  - DiffViewer    : renders unified diff lines with +/- colour coding
  - CodeViewer    : read-only syntax-highlighted code panel
  - SectionHeader : styled section title
"""

from textual.app import ComposeResult
from textual.widgets import Static, Label
from textual.containers import Vertical, Horizontal
from textual import on
from rich.syntax import Syntax
from rich.text import Text

from app.agent.schemas import CodeIssue

# ─── Severity colours ──────────────────────────────────────────────────────────
SEVERITY_STYLE: dict[str, str] = {
    "high":   "bold white on red",
    "medium": "bold black on yellow",
    "low":    "bold white on dark_cyan",
}


class SectionHeader(Static):
    """A styled section title."""

    DEFAULT_CSS = """
    SectionHeader {
        background: $accent;
        color: $text;
        padding: 0 1;
        margin-bottom: 1;
        text-style: bold;
    }
    """


class IssueCard(Vertical):
    """
    Renders a single CodeIssue as a card with:
      - Severity badge  |  Title
      - Line number (if present)
      - Description
      - Suggested fix
    """

    DEFAULT_CSS = """
    IssueCard {
        border: round $accent-darken-2;
        padding: 1 2;
        margin-bottom: 1;
    }
    IssueCard .issue-header {
        height: 1;
    }
    IssueCard .issue-badge {
        width: auto;
        margin-right: 1;
    }
    IssueCard .issue-body {
        margin-top: 1;
        color: $text-muted;
    }
    IssueCard .issue-fix {
        margin-top: 1;
        color: $success;
    }
    """

    def __init__(self, issue: CodeIssue, index: int = 0, **kwargs):
        super().__init__(**kwargs)
        self.issue = issue
        self.index = index

    def compose(self) -> ComposeResult:
        issue = self.issue
        severity_style = SEVERITY_STYLE.get(issue.severity, "bold")
        badge_text = f" {issue.severity.upper()} "

        line_info = f"  Line {issue.line_number}" if issue.line_number else ""

        with Horizontal(classes="issue-header"):
            yield Static(
                Text(badge_text, style=severity_style),
                classes="issue-badge",
            )
            yield Label(f"[bold]{self.index}. {issue.title}[/bold]{line_info}")

        yield Static(issue.description, classes="issue-body")
        yield Static(f"💡 Fix: {issue.suggested_fix}", classes="issue-fix")


class DiffViewer(Static):
    """
    Renders a unified diff with colour-coded +/- lines.
    """

    DEFAULT_CSS = """
    DiffViewer {
        border: round $accent-darken-2;
        padding: 1 2;
        overflow-y: auto;
        height: auto;
        max-height: 20;
        background: $surface-darken-1;
    }
    """

    def __init__(self, diff_lines: list[str], **kwargs):
        super().__init__(**kwargs)
        self.diff_lines = diff_lines

    def render(self) -> Text:
        text = Text()
        if not self.diff_lines:
            text.append("No changes — code appears correct.", style="dim italic")
            return text

        for line in self.diff_lines:
            if line.startswith("+++") or line.startswith("---"):
                text.append(line + "\n", style="bold cyan")
            elif line.startswith("+"):
                text.append(line + "\n", style="bold green")
            elif line.startswith("-"):
                text.append(line + "\n", style="bold red")
            elif line.startswith("@@"):
                text.append(line + "\n", style="bold magenta")
            else:
                text.append(line + "\n", style="dim")
        return text


class CodeViewer(Static):
    """
    Read-only code panel with Rich syntax highlighting.
    """

    DEFAULT_CSS = """
    CodeViewer {
        border: round $accent-darken-2;
        padding: 0 1;
        overflow-y: auto;
        max-height: 20;
        background: $surface-darken-1;
    }
    """

    def __init__(
        self,
        code: str,
        language: str = "text",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._code = code
        self._language = language.lower()

    def render(self):
        # Map our language names to Pygments lexer aliases
        _LANG_MAP = {
            "python": "python",
            "javascript": "javascript",
            "typescript": "typescript",
            "java": "java",
            "go": "go",
            "c++": "cpp",
            "c": "c",
            "c#": "csharp",
            "ruby": "ruby",
            "rust": "rust",
            "php": "php",
            "swift": "swift",
            "kotlin": "kotlin",
            "html": "html",
            "css": "css",
            "json": "json",
            "yaml": "yaml",
            "shell": "bash",
            "bash": "bash",
            "sql": "sql",
        }
        lexer = _LANG_MAP.get(self._language, "text")
        return Syntax(
            self._code,
            lexer,
            theme="monokai",
            line_numbers=True,
            word_wrap=False,
        )
