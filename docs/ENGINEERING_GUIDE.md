# Engineering deep dive — Intelligent Procurement Engine

## 1. Customer problem and boundaries

A buyer receives different quotations for the same purchase request. Comparing unit prices alone can omit shipping, taxes, requested quantities, product compatibility and delivery constraints. A procurement analyst needs a transparent comparison, not a chatbot that invents values. This MVP models a narrow case: exact SKUs, exact quantities, one currency, explicit shipping, tax on item subtotal, maximum delivery days. Real-world tax, discounts, partial fulfillment, pack sizes and contract terms require separately validated rules.

Success means the system can reproduce a comparison from its inputs, identify non-comparable offers, and trace values back to source text. It does not choose or place orders on behalf of a buyer. Buyer demand and willingness to pay are hypotheses, not yet customer-validated.

## 2. Data flow

```mermaid
flowchart TD
  A[Supplier documents] --> B[Bounded text ingestion]
  B --> C{Supported strict format?}
  C -->|Yes| D[Typed Quote and Evidence]
  C -->|No| E[Reject or request human normalization]
  E --> F[Optional LLM evidence suggestions]
  F --> G[Exact source line verification]
  G --> H[Human maps approved fields]
  H --> D
  I[Purchase request] --> J[Constraint validation]
  D --> J
  J --> K[Decimal arithmetic]
  K --> L[Eligible ranking and exception report]
  L --> M[Human decision outside MVP]
```

The central design decision: separate probabilistic language processing from deterministic commercial calculations. The model can propose evidence; code validates numeric syntax and comparisons. Exact-source verification checks that a line exists, not that the model assigned it to the correct field. Humans must review the interpretation. The strict parser is deliberately small and transparent: broad extraction coverage comes later, once a labeled evaluation set exists.

## 3. Walk through the core

`Evidence` is an immutable record holding source label, line number and original line. `Item` adds normalized SKU, quantity, unit price and evidence. `Quote` collects supplier metadata and items. A source label is not a cryptographic document identifier; add hashes and stable document IDs in a real system.

`read_source` limits file size, extracted text and PDF pages. It reads UTF-8 text and uses pypdf for text-based PDF extraction. PDF line order may not match visual layout, so do not claim page coordinates or table fidelity. Production ingestion requires parser isolation, scanned-document OCR, page/bounding-box evidence and malicious-file testing.

`parse_quote` separates metadata from CSV rows, rejects unsupported/duplicate fields, checks quantities and numbers, and creates typed domain records. `money` rejects negative, NaN, infinite and implausibly large values. Decimal avoids binary floating point representation issues for money; business-specific rounding still needs explicit policy. For this demo tax and total are quantized to two decimal places using Decimal's default half-even context. SKU normalization uppercases and trims identifiers but does not assume similar-looking parts are interchangeable.

`compare` compares required SKUs and exact quantities, currency and lead time. A quote may be arithmetically valid but commercially ineligible. Duplicate supplier names are blocked because this MVP has no unique quote ID. It ranks only eligible candidates by total, then lead time, then supplier name. This is deterministic and repeatable. A lower-ranked supplier may be preferable for quality or payment terms, which this model does not capture.

`llm_propose_lines` passes line-indexed text to a configurable completion function. It parses returned JSON, verifies line number and exact original text, and tags suggestions as human-review-required. It intentionally never builds a `Quote` from unchecked model output. The model receives untrusted text; prompt instructions help but do not guarantee injection resistance. There are no write tools or purchasing permissions.

`api.py` uses Pydantic bounds and FastAPI to expose health and comparison endpoints. It returns errors for invalid requests and records rejected individual quotes without making a malformed document silently disappear. The server is deliberately unauthenticated for localhost demos. Production requires identity, data isolation, rate limits and persistence.

## 4. Example computation

Meridian offers 100 bearings × ₹90 = ₹9,000 and 200 bolts × ₹6 = ₹1,200. Subtotal ₹10,200. Tax at 18% = ₹1,836; shipping ₹1,000; total ₹13,036. Apex totals ₹13,480, so Meridian is ₹444 cheaper in this specific synthetic comparison. Delayed Parts totals ₹10,384 but exceeds the 10-day constraint. It must not win. All values can be recomputed by a reviewer.

