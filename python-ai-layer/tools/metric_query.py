"""
LangChain Tool: metric_query
Searches the ChromaDB vector store for relevant metric data points.
"""

import json
from langchain.tools import tool
from langchain_chroma import Chroma


def make_metric_query_tool(vectorstore: Chroma):
    @tool
    def metric_query(query: str, k: int = 5) -> str:
        """
        Query metric data for a service or time window. Use this to find CPU usage,
        memory, latency, error rates, connection counts, or any numeric telemetry
        relevant to diagnosing an incident.
        Args:
            query: Natural language description of the metric to search for.
            k: Number of results to return (default 5).
        Returns:
            JSON string of matching metric data points with values and timestamps.
        """
        results = vectorstore.similarity_search(
            query,
            k=k,
            filter={"source": "metrics"},
        )
        output = []
        for doc in results:
            output.append({
                "content": doc.page_content,
                "service": doc.metadata.get("service"),
                "metric": doc.metadata.get("metric"),
                "timestamp": doc.metadata.get("timestamp"),
            })
        return json.dumps(output, indent=2)

    return metric_query
