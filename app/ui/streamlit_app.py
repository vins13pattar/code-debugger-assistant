"""
Streamlit Web UI for the Code Debugger Assistant.

5-step workflow:
  Step 1 — File Selection   : upload or enter path
  Step 2 — Code Preview     : syntax-highlighted source + language info
  Step 3 — Analysis         : run LLM chain with spinner → results
  Step 4 — Approval         : diff + corrected code + action buttons
  Step 5 — Status           : final outcome

Run:
    streamlit run app/ui/streamlit_app.py
"""

from __future__ import annotations

import difflib
from pathlib import Path

import streamlit as st

from app.core.file_loader import load_file, FileLoaderError, EmptyFileError
from app.core.language_detector import detect_language
from app.core.patch_writer import overwrite_file, save_corrected_copy
from app.agent.debugger_chain import run_analysis, LLMAnalysisError
from app.agent.schemas import DebugAnalysisResult
from app.config import APP_TITLE, APP_VERSION

# ─── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title=f"🐛 {APP_TITLE}",
    page_icon="🐛",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Session state ────────────────────────────────────────────────────────────

def _init_state() -> None:
    defaults: dict = {
        "step": 1,
        "file_path": None,       # Path | None
        "file_source": "path",   # "upload" | "path"
        "source_code": "",
        "language": "",
        "analysis_result": None,  # DebugAnalysisResult | None
        "status_success": None,
        "status_message": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ─── Constants ────────────────────────────────────────────────────────────────

STEP_LABELS = ["1 · File", "2 · Preview", "3 · Analysis", "4 · Approval", "5 · Done"]

LANG_MAP: dict[str, str] = {
    "Python": "python", "JavaScript": "javascript", "JavaScript (JSX)": "jsx",
    "TypeScript": "typescript", "TypeScript (TSX)": "tsx", "Java": "java",
    "Go": "go", "C++": "cpp", "C": "c", "C/C++ Header": "c",
    "C#": "csharp", "Ruby": "ruby", "Rust": "rust", "PHP": "php",
    "Swift": "swift", "Kotlin": "kotlin", "HTML": "html", "CSS": "css",
    "SCSS": "scss", "JSON": "json", "YAML": "yaml", "Shell": "bash",
    "Bash": "bash", "SQL": "sql", "Markdown": "markdown",
}

SEVERITY_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🔵"}

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _go(step: int) -> None:
    st.session_state["step"] = step


def _reset() -> None:
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    _init_state()


def _build_diff_text(original: str, corrected: str, filename: str = "file") -> str:
    """Return a unified diff string suitable for st.code(language='diff')."""
    lines = list(difflib.unified_diff(
        original.splitlines(),
        corrected.splitlines(),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
        lineterm="",
    ))
    return "\n".join(lines) if lines else "(no changes)"


def _render_header() -> None:
    st.title(f"🐛 {APP_TITLE}")
    st.caption(f"AI-powered code debugger with human-in-the-loop approval · v{APP_VERSION}")


def _render_steps(current: int) -> None:
    cols = st.columns(len(STEP_LABELS))
    for i, (col, label) in enumerate(zip(cols, STEP_LABELS), start=1):
        with col:
            if i < current:
                st.success(f"✓ {label}", icon=None)
            elif i == current:
                st.info(label, icon=None)
            else:
                st.caption(label)
    st.divider()


# ─── Step 1 — File Selection ──────────────────────────────────────────────────

def _step1() -> None:
    st.subheader("📂 Load Your Source File")
    st.write("Upload a file directly, or provide an absolute path on disk.")

    tab_upload, tab_path = st.tabs(["⬆️ Upload File", "📁 Enter Path"])
    error: str = ""

    with tab_upload:
        uploaded = st.file_uploader("Source file", label_visibility="collapsed")
        if st.button("Load Uploaded File →", key="btn_upload", type="primary", use_container_width=True):
            if uploaded is None:
                error = "Please upload a file first."
            else:
                raw = uploaded.read().decode("utf-8", errors="replace")
                if not raw.strip():
                    error = "Uploaded file is empty."
                else:
                    fake_path = Path(uploaded.name)
                    st.session_state.update({
                        "source_code": raw,
                        "file_path": fake_path,
                        "file_source": "upload",
                        "language": detect_language(fake_path),
                    })
                    _go(2)
                    st.rerun()

    with tab_path:
        path_str = st.text_input(
            "Absolute file path",
            placeholder="/home/user/project/main.py",
            key="path_in",
        )
        if st.button("Load from Path →", key="btn_path", type="primary", use_container_width=True):
            if not path_str.strip():
                error = "Please enter a file path."
            else:
                try:
                    src, resolved = load_file(path_str.strip())
                    st.session_state.update({
                        "source_code": src,
                        "file_path": resolved,
                        "file_source": "path",
                        "language": detect_language(resolved),
                    })
                    _go(2)
                    st.rerun()
                except (FileNotFoundError, EmptyFileError, FileLoaderError) as exc:
                    error = str(exc)

    if error:
        st.error(f"⚠️ {error}")


# ─── Step 2 — Code Preview ────────────────────────────────────────────────────

def _step2() -> None:
    fp: Path = st.session_state["file_path"]
    src: str = st.session_state["source_code"]
    lang: str = st.session_state["language"]

    lines = src.splitlines()
    st.subheader(f"📄 {fp.name}")
    col_lang, col_lines, col_bytes = st.columns(3)
    col_lang.metric("Language", lang)
    col_lines.metric("Lines", f"{len(lines):,}")
    col_bytes.metric("Size", f"{len(src):,} B")

    st.code(src, language=LANG_MAP.get(lang, "text"), line_numbers=True)

    c1, _, c2 = st.columns([1, 5, 1])
    with c1:
        if st.button("← Back", key="prev_back"):
            _go(1)
            st.rerun()
    with c2:
        if st.button("Analyze with AI →", key="prev_next", type="primary"):
            _go(3)
            st.rerun()


# ─── Step 3 — Analysis ────────────────────────────────────────────────────────

def _step3() -> None:
    if st.session_state["analysis_result"] is None:
        with st.spinner("🤖 Analyzing your code with AI…"):
            try:
                result = run_analysis(
                    source_code=st.session_state["source_code"],
                    language=st.session_state["language"],
                )
                st.session_state["analysis_result"] = result
            except LLMAnalysisError as exc:
                st.error(f"❌ Analysis failed:\n\n{exc}")
                if st.button("← Back to Preview", key="err_back"):
                    _go(2)
                    st.rerun()
                return

    result: DebugAnalysisResult = st.session_state["analysis_result"]

    # Summary
    st.subheader("🔍 Analysis Results")
    with st.container(border=True):
        st.markdown("**Summary**")
        st.write(result.error_summary)

    # Confidence
    pct = int(result.confidence_score * 100)
    st.metric("AI Confidence", f"{pct}%")
    st.progress(result.confidence_score)

    # Issues
    st.subheader(f"⚠️ Issues Found ({len(result.issues)})")
    if result.issues:
        for i, issue in enumerate(result.issues, start=1):
            emoji = SEVERITY_EMOJI.get(issue.severity, "⚪")
            line_label = f" · Line {issue.line_number}" if issue.line_number else ""
            with st.expander(
                f"{emoji} [{issue.severity.upper()}] {issue.title}{line_label}",
                expanded=(i == 1),
            ):
                st.write(issue.description)
                st.info(f"💡 **Fix:** {issue.suggested_fix}")
    else:
        st.success("✅ No issues found — code looks correct!")

    # Reasoning
    with st.expander("🧠 AI Reasoning"):
        st.write(result.reasoning)

    c1, _, c2 = st.columns([1, 5, 1])
    with c1:
        if st.button("← Back", key="ana_back"):
            st.session_state["analysis_result"] = None
            _go(2)
            st.rerun()
    with c2:
        if st.button("Review & Approve →", key="ana_next", type="primary"):
            _go(4)
            st.rerun()


# ─── Step 4 — Approval ────────────────────────────────────────────────────────

def _step4() -> None:
    result: DebugAnalysisResult = st.session_state["analysis_result"]
    fp: Path = st.session_state["file_path"]
    src: str = st.session_state["source_code"]
    lang: str = st.session_state["language"]

    st.subheader("📋 Review Proposed Changes")

    # Change summary
    if result.change_summary:
        with st.container(border=True):
            st.markdown("**Changes**")
            for change in result.change_summary:
                st.markdown(f"- {change}")

    # Diff
    st.markdown("**Diff** (unified format)")
    diff_text = _build_diff_text(src, result.corrected_code, fp.name)
    st.code(diff_text, language="diff")

    # Corrected code
    with st.expander("📋 Corrected Code Preview"):
        st.code(result.corrected_code, language=LANG_MAP.get(lang, "text"), line_numbers=True)

    st.divider()

    is_uploaded = st.session_state.get("file_source") == "upload"

    # For uploaded files, let user specify save directory
    save_path = fp  # default: resolved path from "Enter Path" flow
    if is_uploaded:
        save_dir_str = st.text_input(
            "📁 Save directory (for Save / Overwrite)",
            placeholder="/home/user/project/",
            key="save_dir_input",
        )
        if save_dir_str and save_dir_str.strip():
            save_dir = Path(save_dir_str.strip()).resolve()
            if save_dir.is_dir():
                save_path = save_dir / fp.name
            else:
                st.warning(f"⚠️ Directory not found: {save_dir}")
                save_path = None
        else:
            save_path = None

    # Action buttons
    disable_fs = is_uploaded and save_path is None
    ext = fp.suffix
    corrected_filename = f"{fp.stem}_corrected{ext}"

    c_back, c_copy, c_over, c_dl, c_rej = st.columns([1, 2, 2, 2, 1])
    with c_back:
        if st.button("← Back", key="app_back"):
            _go(3)
            st.rerun()
    with c_copy:
        if st.button("💾 Save Corrected Copy", key="save_copy",
                      use_container_width=True, disabled=disable_fs):
            ok, msg = save_corrected_copy(save_path, result.corrected_code)
            st.session_state.update({"status_success": ok, "status_message": msg})
            _go(5)
            st.rerun()
    with c_over:
        if st.button("✅ Approve & Overwrite", key="overwrite", type="primary",
                      use_container_width=True, disabled=disable_fs):
            ok, msg = overwrite_file(save_path, result.corrected_code, create_backup=True)
            st.session_state.update({"status_success": ok, "status_message": msg})
            _go(5)
            st.rerun()
    with c_dl:
        st.download_button(
            label="⬇️ Download",
            data=result.corrected_code,
            file_name=corrected_filename,
            mime="text/plain",
            key="download_corrected",
            use_container_width=True,
        )
    with c_rej:
        if st.button("❌ Reject", key="reject", use_container_width=True):
            st.session_state.update({
                "status_success": True,
                "status_message": "🚫 Changes rejected. Original file unchanged.",
            })
            _go(5)
            st.rerun()


# ─── Step 5 — Status ──────────────────────────────────────────────────────────

def _step5() -> None:
    ok: bool = st.session_state["status_success"]
    msg: str = st.session_state["status_message"]

    if ok:
        st.success(f"✅ {msg}")
    else:
        st.error(f"❌ {msg}")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 Debug Another File", key="restart", type="primary", use_container_width=True):
            _reset()
            st.rerun()
    with c2:
        if st.button("📊 View Analysis Again", key="view_ana", use_container_width=True):
            _go(3)
            st.rerun()


# ─── Main router ──────────────────────────────────────────────────────────────

def main() -> None:
    _render_header()
    step: int = st.session_state["step"]
    _render_steps(step)
    {1: _step1, 2: _step2, 3: _step3, 4: _step4, 5: _step5}.get(step, _step1)()


main()
