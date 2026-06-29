"""
LangChain Tool: log_search
Searches the ChromaDB vector store for relevant log entries.
"""

import json
from langchain.tools import tool
from langchain_chroma import Chroma


def make_log_search_tool(vectorstore: Chroma):
    @tool
    def log_search(query: str, k: int = 5) -> str:
        """
        Search log entries for a given query. Use this to find error messages,
        service failures, stack traces, or any log events relevant to an incident.
        Args:
            query: Natural language description of what to search for in logs.
            k: Number of results to return (default 5).
        Returns:
            JSON string of matching log entries with metadata.
        """
        results = vectorstore.similarity_search(
            query,
            k=k,
            filter={"source": "logs"},
        )
        output = []
        for doc in results:
            output.append({
                "content": doc.page_content,
                "service": doc.metadata.get("service"),
                "level": doc.metadata.get("level"),
                "timestamp": doc.metadata.get("timestamp"),
                "error_code": doc.metadata.get("error_code"),
                "trace_id": doc.metadata.get("trace_id"),
            })
        return json.dumps(output, indent=2)

    return log_search
