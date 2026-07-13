"""Manager graph (Milestone 3).

Built with LangGraph when installed; otherwise an identical sequential
fallback runs the same node functions, so /agent/run always works.

Tasks → node pipelines:
  search            : search
  analyze           : load_context → resume_analyzer
  match             : load_context → matcher
  write_resume      : load_context → matcher → resume_writer
  cover_letter      : load_context → matcher → cover_letter
  company_research  : load_context → company_research
  interview_coach   : load_context → interview_coach
  career_advice     : load_context → career_advisor
  full_pipeline     : load_context → matcher → resume_analyzer → resume_writer → cover_letter
"""
from __future__ import annotations

import logging
from functools import partial

from sqlalchemy.orm import Session

from agents.nodes.core_nodes import (career_advisor_node, company_research_node,
                                     cover_letter_node, interview_coach_node,
                                     load_context, matcher_node,
                                     resume_analyzer_node, resume_writer_node,
                                     search_node)
from agents.state import AgentState

logger = logging.getLogger(__name__)

PIPELINES: dict[str, list] = {
    "search": [search_node],
    "analyze": [load_context, resume_analyzer_node],
    "match": [load_context, matcher_node],
    "write_resume": [load_context, matcher_node, resume_writer_node],
    "cover_letter": [load_context, matcher_node, cover_letter_node],
    "company_research": [load_context, company_research_node],
    "interview_coach": [load_context, interview_coach_node],
    "career_advice": [load_context, career_advisor_node],
    "full_pipeline": [load_context, matcher_node, resume_analyzer_node,
                      resume_writer_node, cover_letter_node],
}


def _run_with_langgraph(db: Session, state: AgentState, nodes: list) -> AgentState:
    from langgraph.graph import END, StateGraph

    graph = StateGraph(AgentState)
    names = []
    for fn in nodes:
        name = fn.__name__
        graph.add_node(name, partial(fn, db))
        names.append(name)
    graph.set_entry_point(names[0])
    for a, b in zip(names, names[1:]):
        graph.add_edge(a, b)
    graph.add_edge(names[-1], END)
    result = graph.compile().invoke(state)
    return result if isinstance(result, AgentState) else AgentState(**dict(result))


def run_agent(db: Session, user_id: int, task: str, resume_id: int | None = None,
              job_id: int | None = None, query: str = "") -> dict:
    if task not in PIPELINES:
        raise ValueError(f"Unknown task '{task}'. One of: {sorted(PIPELINES)}")
    state = AgentState(task=task, user_id=user_id, resume_id=resume_id,
                       job_id=job_id, query=query)
    nodes = PIPELINES[task]
    try:
        import langgraph  # noqa: F401
        state = _run_with_langgraph(db, state, nodes)
        engine = "langgraph"
    except ImportError:
        for fn in nodes:
            state = fn(db, state)
        engine = "sequential-fallback"
    out = state.output()
    out["engine"] = engine
    return out
