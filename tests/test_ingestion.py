from io import BytesIO

import pandas as pd
import pytest

from rag_system.ingestion import load_documents, split_documents


def test_csv_is_converted_to_row_documents_and_chunks():
    content = b"topic,details\nRAG,semantic retrieval\nOllama,local models\n"

    documents = load_documents("notes.csv", content)
    chunks = split_documents(documents)

    assert len(documents) == 2
    assert documents[0].metadata == {"source": "notes.csv", "linha": 1}
    assert "topic: RAG" in documents[0].page_content
    assert len(chunks) == 2


def test_excel_preserves_sheet_name_as_source_metadata():
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame({"name": ["Ada"], "role": ["Engineer"]}).to_excel(
            writer, sheet_name="Team", index=False
        )

    documents = load_documents("team.xlsx", output.getvalue())

    assert len(documents) == 1
    assert documents[0].metadata == {
        "source": "team.xlsx",
        "linha": 1,
        "sheet": "Team",
    }


def test_unsupported_file_type_is_rejected():
    with pytest.raises(ValueError, match="Formato não suportado"):
        load_documents("notes.docx", b"data")
