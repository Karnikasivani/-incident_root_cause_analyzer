"""
Agent 5: Summary Writer
Generates a human-readable incident summary with structured output (Pydantic).
Includes root cause, timeline, impact, and recommended actions from runbooks.
"""

import json
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

from agents.state import IncidentState


class IncidentReport(BaseModel):
    title: str = Field(description="Short incident title")
    severity: str = Field(description="CRITICAL / HIGH / MEDIUM / LOW")
    summary: str = Field(description="2-3 sentence human-readable summary")
    root_cause: str = Field(description="One-sentence root cause statement")
    causal_chain: list[str] = Field(description="Ordered list of failure events")
    affected_services: list[str] = Field(description="List of impacted services")
    recommended_actions: list[str] = Field(description="Ordered remediation steps")
    prevention: list[str] = Field(description="Steps to prevent recurrence")


SUMMARY_WRITER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an Incident Summary Writer. Use the runbook_search tool
to find relevant remediation steps, then produce a complete structured incident report.

All Prior Analysis:
--- ROOT CAUSE ---
{root_cause}

--- LOG ANALYSIS ---
{log_analysis}

--- METRIC ANALYSIS ---
{metric_analysis}

--- ANOMALY FINDINGS ---
{anomaly_findings}

Search the runbook for remediation guidance related to the root cause, then return
a JSON object matching this exact schema:
{{
  "title": "string",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "summary": "string",
  "root_cause": "string",
  "causal_chain": ["step1", "step2", ...],
  "affected_services": ["service1", ...],
  "recommended_actions": ["action1", "action2", ...],
  "prevention": ["item1", "item2", ...]
}}

Return ONLY the JSON object, no markdown fences.
"""),
    ("human", "Incident: {incident_description}"),
    ("placeholder", "{agent_scratchpad}"),
])


def make_summary_writer_node(llm: ChatOpenAI, tools: list):
    runbook_tools = [t for t in tools if t.name == "runbook_search"]
    agent = create_tool_calling_agent(llm, runbook_tools, SUMMARY_WRITER_PROMPT)
    executor = AgentExecutor(agent=agent, tools=runbook_tools, verbose=True)

    def summary_writer_node(state: IncidentState) -> dict:
        result = executor.invoke({
            "incident_description": state["incident_description"],
            "root_cause": state.get("root_cause", ""),
            "log_analysis": state.get("log_analysis", ""),
            "metric_analysis": state.get("metric_analysis", ""),
            "anomaly_findings": state.get("anomaly_findings", ""),
        })
        raw = result["output"]
        # Parse structured JSON output
        try:
            report = json.loads(raw)
        except json.JSONDecodeError:
            # Fallback: extract JSON from mixed text
            import re
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            report = json.loads(match.group()) if match else {"raw_output": raw}

        return {
            "incident_summary": report.get("summary", raw),
            "recommended_actions": report.get("recommended_actions", []),
        }

    return summary_writer_node
