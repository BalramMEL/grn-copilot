# GRN Copilot

An AI agent that reads pharma supplier invoices, matches each line to the product catalogue, flags discrepancies against the purchase order, and drafts a GRN (goods received note) for a person to approve.

Built with Python, FastAPI, LangGraph, Postgres + pgvector and React. All data is synthetic.

## Why

Distributors receive hundreds of supplier invoices a week. Each line has to be matched to a product, checked against the purchase order, and checked for near-expiry batches and wrong GST before stock is accepted. Suppliers print the same product many ways ("Zenova Paracetamol 650 Tab", "ZENOVA-PARACETAMOL 650 TAB 10S"), so this is slow, manual work.

## Status

| Week | Milestone | Done |
|---|---|---|
| 1 | Repo, FastAPI, Postgres, synthetic invoice generator, scoring harness, CI | ✅ |
| 2 | Python practice, load catalogue into Postgres | |
| 3 | LLM extraction with structured outputs (`app/extractor.py`) | |
| 4 | First eval run: field accuracy on 50 invoices | |
| 5–6 | Product matching (fuzzy + embeddings in pgvector) | |
| 7–8 | Discrepancy checks + LangGraph agent with human approval | |
| 9–10 | React review screen, streaming | |
| 11 | MCP server exposing the tools | |
| 12–13 | Evals gate CI, Langfuse tracing, cost and latency numbers | |
| 14–16 | Docker deploy, demo video, failure analysis | |

## Results

Filled in once extraction works: field accuracy, discrepancy precision and recall, cost and time per invoice, and known failure cases.

## Run it

```
uv sync
uv run python -m data.generate --count 50
uv run pytest -q
uv run uvicorn app.main:app --reload
docker compose up -d   # Postgres + pgvector, needed from week 2
```

Generated invoices land in `data/generated/`: PDFs, `catalog.json`, and `cases.json` (ground truth: true product per line and injected discrepancies).
