"""
Pydantic v2 schemas for the structured LLM response.
These are passed directly to model.with_structured_output() so the LLM
is constrained to return exactly this shape (OpenAI Structured Outputs).
"""

from typing import List, Literal
from pydantic import BaseModel, Field


class CodeIssue(BaseModel):
    """A single detected issue in the source code."""

    title: str = Field(description="Short title for the issue, e.g. 'Missing colon'")
    description: str = Field(description="Detailed explanation of the problem")
    line_number: int | None = Field(
        default=None,
        description="1-based line number where the issue occurs, if determinable",
    )
    severity: Literal["low", "medium", "high"] = Field(
        description="Impact severity: low (style/minor), medium (runtime risk), high (crash/data loss)"
    )
    suggested_fix: str = Field(
        description="Concise description of how to fix this specific issue"
    )


class DebugAnalysisResult(BaseModel):
    """Complete debugging analysis returned by the LLM."""

    language: str = Field(description="Detected or confirmed programming language")
    error_summary: str = Field(
        description="One-paragraph summary of all issues found in the code"
    )
    issues: List[CodeIssue] = Field(
        description="List of individual issues found, ordered by severity (high first)"
    )
    reasoning: str = Field(
        description="Step-by-step reasoning explaining how each issue was identified"
    )
    corrected_code: str = Field(
        description="Complete corrected version of the source code with all fixes applied"
    )
    change_summary: List[str] = Field(
        description="Bullet-point list of changes made in the corrected code"
    )
    confidence_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence in the analysis (0.0 = unsure, 1.0 = certain)",
    )
