"""
FastAPI application — REST interface to the LangGraph incident analysis engine.
Called by Java Spring Boot microservices via HTTP.

Endpoints:
  POST /analyze              → start a new incident analysis
  GET  /incident/{id}        → get current state / results
  POST /incident/{id}/resume → resume after human checkpoint
  GET  /incident/{id}/stream → SSE stream of real-time updates (bonus)
"""

import asyncio
import json
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from agents.graph import build_graph
from api.models import AnalyzeRequest, ResumeRequest, IncidentStateResponse

app = FastAPI(
    title="Incident Root Cause Analyzer - AI Engine",
    description="LangGraph multi-agent RCA engine. Called by Spring Boot services.",
    version="1.0.0",
)

# Cache compiled graph (shared across requests)
_graph = None
_checkpointer = None


def get_graph(use_hitl: bool = True):
    global _graph, _checkpointer
    if _graph is None:
        _graph, _checkpointer = build_graph(use_hitl=use_hitl)
    return _graph, _checkpointer


def _thread_config(incident_id: str) -> dict:
    return {"configurable": {"thread_id": incident_id}}


@app.post("/analyze", response_model=IncidentStateResponse)
def start_analysis(request: AnalyzeRequest):
    """
    Start a new incident analysis. Runs the LangGraph pipeline until
    human_checkpoint (if HITL enabled) or completion.
    """
    graph, _ = get_graph(use_hitl=request.use_hitl)
    config = _thread_config(request.incident_id)

    initial_state = {
        "incident_description": request.description,
        "messages": [],
        "human_approved": None,
        "human_feedback": None,
    }

    # Run graph — stops at human_checkpoint interrupt if HITL enabled
    final_state = graph.invoke(initial_state, config=config)

    return _build_response(request.incident_id, final_state, request.use_hitl)


@app.get("/incident/{incident_id}", response_model=IncidentStateResponse)
def get_incident_state(incident_id: str):
    """Get the current state of an incident analysis (including partial results)."""
    graph, _ = get_graph()
    config = _thread_config(incident_id)

    state = graph.get_state(config)
    if state is None or state.values is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    return _build_response(incident_id, state.values, use_hitl=True)


@app.post("/incident/{incident_id}/resume", response_model=IncidentStateResponse)
def resume_after_human_review(incident_id: str, request: ResumeRequest):
    """
    Resume the graph after human review at the checkpoint.
    If approved=False, analyst can provide feedback to re-run RCA.
    """
    graph, _ = get_graph(use_hitl=True)
    config = _thread_config(incident_id)

    # Update state with human decision
    graph.update_state(config, {
        "human_approved": request.approved,
        "human_feedback": request.feedback or "",
    })

    # Resume execution from checkpoint
    final_state = graph.invoke(None, config=config)

    return _build_response(incident_id, final_state, use_hitl=True)


@app.get("/incident/{incident_id}/stream")
async def stream_incident_analysis(incident_id: str, description: str):
    """
    SSE endpoint — streams real-time updates as each agent completes.
    Connect with EventSource in frontend or curl --no-buffer.
    """
    graph, _ = get_graph(use_hitl=False)
    config = _thread_config(f"{incident_id}-stream")

    initial_state = {
        "incident_description": description,
        "messages": [],
        "human_approved": None,
        "human_feedback": None,
    }

    async def event_generator() -> AsyncGenerator[str, None]:
        for event in graph.stream(initial_state, config=config, stream_mode="updates"):
            for node_name, node_output in event.items():
                payload = {
                    "agent": node_name,
                    "output": {k: v for k, v in node_output.items() if v is not None},
                }
                yield f"data: {json.dumps(payload)}\n\n"
                await asyncio.sleep(0)  # yield control to event loop
        yield "data: {\"agent\": \"__end__\", \"output\": {}}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "incident-rca-ai-engine"}


def _build_response(
    incident_id: str, state: dict, use_hitl: bool
) -> IncidentStateResponse:
    # Determine status
    if state.get("incident_summary"):
        status = "completed"
    elif state.get("root_cause") and use_hitl and state.get("human_approved") is None:
        status = "awaiting_approval"
    else:
        status = "running"

    return IncidentStateResponse(
        incident_id=incident_id,
        status=status,
        log_analysis=state.get("log_analysis"),
        metric_analysis=state.get("metric_analysis"),
        anomaly_findings=state.get("anomaly_findings"),
        root_cause=state.get("root_cause"),
        incident_summary=state.get("incident_summary"),
        recommended_actions=state.get("recommended_actions"),
        human_approved=state.get("human_approved"),
    )
