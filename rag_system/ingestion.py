from io import BytesIO
from pathlib import Path
from typing import Iterable
from zipfile import BadZipFile

import pandas as pd
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openpyxl.utils.exceptions import InvalidFileException
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from rag_system.config import CHUNK_OVERLAP, CHUNK_SIZE

SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".xlsx", ".xls"}


def load_documents(filename: str, content: bytes) -> list[Document]:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Formato não suportado: {extension or 'sem extensão'}.")
    if not content:
        raise ValueError(f"O arquivo {filename} está vazio.")

    try:
        if extension == ".pdf":
            reader = PdfReader(BytesIO(content))
            documents = [
                Document(
                    page_content=page.extract_text() or "",
                    metadata={"source": filename, "page": page_number},
                )
                for page_number, page in enumerate(reader.pages, start=1)
            ]
        elif extension == ".csv":
            frame = pd.read_csv(BytesIO(content)).fillna("")
            documents = _table_documents(frame, filename, "linha")
        else:
            sheets = pd.read_excel(BytesIO(content), sheet_name=None).items()
            documents = []
            for sheet_name, frame in sheets:
                documents.extend(
                    _table_documents(frame.fillna(""), filename, "linha", sheet_name)
                )
    except (
        BadZipFile,
        InvalidFileException,
        OSError,
        PdfReadError,
        UnicodeDecodeError,
        ValueError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as error:
        raise ValueError(f"Falha ao ler {filename}: {error}") from error

    documents = [document for document in documents if document.page_content.strip()]
    if not documents:
        raise ValueError(
            f"Nenhum texto foi extraído de {filename}. "
            "Verifique se o documento contém texto selecionável."
        )
    return documents


def _table_documents(
    frame: pd.DataFrame,
    filename: str,
    row_label: str,
    sheet_name: str | None = None,
) -> list[Document]:
    columns = [str(column) for column in frame.columns]
    documents = []
    for row_number, values in enumerate(frame.itertuples(index=False, name=None), start=1):
        body = "\n".join(
            f"{column}: {value}"
            for column, value in zip(columns, values)
            if str(value).strip()
        )
        if body.strip():
            metadata = {"source": filename, row_label: row_number}
            if sheet_name is not None:
                metadata["sheet"] = str(sheet_name)
            documents.append(Document(page_content=body, metadata=metadata))
    return documents


def split_documents(documents: Iterable[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True,
    )
    return splitter.split_documents(list(documents))
