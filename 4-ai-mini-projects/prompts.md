# Prompts used (Product Catalogue Description Writer)

Model: `openai/gpt-oss-20b` via the Groq API. One call per product. Only that product's
non-missing attributes are sent, never the whole CSV. Placeholders in `{braces}` are filled by Python.

## v1 (original - this is what `app.py` ships with)

### SYSTEM_PROMPT
```
You are an e-commerce copywriter for an online store. You write catalogue text using ONLY the product attributes you are given. You never invent facts. You reply with strict raw JSON only.
```

### TONE_PREMIUM
```
Premium: refined, elegant and confident. Use polished, precise wording. No slang, no exclamation marks, no emojis. Do not add any claim that is not in the attributes.
```

### TONE_FRIENDLY
```
Friendly: warm, simple and conversational, as if talking to a customer. Short easy sentences, no slang, no emojis. Do not add any claim that is not in the attributes.
```

### GENERATE_PROMPT
```
Write catalogue content for ONE product using ONLY the attributes below.

TONE:
{tone_instructions}

PRODUCT ATTRIBUTES (JSON):
{attributes_json}

{missing_note}
RULES:
- title: at most 70 characters. Include the brand and category when they are given.
- description: one paragraph, 60 to 90 words.
- Use only facts from the attributes. Do not add any material, colour, size, number, use, certification or benefit that is not listed.
- No unverifiable claims such as "best in India", "No.1", "clinically proven" or "guaranteed".
- keywords: exactly 5 short search keywords built from the attributes.
- Return ONLY raw JSON, no code fences, no extra text, in exactly this format:
{"product_id": "...", "title": "...", "description": "...", "keywords": ["k1", "k2", "k3", "k4", "k5"]}
```

`{missing_note}` is empty, or: `NOTE: these attributes are missing: <fields>. Do not invent them and do not mention that they are missing.`

### RETRY_PROMPT (used once, only if a Python check fails)
```
Your previous answer for this product had problems.

PROBLEMS TO FIX:
{problems}

PREVIOUS ANSWER:
{previous}

TONE:
{tone_instructions}

PRODUCT ATTRIBUTES (JSON):
{attributes_json}

Rewrite it and fix every problem. Remove any word, number or claim that is not in the attributes.
Title: at most 70 characters. Description: 60 to 90 words. Keywords: exactly 5.
Return ONLY raw JSON, no code fences, in exactly this format:
{"product_id": "...", "title": "...", "description": "...", "keywords": ["k1", "k2", "k3", "k4", "k5"]}
```

## v2 (the ONE prompt change - fill in after your baseline test run)

Do not edit `app.py` until you have run and recorded all 10 tests with v1. Then make this single change, re-run the same tests, and report the result honestly in `test-log.md`.

Suggested change (pick the one that fixes your most common failure, and write it here):

- Replace this rule in GENERATE_PROMPT:
  `- description: one paragraph, 60 to 90 words.`
  with:
  `- description: one paragraph of 70 to 80 words. Count the words before answering.`

Reason: _write why, e.g. "v1 often gave 50-58 word descriptions"_
