import streamlit as st

from rag_system.auth import (
    authenticate_user,
    create_user,
    initialize_database,
    save_feedback,
)
from rag_system.config import SQLITE_DATABASE_PATH
from rag_system.ingestion import load_documents, split_documents
from rag_system.retrieval import add_documents, answer_question

st.set_page_config(page_title="Assistente RAG", page_icon="📚", layout="wide")
initialize_database(SQLITE_DATABASE_PATH)


def show_authentication() -> None:
    st.title("📚 Assistente de documentos")
    st.write("Entre ou crie uma conta para consultar seus documentos.")
    login_tab, register_tab = st.tabs(["Entrar", "Criar conta"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Nome de usuário", key="login_username")
            password = st.text_input("Senha", type="password", key="login_password")
            submitted = st.form_submit_button("Entrar", type="primary")
        if submitted:
            user = authenticate_user(username, password, SQLITE_DATABASE_PATH)
            if user is None:
                st.error("Usuário ou senha inválidos.")
            else:
                st.session_state["user"] = user
                st.rerun()

    with register_tab:
        with st.form("register_form"):
            username = st.text_input("Nome de usuário", key="register_username")
            password = st.text_input("Senha (mínimo 8 caracteres)", type="password")
            confirm_password = st.text_input("Confirme a senha", type="password")
            submitted = st.form_submit_button("Criar conta", type="primary")
        if submitted:
            if password != confirm_password:
                st.error("As senhas não coincidem.")
            else:
                try:
                    user_id = create_user(username, password, SQLITE_DATABASE_PATH)
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["user"] = {
                        "id": user_id,
                        "username": username.strip(),
                    }
                    st.rerun()


def show_sources(documents: list) -> None:
    seen_sources = set()
    for document in documents:
        metadata = document.metadata
        source = metadata.get("source", "Documento")
        location = []
        if "page" in metadata:
            location.append(f"página {metadata['page']}")
        if "sheet" in metadata:
            location.append(f"planilha {metadata['sheet']}")
        if "linha" in metadata:
            location.append(f"linha {metadata['linha']}")
        label = f"{source} ({', '.join(location)})" if location else source
        if label not in seen_sources:
            st.markdown(f"- `{label}`")
            seen_sources.add(label)


def show_application() -> None:
    user = st.session_state["user"]
    with st.sidebar:
        st.header(f"Olá, {user['username']}")
        st.caption("Arquivos aceitos: PDF, CSV, XLSX e XLS.")
        uploads = st.file_uploader(
            "Adicionar documentos",
            type=["pdf", "csv", "xlsx", "xls"],
            accept_multiple_files=True,
        )
        if st.button("Processar documentos", type="primary", disabled=not uploads):
            all_chunks = []
            try:
                for uploaded_file in uploads:
                    loaded = load_documents(uploaded_file.name, uploaded_file.getvalue())
                    all_chunks.extend(split_documents(loaded))
            except ValueError as error:
                st.error(f"Não foi possível processar os documentos: {error}")
            else:
                add_documents(user["id"], all_chunks)
                st.success(f"{len(all_chunks)} fragmentos adicionados à sua coleção.")
        st.divider()
        if st.button("Sair"):
            del st.session_state["user"]
            st.rerun()

    st.title("Assistente de documentos")
    st.caption("Faça perguntas sobre os arquivos que você processou.")
    with st.form("question_form"):
        question = st.text_input("Sua pergunta", placeholder="O que dizem os documentos?")
        submitted = st.form_submit_button("Consultar", type="primary")

    if submitted:
        if not question.strip():
            st.warning("Digite uma pergunta.")
        else:
            with st.spinner("Buscando contexto e gerando resposta localmente..."):
                answer, sources = answer_question(user["id"], question.strip())
            st.session_state["last_result"] = {
                "question": question.strip(),
                "answer": answer,
                "sources": sources,
            }

    result = st.session_state.get("last_result")
    if result:
        st.subheader("Resposta")
        st.write(result["answer"])
        if result["sources"]:
            with st.expander("Fontes recuperadas"):
                show_sources(result["sources"])

        with st.form("feedback_form"):
            rating_label = st.radio(
                "Esta resposta foi útil?",
                ["Sim", "Não"],
                horizontal=True,
            )
            comment = st.text_input("Comentário opcional")
            submitted = st.form_submit_button("Enviar avaliação")
        if submitted:
            save_feedback(
                user["id"],
                result["question"],
                result["answer"],
                1 if rating_label == "Sim" else -1,
                comment,
                SQLITE_DATABASE_PATH,
            )
            st.success("Obrigado pela avaliação.")


if "user" not in st.session_state:
    show_authentication()
else:
    show_application()
