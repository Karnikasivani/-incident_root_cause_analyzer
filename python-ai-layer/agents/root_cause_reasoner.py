"""
Agent 4: Root Cause Reasoner
The core reasoning agent — synthesizes all findings to produce the definitive
root cause using chain-of-thought reasoning grounded in evidence.
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.state import IncidentState


ROOT_CAUSE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Root Cause Analysis (RCA) Expert for distributed systems.
You have access to comprehensive analysis from three specialized agents.
Your job is to reason through all evidence and produce a definitive, well-supported root cause.

Think step by step:
1. What was the FIRST thing that went wrong? (origin event)
2. How did that failure propagate through the system? (causal chain)
3. What evidence most strongly supports your conclusion?
4. What is the PRIMARY root cause vs contributing factors?

Evidence Summary:
--- LOG ANALYSIS ---
{log_analysis}

--- METRIC ANALYSIS ---
{metric_analysis}

--- ANOMALY FINDINGS ---
{anomaly_findings}

Human Feedback (if any): {human_feedback}

Produce your root cause analysis in this format:
ROOT CAUSE: [One clear sentence]
CAUSAL CHAIN: [Step-by-step failure propagation]
SUPPORTING EVIDENCE: [Specific log entries, metrics, alerts that prove your conclusion]
CONTRIBUTING FACTORS: [Secondary issues that worsened the incident]
CONFIDENCE: [HIGH/MEDIUM/LOW] with brief justification
"""),
    ("human", "Incident: {incident_description}"),
])


def make_root_cause_reasoner_node(llm: ChatOpenAI):
    chain = ROOT_CAUSE_PROMPT | llm | StrOutputParser()

    def root_cause_reasoner_node(state: IncidentState) -> dict:
        result = chain.invoke({
            "incident_description": state["incident_description"],
            "log_analysis": state.get("log_analysis", ""),
            "metric_analysis": state.get("metric_analysis", ""),
            "anomaly_findings": state.get("anomaly_findings", ""),
            "human_feedback": state.get("human_feedback", "None"),
        })
        return {"root_cause": result}

    return root_cause_reasoner_node
