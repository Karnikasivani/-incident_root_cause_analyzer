"""
LangChain Tool: alert_lookup
Searches the ChromaDB vector store for fired alerts during an incident.
"""

import json
from langchain.tools import tool
from langchain_chroma import Chroma


def make_alert_lookup_tool(vectorstore: Chroma):
    @tool
    def alert_lookup(query: str, k: int = 5) -> str:
        """
        Look up alerts that fired during an incident. Use this to find CRITICAL or HIGH
        severity alerts, their descriptions, and which services were affected.
        Args:
            query: Natural language description of alerts to search for.
            k: Number of results to return (default 5).
        Returns:
            JSON string of matching alerts with severity, service, and description.
        """
        results = vectorstore.similarity_search(
            query,
            k=k,
            filter={"source": "alerts"},
        )
        output = []
        for doc in results:
            output.append({
                "content": doc.page_content,
                "alert_id": doc.metadata.get("alert_id"),
                "service": doc.metadata.get("service"),
                "severity": doc.metadata.get("severity"),
                "timestamp": doc.metadata.get("timestamp"),
            })
        return json.dumps(output, indent=2)

    return alert_lookup
