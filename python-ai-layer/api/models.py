"""Pydantic request/response models for the FastAPI layer."""

from typing import Optional
from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    incident_id: str
    description: str
    use_hitl: bool = True


class ResumeRequest(BaseModel):
    incident_id: str
    approved: bool
    feedback: Optional[str] = None


class IncidentStateResponse(BaseModel):
    incident_id: str
    status: str           # "running" | "awaiting_approval" | "completed"
    log_analysis: Optional[str] = None
    metric_analysis: Optional[str] = None
    anomaly_findings: Optional[str] = None
    root_cause: Optional[str] = None
    incident_summary: Optional[str] = None
    recommended_actions: Optional[list[str]] = None
    human_approved: Optional[bool] = None
