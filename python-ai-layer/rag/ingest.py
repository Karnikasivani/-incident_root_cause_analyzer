"""
Module 1: Data Ingestion Pipeline
Loads synthetic logs, metrics, alerts, and runbooks into ChromaDB vector store.
"""

import json
import os
from pathlib import Path

from langchain.schema import Document
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

DATA_DIR = Path(__file__).parent.parent.parent / "data"
CHROMA_PERSIST_DIR = Path(__file__).parent / "chroma_db"


def load_logs() -> list[Document]:
    logs_path = DATA_DIR / "synthetic" / "logs.json"
    with open(logs_path) as f:
        logs = json.load(f)
    docs = []
    for log in logs:
        content = (
            f"[{log['timestamp']}] [{log['level']}] service={log['service']} "
            f"host={log['host']} error_code={log.get('error_code', 'N/A')} "
            f"message={log['message']}"
        )
        docs.append(Document(
            page_content=content,
            metadata={
                "source": "logs",
                "service": log["service"],
                "level": log["level"],
                "timestamp": log["timestamp"],
                "trace_id": log.get("trace_id", ""),
                "error_code": log.get("error_code", ""),
            }
        ))
    return docs


def load_metrics() -> list[Document]:
    metrics_path = DATA_DIR / "synthetic" / "metrics.json"
    with open(metrics_path) as f:
        metrics = json.load(f)
    docs = []
    for m in metrics:
        content = (
            f"[{m['timestamp']}] METRIC service={m['service']} host={m['host']} "
            f"{m['metric']}={m['value']}{m['unit']}"
        )
        docs.append(Document(
            page_content=content,
            metadata={
                "source": "metrics",
                "service": m["service"],
                "metric": m["metric"],
                "timestamp": m["timestamp"],
            }
        ))
    return docs


def load_alerts() -> list[Document]:
    alerts_path = DATA_DIR / "synthetic" / "alerts.json"
    with open(alerts_path) as f:
        alerts = json.load(f)
    docs = []
    for a in alerts:
        content = (
            f"[{a['timestamp']}] ALERT [{a['severity']}] alert_id={a['alert_id']} "
            f"service={a['service']} title={a['title']} description={a['description']}"
        )
        docs.append(Document(
            page_content=content,
            metadata={
                "source": "alerts",
                "alert_id": a["alert_id"],
                "service": a["service"],
                "severity": a["severity"],
                "timestamp": a["timestamp"],
            }
        ))
    return docs


def load_runbooks() -> list[Document]:
    runbooks_dir = DATA_DIR / "runbooks"
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = []
    for rb_file in runbooks_dir.glob("*.md"):
        loader = TextLoader(str(rb_file))
        raw = loader.load()
        chunks = splitter.split_documents(raw)
        for chunk in chunks:
            chunk.metadata["source"] = "runbook"
            chunk.metadata["runbook_file"] = rb_file.name
        docs.extend(chunks)
    return docs


def build_vector_store(embeddings) -> Chroma:
    all_docs = load_logs() + load_metrics() + load_alerts() + load_runbooks()
    print(f"Ingesting {len(all_docs)} documents into ChromaDB...")
    vectorstore = Chroma.from_documents(
        documents=all_docs,
        embedding=embeddings,
        persist_directory=str(CHROMA_PERSIST_DIR),
        collection_name="incident_data",
    )
    print(f"ChromaDB populated at {CHROMA_PERSIST_DIR}")
    return vectorstore


def get_vector_store(embeddings) -> Chroma:
    if CHROMA_PERSIST_DIR.exists():
        return Chroma(
            persist_directory=str(CHROMA_PERSIST_DIR),
            embedding_function=embeddings,
            collection_name="incident_data",
        )
    return build_vector_store(embeddings)


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vs = build_vector_store(embeddings)
    results = vs.similarity_search("database connection pool exhausted", k=3)
    for r in results:
        print(r.page_content[:120])
