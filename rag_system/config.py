import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2")
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
CHROMA_PERSIST_DIRECTORY = Path(os.getenv("CHROMA_PERSIST_DIRECTORY", "data/chroma"))
SQLITE_DATABASE_PATH = Path(os.getenv("SQLITE_DATABASE_PATH", "data/rag_app.db"))
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
RETRIEVAL_COUNT = 5
