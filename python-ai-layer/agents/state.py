"""
LangGraph shared state schema.
Every agent reads from and writes to this TypedDict — it flows through the graph.
"""

from typing import Annotated, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class IncidentState(TypedDict):
    # The original incident description submitted by the user
    incident_description: str

    # Conversation messages (tool calls, observations, agent outputs)
    messages: Annotated[list, add_messages]

    # Findings populated by each specialized agent
    log_analysis: Optional[str]
    metric_analysis: Optional[str]
    anomaly_findings: Optional[str]
    root_cause: Optional[str]

    # Final structured output
    incident_summary: Optional[str]
    recommended_actions: Optional[list[str]]

    # Human-in-the-loop: analyst can approve or override root cause
    human_approved: Optional[bool]
    human_feedback: Optional[str]

    # Routing control
    next_agent: Optional[str]
