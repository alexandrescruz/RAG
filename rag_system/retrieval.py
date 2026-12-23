import hashlib

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings

from rag_system.config import (
    CHROMA_PERSIST_DIRECTORY,
    OLLAMA_BASE_URL,
    OLLAMA_CHAT_MODEL,
    OLLAMA_EMBEDDING_MODEL,
    RETRIEVAL_COUNT,
)


def _user_collection_name(user_id: int) -> str:
    digest = hashlib.sha256(str(user_id).encode("ascii")).hexdigest()[:20]
    return f"user_{digest}"


def get_vector_store(user_id: int) -> Chroma:
    CHROMA_PERSIST_DIRECTORY.mkdir(parents=True, exist_ok=True)
    embeddings = OllamaEmbeddings(
        model=OLLAMA_EMBEDDING_MODEL, base_url=OLLAMA_BASE_URL
    )
    return Chroma(
        collection_name=_user_collection_name(user_id),
        embedding_function=embeddings,
        persist_directory=str(CHROMA_PERSIST_DIRECTORY),
    )


def add_documents(user_id: int, documents: list[Document]) -> None:
    get_vector_store(user_id).add_documents(documents)


def answer_question(user_id: int, question: str) -> tuple[str, list[Document]]:
    retrieved_documents = get_vector_store(user_id).similarity_search(
        question, k=RETRIEVAL_COUNT
    )
    if not retrieved_documents:
        return (
            "Ainda não encontrei documentos indexados. Envie e processe arquivos "
            "pela barra lateral antes de fazer perguntas.",
            [],
        )

    context = "\n\n".join(
        f"[{index}] {document.page_content}"
        for index, document in enumerate(retrieved_documents, start=1)
    )
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Responda em português usando somente o contexto fornecido. "
                "Se o contexto não contiver a resposta, diga isso claramente. "
                "Não invente fatos.\n\nContexto:\n{context}",
            ),
            ("human", "{question}"),
        ]
    )
    model = ChatOllama(
        model=OLLAMA_CHAT_MODEL, base_url=OLLAMA_BASE_URL, temperature=0
    )
    response = (prompt | model).invoke({"context": context, "question": question})
    return str(response.content), retrieved_documents
