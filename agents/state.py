"""Typed shared state passed between agent nodes."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AgentState(BaseModel):
    """The single state object flowing through the graph.

    Nodes read what they need and write their outputs; nothing else.
    """
    task: str
    user_id: int
    resume_id: int | None = None
    job_id: int | None = None
    query: str = ""

    # Node outputs
    resume_parsed: dict = Field(default_factory=dict)
    resume_text: str = ""
    job: dict = Field(default_factory=dict)
    search_results: list[dict] = Field(default_factory=list)
    match: dict = Field(default_factory=dict)
    analysis: dict = Field(default_factory=dict)
    generated_resume: str = ""
    cover_letter: str = ""
    company_research: dict = Field(default_factory=dict)
    coaching: str = ""
    advice: str = ""

    errors: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)

    def note(self, step: str) -> None:
        self.steps.append(step)

    def fail(self, node: str, exc: Exception | str) -> None:
        self.errors.append(f"{node}: {exc}")

    def output(self) -> dict[str, Any]:
        return self.model_dump(exclude={"resume_text"})
