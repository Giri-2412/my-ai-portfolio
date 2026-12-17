# Product Catalogue Description Writer

Streamlit app that turns product attribute rows into publish-ready titles, descriptions and search keywords in a fixed brand tone (Premium or Friendly).

## Problem and Dataset Source
Store owners need consistent, accurate product text. They upload `products.csv` (product_id, category, brand, material, color, size, price in INR, features separated by semicolons).
Dataset: 80 synthetic rows created by `generate_data.py` (no real or confidential data). TODO: add a line if you use a public dataset.

## AI Workflow and Prompts
1. Upload CSV (or tick "Use sample data") and validate columns, IDs and prices (pandas).
2. Flag products with missing key attributes (pandas) before generation.
3. Pick a tone and products. One Groq call per product, sending only that product's non-missing attributes.
4. Parse the strict JSON reply, then Python checks: title <= 70 chars, description 60-90 words, 5 keywords, attribute words/numbers not in the row, banned claims. One retry on failure, otherwise "Needs review".
5. Before/after table, per-product view and bulk CSV download.

All prompts are constants at the top of `app.py` and copied in `prompts/prompts.md`.

## Model Used
`openai/gpt-oss-20b` via the Groq API.

## Test Results
See `test-log.md` (10 tests: pass / fail). TODO: paste the summary here, e.g. "8 of 10 passed".

## Improvement and Re-test
TODO: describe the ONE prompt change, the re-test and whether it helped (honest numbers). Details in `test-log.md`.

## Responsible AI Checks
- Descriptions may use only attributes from the row; Python scans for foreign attribute words and numbers.
- Unverifiable claims ("best in India", "clinically proven", ...) are detected and flagged.
- All counts, averages and filters come from pandas, not the LLM.
- 10 descriptions reviewed by hand (see `test-log.md`).
- Synthetic data only. API key is never committed.

## Live App Link
TODO: Streamlit Community Cloud URL. Add `GROQ_API_KEY` under the app's Settings > Secrets.
