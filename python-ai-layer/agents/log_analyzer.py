"""
Agent 1: Log Analyzer
Searches logs for errors, patterns, and service failures relevant to the incident.
"""

from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate

from agents.state import IncidentState


LOG_ANALYZER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Log Analysis Agent specializing in distributed systems incidents.
Your job is to search and analyze log entries to identify error patterns, failure sequences,
and cascading failures across services.

Use the log_search tool to find relevant log entries. Search multiple times with different
queries to get a complete picture (e.g., search by error codes, service names, symptoms).

Output a structured analysis covering:
1. Error timeline (chronological sequence of errors)
2. Services affected and their error codes
3. Error propagation pattern (which service failed first)
4. Key log evidence supporting your findings
"""),
    ("human", "Incident: {incident_description}"),
    ("placeholder", "{agent_scratchpad}"),
])


def make_log_analyzer_node(llm: ChatOpenAI, tools: list):
    log_tools = [t for t in tools if t.name == "log_search"]
    agent = create_tool_calling_agent(llm, log_tools, LOG_ANALYZER_PROMPT)
    executor = AgentExecutor(agent=agent, tools=log_tools, verbose=True)

    def log_analyzer_node(state: IncidentState) -> dict:
        result = executor.invoke({
            "incident_description": state["incident_description"],
        })
        return {"log_analysis": result["output"]}

    return log_analyzer_node
