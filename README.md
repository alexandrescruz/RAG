# Assistente de documentos com RAG

Sistema local de consulta inteligente a documentos. A aplicação extrai texto de arquivos PDF, CSV e Excel, divide o conteúdo em fragmentos, cria embeddings e recupera trechos relevantes para que um modelo de linguagem local gere respostas contextualizadas.

**Stack:** Python, LangChain, Ollama, ChromaDB, Streamlit e SQLite.

## Funcionalidades

- Cadastro, login e validação de senha; as senhas são armazenadas com hash PBKDF2 e salt individual.
- Ingestão de arquivos PDF, CSV, XLSX e XLS.
- Extração de texto por página de PDF e conversão de linhas/planilhas em documentos pesquisáveis.
- Divisão de texto em fragmentos com sobreposição antes da indexação.
- Geração de embeddings e busca semântica persistente com ChromaDB.
- Geração de respostas com Ollama, sem depender de uma API de LLM na nuvem.
- Coleção vetorial separada para cada usuário autenticado.
- Exibição das fontes recuperadas, incluindo página, linha ou planilha quando disponível.
- Armazenamento de avaliações positivas/negativas e comentários no SQLite.

## Como funciona

1. O usuário cria uma conta ou entra na aplicação.
2. Os arquivos enviados pela interface são lidos em memória. Os loaders extraem texto de cada página de PDF ou transformam linhas de CSV/Excel em documentos com metadados.
3. O texto é dividido em fragmentos de até 1.000 caracteres, com sobreposição de 150 caracteres.
4. Ollama gera embeddings, que são salvos na coleção Chroma do usuário.
5. Uma pergunta recupera os cinco fragmentos semanticamente mais próximos. O modelo local recebe a pergunta e o contexto, e deve responder em português sem inventar informações ausentes.
6. A aplicação mostra a resposta e as fontes recuperadas. O usuário pode avaliar a resposta; a avaliação é gravada no SQLite.

## Estrutura do projeto

```text
.
├── app.py                    # Interface Streamlit e fluxo de telas
├── rag_system/
│   ├── auth.py               # Cadastro, autenticação e avaliações SQLite
│   ├── config.py             # Configurações por variáveis de ambiente
│   ├── ingestion.py          # Leitura e fragmentação de documentos
│   └── retrieval.py          # Embeddings, Chroma e geração de respostas
├── tests/
│   ├── test_auth.py
│   └── test_ingestion.py
├── .env.example              # Exemplo de configuração local
├── requirements.txt
└── requirements-dev.txt
```

## Requisitos

- Python 3.10 ou superior.
- [Ollama](https://ollama.com/) instalado e em execução.
- Um modelo de chat e um modelo de embeddings disponíveis no Ollama.

Os nomes padrão são `llama3.2` e `nomic-embed-text`. Baixe-os antes de iniciar:

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
ollama list
```

## Instalação e execução

### Linux ou macOS

```bash
git clone https://github.com/alexandrescruz/RAG.git
cd RAG
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

### Windows (PowerShell)

```powershell
git clone https://github.com/alexandrescruz/RAG.git
cd RAG
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

O Streamlit exibirá o endereço local da aplicação (normalmente `http://localhost:8501`). Crie uma conta, envie documentos pela barra lateral e use o campo principal para fazer perguntas.

## Configuração

A aplicação lê configurações do ambiente ou de um arquivo `.env` na raiz do projeto:

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Endereço do servidor Ollama |
| `OLLAMA_CHAT_MODEL` | `llama3.2` | Modelo local usado para gerar respostas |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Modelo local usado para gerar embeddings |
| `CHROMA_PERSIST_DIRECTORY` | `data/chroma` | Diretório persistente do ChromaDB |
| `SQLITE_DATABASE_PATH` | `data/rag_app.db` | Arquivo do banco SQLite |

O arquivo `.env` e o diretório `data/` estão no `.gitignore`. Não publique credenciais ou dados de usuários no repositório.

**Importante:** mantenha o mesmo modelo de embeddings para uma coleção já indexada. Se mudar o modelo, faça backup e, com a aplicação parada, recrie o armazenamento Chroma e indexe os documentos novamente. O sistema não migra embeddings entre modelos.

## Formatos e limitações de ingestão

- **PDF:** extrai texto selecionável e mantém o número da página nos metadados. PDF digitalizado como imagem precisa de OCR, que não está incluído.
- **CSV:** cada linha preenchida vira um documento; os nomes das colunas são preservados no texto.
- **Excel:** cada linha preenchida das planilhas vira um documento; o nome da planilha é preservado. Arquivos `.xls` dependem do pacote `xlrd`, instalado pelas dependências do projeto.
- O tamanho do fragmento e a sobreposição são definidos em `rag_system/config.py`.
- Os arquivos originais não são armazenados em disco pela aplicação; o conteúdo enviado é processado em memória e os fragmentos/embeddings ficam no ChromaDB.

## Avaliações

Após cada resposta, a interface permite registrar uma avaliação positiva ou negativa e um comentário opcional. O registro inclui a pergunta e a resposta e é salvo no SQLite. Atualmente, as avaliações são armazenadas para análise posterior; não há painel de métricas ou ajuste automático do modelo.

## Testes

Instale as dependências de desenvolvimento e execute a suíte:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Os testes cobrem cadastro e autenticação, unicidade de usuário, persistência de feedback e ingestão de CSV/Excel. Não exigem um servidor Ollama.

## Solução de problemas

- **Ollama não conecta:** confirme que o serviço está ativo, que `OLLAMA_BASE_URL` aponta para o endereço correto e que é possível executar `ollama list`.
- **Modelo não encontrado:** baixe os modelos definidos em `OLLAMA_CHAT_MODEL` e `OLLAMA_EMBEDDING_MODEL`, ou ajuste essas variáveis no `.env`.
- **Falha na leitura do Excel:** confirme que o arquivo é válido e que as dependências foram instaladas com `pip install -r requirements.txt`.
- **Resposta sem contexto suficiente:** verifique se os documentos foram processados; tente uma pergunta mais específica e confirme se o texto está presente no arquivo.
- **Mudança de modelo de embeddings:** não reutilize uma coleção criada com outro modelo; faça backup, recrie os dados vetoriais e reindexe.

## Segurança e escopo

Este projeto é uma base de portfólio para execução local, não uma implantação pronta para produção. O hash de senha não substitui controles de produção como limitação de tentativas, recuperação de senha, políticas administrativas e proteção do host. Proteja o arquivo SQLite, o diretório `data/` e o arquivo `.env`.

Por padrão, chamadas de inferência são direcionadas ao Ollama local. Se `OLLAMA_BASE_URL` for configurado para um servidor remoto, perguntas e fragmentos recuperados serão enviados a esse servidor. As coleções do Chroma são separadas por usuário dentro da aplicação, mas qualquer pessoa com acesso aos arquivos locais de persistência pode acessá-los.
