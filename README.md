# InsureX Sales-Agent RAG Assistant

Take-home assessment implementation for the InsureX Junior AI Data Science position.

The project implements a local insurance-product assistant that:

- retrieves grounded answers from five public product brochures;
- cites the supporting brochure and page number;
- refuses unsupported questions instead of fabricating answers;
- detects product interest;
- collects structured customer-lead information;
- requests explicit confirmation before saving personal information;
- stores validated leads in SQLite;
- separates conversation state by LangGraph `thread_id`;
- exposes lead persistence through an MCP-compatible Streamable HTTP server.

## Assumption About the Product PDFs

The assessment brief requested five PDF knowledge-base files without specifying the exact documents. Five publicly accessible brochures were selected from the official InsureX / former SCB Protect CDN to provide representative product coverage:

1. คุ้มมั่งมี 18/9
2. คุ้มบำนาญ 85/55
3. คุ้มรักษาเหมาจ่าย เอ็กซ์ตร้า ฟอร์คิดส์
4. แบบตลอดชีพ 99/99
5. คุ้มชีวา

The direct URLs and SHA-256 hashes are recorded in:

```text
data/brochures/brochure_manifest_downloaded.json
```

## Architecture

```text
Product brochures
    ↓
PDF rendering
    ↓
Typhoon OCR 1.5
    ↓
Metadata-aware chunking
    ↓
bge-m3 multilingual embeddings
    ↓
ChromaDB
    ↓
Vector retrieval + deterministic metadata reranking
    ↓
LangGraph evidence grader
    ├── sufficient evidence → grounded answer + verified citations
    └── insufficient evidence → safe fallback

Customer expresses product interest
    ↓
Lead-intent detection
    ↓
Hybrid deterministic + structured-LLM extraction
    ↓
Missing-field loop
    ↓
Explicit confirmation
    ↓
Pydantic validation
    ↓
SQLite persistence
    ↓
MCP-compatible save-lead tool
```

## Why OCR Was Used

One brochure was image-only and produced no text through ordinary PDF extraction. Several other brochures contained corrupted Thai font glyphs.

The ingestion notebook therefore renders each page and applies Typhoon OCR 1.5 before embedding. This produces a cleaner Thai knowledge base and makes the ingestion method consistent across all five documents.

## Validated Results

- Five brochures indexed
- Ten PDF pages processed
- 160 OCR-based retrieval chunks
- Retrieval smoke tests: 100% Top-1, Top-3, and Top-5 accuracy
- Core RAG tests: 5/5 passed
- Out-of-scope vehicle-insurance query: safely rejected
- Unsupported employee-discount query: safely rejected
- Interleaved two-user lead-collection demo: passed
- Thread-separated checkpoint restoration: passed
- Strict checkpoint serialization: plain dictionaries only

## Local Models

```text
bge-m3
scb10x/typhoon-ocr1.5-3b
scb10x/typhoon2.5-qwen3-30b-a3b:latest
```

## Setup

Create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Pull the local Ollama models:

```bash
ollama pull bge-m3
ollama pull scb10x/typhoon-ocr1.5-3b
ollama pull scb10x/typhoon2.5-qwen3-30b-a3b
```

Start Ollama before running the notebooks.

## Notebook Order

Run:

```text
notebooks/01_build_knowledge_base.ipynb
notebooks/02_core_langgraph_rag.ipynb
```

The first notebook downloads the brochures, performs OCR, builds ChromaDB, and validates retrieval.

The second notebook builds and validates:

- the core LangGraph RAG workflow;
- evidence grading and safe fallback;
- structured lead collection;
- SQLite persistence;
- thread-separated session memory;
- strict JSON-safe checkpoint persistence;
- MCP server source generation.

## Run the MCP Server

```bash
python src/mcp_server.py
```

The Streamable HTTP endpoint is:

```text
http://localhost:8000/mcp
```

## Verify the MCP Server Programmatically

With the server running:

```bash
python scripts/verify_mcp_server.py
```

## Verify with MCP Inspector

Start the server:

```bash
python src/mcp_server.py
```

In another terminal:

```bash
npx -y @modelcontextprotocol/inspector@latest
```

In the Inspector UI:

```text
Transport Type: Streamable HTTP
URL: http://localhost:8000/mcp
```

Then list and test:

```text
save_insurance_lead
list_insurance_leads
```

## Project Structure

```text
.
├── data/
│   ├── brochures/
│   └── ocr_markdown/
├── logs/
├── notebooks/
│   ├── 01_build_knowledge_base.ipynb
│   ├── 02_core_langgraph_rag.ipynb
│   └── 03_package_and_verify.ipynb
├── scripts/
│   └── verify_mcp_server.py
├── src/
│   ├── lead_db.py
│   └── mcp_server.py
├── .env.example
├── .gitignore
├── mcp.inspector.json
├── README.md
└── requirements.txt
```

## Security and Data-Integrity Notes

- Lead information is saved only after explicit customer confirmation.
- Phone numbers are normalized and validated.
- SQLite constraints prevent invalid negative income.
- Leads are scoped by conversation `thread_id`.
- LangGraph checkpoints persist only plain dictionaries and supported message types.
- Strict MessagePack mode is enabled for checkpoint deserialization.
- Demo SQLite is appropriate for this assessment; production deployment should use an access-controlled managed database.

## Limitations

- OCR output should be reviewed when brochures change.
- Public product brochures may be updated over time.
- The demo uses local Ollama models and SQLite for reproducibility.
- The project focuses on a verifiable prototype rather than a production UI.
