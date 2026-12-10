import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .pipeline import RAGPipeline
from .retriever import MemoryStore, PostgresStore
from .provider import OpenAIProvider

load_dotenv(Path(__file__).parent / ".env")

provider = (
    OpenAIProvider()
    if os.getenv("OPENAI_API_KEY")
    else None
)

store = (
    PostgresStore(os.environ["DATABASE_URL"])
    if os.getenv("DATABASE_URL")
    else MemoryStore()
)

rag = RAGPipeline(store, provider)

ticket = {
    "title": "VPN connection issue",
    "description": (
        "VPN connects but private sites are unreachable. "
        "The profile still lists the previous gateway. VPN-201."
    ),
    "application": "VPN Client",
    "application_version": "5.2",
    "environment": "prod"
}

try:
    result = rag.analyze(
        ticket,
        {},
        datetime.now(timezone.utc)
    )

    print(json.dumps(result, indent=4))

finally:
    if hasattr(store, "close"):
        store.close()
