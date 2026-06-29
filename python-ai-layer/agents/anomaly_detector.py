"""
Agent 3: Anomaly Detector
Synthesizes log + metric findings to surface the most critical anomalies
and identify the blast radius of the incident.
"""

from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate

from agents.state import IncidentState


ANOMALY_DETECTOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an Anomaly Detection Agent. You synthesize log and metric analysis
to identify the most critical anomalies, detect cascading failure patterns, and
determine the blast radius (which services and users were impacted).

Use the alert_lookup tool to find which alerts fired and cross-reference with
the log and metric findings.

Log Analysis:
{log_analysis}

Metric Analysis:
{metric_analysis}

Output a structured anomaly report covering:
1. Critical anomalies ranked by severity
2. Cascading failure chain (service A → service B → service C)
3. Blast radius: services impacted, estimated user impact
4. Timeline: when did things start degrading vs when they fully failed
5. Any early warning signals that preceded the incident
"""),
    ("human", "Incident: {incident_description}"),
    ("placeholder", "{agent_scratchpad}"),
])


def make_anomaly_detector_node(llm: ChatOpenAI, tools: list):
    anomaly_tools = [t for t in tools if t.name == "alert_lookup"]
    agent = create_tool_calling_agent(llm, anomaly_tools, ANOMALY_DETECTOR_PROMPT)
    executor = AgentExecutor(agent=agent, tools=anomaly_tools, verbose=True)

    def anomaly_detector_node(state: IncidentState) -> dict:
        result = executor.invoke({
            "incident_description": state["incident_description"],
            "log_analysis": state.get("log_analysis", ""),
            "metric_analysis": state.get("metric_analysis", ""),
        })
        return {"anomaly_findings": result["output"]}

    return anomaly_detector_node
