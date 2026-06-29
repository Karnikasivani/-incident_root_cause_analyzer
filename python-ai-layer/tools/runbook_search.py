"""
LangChain Tool: runbook_search
RAG retrieval over runbooks and knowledge base for remediation guidance.
"""

import json
from langchain.tools import tool
from langchain_chroma import Chroma


def make_runbook_search_tool(vectorstore: Chroma):
    @tool
    def runbook_search(query: str, k: int = 3) -> str:
        """
        Search runbooks and knowledge base for remediation steps and known issue patterns.
        Use this AFTER identifying the root cause to find recommended actions.
        Args:
            query: Natural language description of the issue to find runbook guidance for.
            k: Number of runbook chunks to return (default 3).
        Returns:
            JSON string of relevant runbook sections with remediation steps.
        """
        results = vectorstore.similarity_search(
            query,
            k=k,
            filter={"source": "runbook"},
        )
        output = []
        for doc in results:
            output.append({
                "content": doc.page_content,
                "runbook_file": doc.metadata.get("runbook_file"),
            })
        return json.dumps(output, indent=2)

    return runbook_search
