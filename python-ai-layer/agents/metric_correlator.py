"""
Agent 2: Metric Correlator
Queries metrics to find anomalies, spikes, and correlations with the incident timeline.
"""

from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate

from agents.state import IncidentState


METRIC_CORRELATOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Metric Correlation Agent specializing in time-series analysis.
Your job is to query metrics data to identify anomalies, performance degradation,
and correlate metric spikes with the incident timeline from log analysis.

Use the metric_query tool to retrieve relevant metrics. Look for:
- Latency spikes
- Error rate increases
- Resource saturation (CPU, memory, connections)
- Throughput drops

Log Analysis Context (from previous agent):
{log_analysis}

Output a structured analysis covering:
1. Key metrics that deviated from baseline
2. Timeline of metric anomalies
3. Correlation between metric spikes and log errors
4. Services showing most severe metric degradation
"""),
    ("human", "Incident: {incident_description}"),
    ("placeholder", "{agent_scratchpad}"),
])


def make_metric_correlator_node(llm: ChatOpenAI, tools: list):
    metric_tools = [t for t in tools if t.name == "metric_query"]
    agent = create_tool_calling_agent(llm, metric_tools, METRIC_CORRELATOR_PROMPT)
    executor = AgentExecutor(agent=agent, tools=metric_tools, verbose=True)

    def metric_correlator_node(state: IncidentState) -> dict:
        result = executor.invoke({
            "incident_description": state["incident_description"],
            "log_analysis": state.get("log_analysis", "Not yet available"),
        })
        return {"metric_analysis": result["output"]}

    return metric_correlator_node
