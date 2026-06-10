# InsureX RAG Assistant — Validation Summary

Generated: 2026-06-10T07:37:06.266565+00:00

## Knowledge Base

- Official public product brochures selected: 5
- PDF pages processed: 10
- OCR extraction method: Typhoon OCR 1.5
- OCR chunks indexed in ChromaDB: 160
- Embedding model: bge-m3
- Generation model: scb10x/typhoon2.5-qwen3-30b-a3b:latest

## Retrieval Validation

- Top-1 accuracy: 100%
- Top-3 accuracy: 100%
- Top-5 accuracy: 100%

## Core LangGraph RAG Validation

- In-scope grounded-answer tests: PASS
- Out-of-scope vehicle-insurance fallback: PASS
- Unsupported employee-discount fallback: PASS
- Deterministic source citations: PASS

## Lead Collection

- Intent detection: PASS
- Hybrid structured field extraction: PASS
- Missing-field follow-up loop: PASS
- Explicit confirmation before persistence: PASS
- Pydantic validation: PASS
- SQLite lead persistence: PASS
- Interleaved two-user session separation: PASS

## LangGraph Persistence

- Thread-separated state restoration: PASS
- JSON-safe persisted retrieval records: PASS
- Persisted ranked-result type: dict
- Strict-mode checkpoint deserialization: PASS

## MCP

- MCP-compatible Streamable HTTP server: PASS
- Tool discovery: PASS
- save_insurance_lead: PASS
- list_insurance_leads: PASS