## 5. Threat model and failure modes

| Failure | Existing control | Remaining risk |
|---|---|---|
| Model invents source line | Exact original text check | A real line can still be misclassified |
| Invalid numeric input | Decimal validation | Business bounds and rounding may differ |
| Wrong SKU or quantity | Strict equality | Vendor SKU mapping and pack sizes unsupported |
| Foreign currency | Excluded from ranking | FX conversion not modeled |
| Late offer | Lead-time check | Calendar dates and shipment reliability not modeled |
| Duplicate supplier labels | Fail closed | Need quote IDs and revision history |
| Prompt injection | Untrusted-data instruction, no write tools | LLM may still emit misleading suggestions |
| Oversized file | Size and page bounds | Parser sandboxing and decompression limits needed |
| Private supplier data | Explicit external opt-in | User must approve data transfer and provider policy |

## 6. Evaluation design

The 13 passing tests establish narrow functional correctness of implemented paths. They do not establish extraction accuracy across vendors. Next, gather 30–50 synthetic or consented documents spanning layouts, scans, malformed prices, multiple pages and ambiguous products. Independently label each field and source span. Split by document layout/vendor, not by shuffled near-duplicate documents. Evaluate strict parser, model-assisted extraction and human-review workflow separately.

Track exact field accuracy by field, precision/recall on line items, numeric absolute errors, evidence span accuracy, unsupported-field abstention, valid-quote ranking accuracy, human review rate, time to completion and cost. Require zero critical unflagged amount errors on the test suite before any pilot; this is a release criterion, not a measured outcome. Use error analysis to decide where to improve. A strong benchmark can expose how often the system appropriately refuses to automate.

## 7. Roadmap and non-goals

- V0.2: independent gold dataset, document IDs, normalized units, configurable tax/discount treatment, extraction of text and tables with source page coordinates.
- V0.3: reviewer approval/rejection records in SQLite with original source references, unique quote IDs and immutable audit events.
- V0.4: authenticated API, UI, PDF/OCR worker isolation, async jobs, provider adapter validation and bounded retries.
- Pilot: one buyer, one document category, consented data, agreed error tolerance and reviewer responsibility. No automated purchase orders until separately authorized and validated.

## 8. Commercial experiment (not validated demand)

Offer: "Supplier quote comparison pilot". Target independent distributors, small manufacturers, procurement service firms, or software agencies supporting them. Ask whether quote comparisons are frequent, error-prone and manually entered. Offer a fixed scope: three vendors, one recurring quote format, one purchase request, reviewed comparison report. An introductory price hypothesis is ₹5,000–₹10,000, excluding model/hosting charges. Confirm buyer pain and data permissions before implementation. Don't promise savings without measuring the buyer's baseline and delivered results.

Discovery questions: What is the current workflow? How many quotes per week? Which fields determine eligibility? Which errors have consequences? Who reviews output? Can we use anonymized documents? What would make a pilot worth paying for? Time the manual baseline and the reviewed tool-assisted process.

## 9. Learn it instead of memorizing it

Before opening `engine.py`, write the expected total for all three fixture quotes, state the reason for each eligibility decision, and draw the domain model yourself. Then read the code and explain how it enforces each rule.

Independent exercises:
1. Add a test for tax_rate > 1 before reading the parser implementation.
2. Add a field for a fixed discount. Decide where it affects tax and document why; write tests first.
3. Replace supplier-name identity with quote IDs; design uniqueness and revision semantics.
4. Design a reviewer record with decision, reason, actor, timestamp and document hash. Keep it review-only.
5. Construct a malicious quote where a model identifies a correct line but wrong field. Explain why exact evidence alone does not prevent the error.

Interview questions: Why Decimal? What is a false positive in SKU matching? What is the difference between extraction and validation? How do you prevent model hallucinations from affecting a purchase? What counts as a gold label? Why split by layout/vendor? How do you test authorization when deploying to multiple tenants? What are the trade-offs between strict rejection and automation coverage? Which parts of the MVP are not production-ready?

Resume wording after you have run, reviewed and can defend the code: "Implemented a review-only supplier quotation comparison prototype using typed Python, deterministic monetary validation, evidence references and FastAPI; tested supported input and exception paths." Do not claim real client deployment or broad extraction accuracy.
