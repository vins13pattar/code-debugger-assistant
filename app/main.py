"""Entry point for the Code Debugger Assistant."""

from app.ui.debugger_app import DebuggerApp


def main() -> None:
    DebuggerApp().run()


if __name__ == "__main__":
    main()
