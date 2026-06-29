"""
LangGraph Multi-Agent Orchestration Graph

Flow:
  START
    │
    ▼
  log_analyzer          ← Agent 1: searches logs, maps error timeline
    │
    ▼
  metric_correlator     ← Agent 2: queries metrics, finds anomalies
    │
    ▼
  anomaly_detector      ← Agent 3: cross-references alerts, maps blast radius
    │
    ▼
  root_cause_reasoner   ← Agent 4: synthesizes all findings → root cause
    │
    ▼
  human_checkpoint      ← HITL: analyst reviews and optionally provides feedback
    │
    ├── approved=True  ──▶  summary_writer  ← Agent 5: structured report + runbook actions
    │                            │
    │                            ▼
    │                           END
    │
    └── approved=False ──▶  root_cause_reasoner  (re-runs with human feedback)
"""

import os
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from agents.state import IncidentState
from agents.log_analyzer import make_log_analyzer_node
from agents.metric_correlator import make_metric_correlator_node
from agents.anomaly_detector import make_anomaly_detector_node
from agents.root_cause_reasoner import make_root_cause_reasoner_node
from agents.summary_writer import make_summary_writer_node

from tools.log_search import make_log_search_tool
from tools.metric_query import make_metric_query_tool
from tools.alert_lookup import make_alert_lookup_tool
from tools.runbook_search import make_runbook_search_tool

from rag.ingest import get_vector_store


def human_checkpoint_node(state: IncidentState) -> dict:
    """
    Human-in-the-loop checkpoint. Execution pauses here via LangGraph interrupt.
    The analyst reviews the root cause and can approve or provide feedback.
    When invoked via API, the caller resumes with human_approved=True/False.
    """
    # This node is a passthrough — the interrupt happens at graph level
    # The state is inspected by the analyst via GET /incident/{id}/review
    # and resumed via POST /incident/{id}/resume
    return {}


def should_rerun_rca(state: IncidentState) -> str:
    """Conditional edge: re-run RCA with feedback or proceed to summary."""
    if state.get("human_approved") is False and state.get("human_feedback"):
        return "root_cause_reasoner"
    return "summary_writer"


def build_graph(use_hitl: bool = True) -> tuple:
    """
    Build and compile the LangGraph incident analysis graph.
    Returns (compiled_graph, checkpointer).
    """
    load_dotenv()

    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
    )
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vectorstore = get_vector_store(embeddings)

    # Instantiate all LangChain tools
    all_tools = [
        make_log_search_tool(vectorstore),
        make_metric_query_tool(vectorstore),
        make_alert_lookup_tool(vectorstore),
        make_runbook_search_tool(vectorstore),
    ]

    # Build agent nodes
    log_analyzer = make_log_analyzer_node(llm, all_tools)
    metric_correlator = make_metric_correlator_node(llm, all_tools)
    anomaly_detector = make_anomaly_detector_node(llm, all_tools)
    root_cause_reasoner = make_root_cause_reasoner_node(llm)
    summary_writer = make_summary_writer_node(llm, all_tools)

    # Assemble the graph
    builder = StateGraph(IncidentState)

    builder.add_node("log_analyzer", log_analyzer)
    builder.add_node("metric_correlator", metric_correlator)
    builder.add_node("anomaly_detector", anomaly_detector)
    builder.add_node("root_cause_reasoner", root_cause_reasoner)
    builder.add_node("summary_writer", summary_writer)

    if use_hitl:
        builder.add_node("human_checkpoint", human_checkpoint_node)

    # Linear edges: each agent hands off to the next
    builder.set_entry_point("log_analyzer")
    builder.add_edge("log_analyzer", "metric_correlator")
    builder.add_edge("metric_correlator", "anomaly_detector")
    builder.add_edge("anomaly_detector", "root_cause_reasoner")

    if use_hitl:
        builder.add_edge("root_cause_reasoner", "human_checkpoint")
        builder.add_conditional_edges(
            "human_checkpoint",
            should_rerun_rca,
            {
                "root_cause_reasoner": "root_cause_reasoner",
                "summary_writer": "summary_writer",
            }
        )
    else:
        builder.add_edge("root_cause_reasoner", "summary_writer")

    builder.add_edge("summary_writer", END)

    # MemorySaver enables HITL interrupts and state persistence across calls
    checkpointer = MemorySaver()
    graph = builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["human_checkpoint"] if use_hitl else [],
    )
    return graph, checkpointer
