# Intelligent Procurement Engine

Evidence-first supplier quotation comparison with deterministic financial validation and optional LLM-assisted evidence discovery. A local, review-only MVP. No purchases, real suppliers, credentials, or customer deployments are included.

## Run on Windows / VS Code

Open this folder in VS Code. Use Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python engine.py examples/request.json examples/supplier_a.txt examples/supplier_b.txt examples/supplier_c.txt --output examples/report.json
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive API. Stop the server with Ctrl+C. If activation is blocked by PowerShell policy, use `.venv\Scripts\python.exe` directly instead of changing security settings.

## What it does

- Reads a documented text/CSV quote format; extracts text from text-based PDFs through an optional dependency.
- Tracks exact original line evidence for each supported field and line item.
- Uses Decimal for monetary calculations and compares exact SKU/quantity matches in a single currency.
- Excludes incomplete or late quotes rather than letting the cheapest incompatible offer win.
- Produces JSON with item amounts, tax, shipping, flags, evidence and candidate ranking.
- Optional model-assisted evidence discovery for unstructured documents, with an exact-source check and manual review required. No autonomous LLM extraction-to-purchase pipeline.

## Demo request

100 units of BEARING-6204 and 200 units of BOLT-M8, INR, maximum lead time 10 days. Synthetic data only.

| Supplier | Total (INR) | Lead time | Outcome |
|---|---:|---:|---|
| Apex Components | 13,480.00 | 7 days | Eligible |
| Meridian Supplies | 13,036.00 | 9 days | Candidate |
| Delayed Parts | 10,384.00 | 20 days | Excluded |

The cheapest offer is not always compliant. Meridian is the cheapest eligible quote. No procurement action is taken.

## Input format

```text
supplier: Example Supplier
currency: INR
shipping: 500
tax_rate: 0.18
lead_days: 7
sku,quantity,unit_price
BEARING-6204,100,100
BOLT-M8,200,5
```

All five metadata fields are mandatory. Decimal tax rates, exact quantities, unique item SKUs, positive quantities. Quotes with missing/invalid fields are rejected and shown in the report. Tax is computed on line subtotal, not on shipping. All figures are illustrative, not tax guidance. PDF text must conform to this format for automatic ranking. No OCR or universal PDF layout support.

## Optional AI mode

Configure `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` as environment variables. The endpoint must support OpenAI-compatible chat completions. Only use synthetic or explicitly authorized source text; a remote model receives that text. Your ChatGPT Plus subscription does not pay for external API calls.

```powershell
python extract.py examples/supplier_a.txt --allow-external
```

This returns candidate source lines, not approved normalized values. A person maps the evidence into the strict quote format before comparison. No paid API calls were made during development. The adapter has not been live-tested.

## Files

- `engine.py`: immutable domain models, strict ingestion, optional extraction assist, financial comparison, CLI.
- `extract.py`: explicit external-model opt-in.
- `api.py`: validated FastAPI request/response boundary.
- `examples/`: synthetic fixtures, actual generated JSON and test output.
- `tests/`: offline tests of core rules and API.
- `docs/ENGINEERING_GUIDE.md`: architecture, threat model, evaluation plan, commercial offer and learning exercises.
- `AGENTS.md`: Codex rules for understanding and improving the code.

## Evidence and limitations

13 offline tests passed in the authoring environment. They cover the supported fixture format and selected negative cases, not broad document extraction accuracy. PDF extraction, live LLM compatibility, Docker image build and GitHub Actions execution were not independently verified. No OCR, authentication, persistent approval workflow, FX conversion, fuzzy product matching, ERP integration, real data or live deployment. The API is a local demo; do not expose it publicly as-is.
