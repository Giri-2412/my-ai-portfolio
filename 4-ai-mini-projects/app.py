"""Product Catalogue Description Writer - Streamlit + Pandas + Groq API."""
import json
import os
import re

import groq
import pandas as pd
import streamlit as st
from groq import Groq

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
MODEL = "openai/gpt-oss-20b"
SAMPLE_PATH = "data/products.csv"
REQUIRED_COLS = ["product_id", "category", "brand", "material", "color", "size", "price", "features"]
KEY_ATTRS = REQUIRED_COLS[1:]  # every column except product_id
TITLE_MAX = 70
DESC_MIN, DESC_MAX = 60, 90
KEYWORD_COUNT = 5
MAX_ATTEMPTS = 2  # first try + ONE retry
DEFAULT_BATCH = 10  # default number of products to generate (saves API calls)

# Phrases that are unverifiable claims (checked in Python, lowercase)
BANNED_CLAIMS = [
    "best in india", "best in the world", "number one", "no.1", "no. 1", "#1",
    "clinically proven", "scientifically proven", "guaranteed", "100%",
    "certified", "award-winning", "award winning", "lifetime warranty",
    "bestseller", "best-seller", "best selling", "best-selling", "market leader",
]

# Generic words ignored when building the brand/material/colour word list
STOPWORDS = {"and", "the", "with", "for", "pvt", "ltd", "limited", "private", "co", "inc", "company"}

# Commonly invented attribute words; flagged if used but not present in the row
EXTRA_RISKY_WORDS = {
    "leather", "silk", "wool", "velvet", "titanium", "waterproof", "wireless",
    "organic", "vegan", "handmade", "imported", "genuine", "hypoallergenic",
}

# ----------------------------------------------------------------------------
# Prompts (all prompts live here; copies are in prompts/prompts.md)
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are an e-commerce copywriter for an online store. You write catalogue text "
    "using ONLY the product attributes you are given. You never invent facts. "
    "You reply with strict raw JSON only."
)

TONE_PREMIUM = (
    "Premium: refined, elegant and confident. Use polished, precise wording. "
    "No slang, no exclamation marks, no emojis. Do not add any claim that is not in the attributes."
)

TONE_FRIENDLY = (
    "Friendly: warm, simple and conversational, as if talking to a customer. "
    "Short easy sentences, no slang, no emojis. Do not add any claim that is not in the attributes."
)

GENERATE_PROMPT = """Write catalogue content for ONE product using ONLY the attributes below.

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
{"product_id": "...", "title": "...", "description": "...", "keywords": ["k1", "k2", "k3", "k4", "k5"]}"""

RETRY_PROMPT = """Your previous answer for this product had problems.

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
{"product_id": "...", "title": "...", "description": "...", "keywords": ["k1", "k2", "k3", "k4", "k5"]}"""


# ----------------------------------------------------------------------------
# API key
# ----------------------------------------------------------------------------
def load_env_file(path=".env"):
    """Tiny .env reader (no python-dotenv needed)."""
    values = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return values


def get_api_key():
    """st.secrets first, then .env, then environment variable. Never hardcoded."""
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY")  # raises if no secrets file exists
    except Exception:
        key = None
    if not key:
        key = load_env_file().get("GROQ_API_KEY")
    if not key:
        key = os.getenv("GROQ_API_KEY")
    if not key or str(key).startswith("your_groq_api_key"):
        return None
    return str(key)


# ----------------------------------------------------------------------------
# Data loading and quality checks (all pandas)
# ----------------------------------------------------------------------------
def read_csv_safely(source):
    """Return (dataframe, error_message). Exactly one of them is None."""
    try:
        df = pd.read_csv(source, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        return None, "The file is empty."
    except Exception as e:  # unreadable / wrong encoding / not a CSV
        return None, f"Could not read the file as CSV: {e}"
    df.columns = [c.strip() for c in df.columns]
    if df.empty:
        return None, "The file has headers but no product rows."
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        return None, "Missing required column(s): " + ", ".join(missing)
    df = df[REQUIRED_COLS].copy()
    for c in REQUIRED_COLS:
        df[c] = df[c].astype(str).str.strip()
    if (df["product_id"] == "").any():
        return None, "Some rows have an empty product_id."
    dups = df.loc[df["product_id"].duplicated(), "product_id"].unique().tolist()
    if dups:
        return None, "Duplicate product_id values found: " + ", ".join(dups[:10])
    return df.reset_index(drop=True), None


def is_blank(value):
    return str(value).strip().lower() in ("", "nan", "none", "null", "n/a", "na")


def add_quality_columns(df):
    """Add price_num, missing_fields and missing_count columns."""
    df = df.copy()
    cleaned = (
        df["price"]
        .str.replace(r"^(?:₹|rs\.?|inr)\s*", "", case=False, regex=True)
        .str.replace(",", "", regex=False)
    )
    price_num = pd.to_numeric(cleaned, errors="coerce")
    df["price_num"] = price_num.where(price_num > 0)  # zero/negative treated as missing
    missing_lists = []
    for rec in df.to_dict("records"):
        miss = []
        for c in KEY_ATTRS:
            if c == "price":
                if pd.isna(rec["price_num"]):
                    miss.append(c)
            elif is_blank(rec[c]):
                miss.append(c)
        missing_lists.append(miss)
    df["missing_fields"] = [", ".join(m) for m in missing_lists]
    df["missing_count"] = [len(m) for m in missing_lists]
    return df


# ----------------------------------------------------------------------------
# Building prompt input and the faithfulness vocabulary
# ----------------------------------------------------------------------------
def norm(text):
    """Lowercase, drop thousands commas inside numbers, straighten quotes."""
    t = str(text).lower().replace("\u2019", "'").replace("\u2018", "'")
    return re.sub(r"(?<=\d),(?=\d)", "", t)


def fmt_price(value):
    return f"{value:.0f}" if float(value).is_integer() else f"{value:.2f}"


def build_attributes(rec, missing):
    """Only the non-missing attributes of ONE product go to the AI."""
    attrs = {"product_id": rec["product_id"]}
    for c in KEY_ATTRS:
        if c in missing:
            continue
        if c == "price":
            attrs["price_inr"] = fmt_price(rec["price_num"])
        elif c == "features":
            attrs["features"] = [f.strip() for f in rec["features"].split(";") if f.strip()]
        else:
            attrs[c] = rec[c]
    return attrs


def build_row_text(rec, missing):
    parts = [rec[c] for c in KEY_ATTRS if c not in missing and c != "price"]
    parts.append(rec["price"])
    if "price" not in missing:
        parts.append(fmt_price(rec["price_num"]))
    return norm(" ".join(parts))


def contains_term(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def build_vocab(df):
    """Attribute words/phrases that exist anywhere in the dataset."""
    phrases, tokens = set(), set(EXTRA_RISKY_WORDS)
    for col in ("material", "color", "brand"):
        for v in df[col]:
            v = norm(v).strip()
            if is_blank(v):
                continue
            phrases.add(v)
            for tok in re.findall(r"[a-z]+", v):
                if len(tok) >= 3 and tok not in STOPWORDS:
                    tokens.add(tok)
    for v in df["category"]:
        v = norm(v).strip()
        if not is_blank(v):
            phrases.add(v)
    for v in df["features"]:
        for f in str(v).split(";"):
            f = norm(f).strip()
            if f:
                phrases.add(f)
    return {"phrases": phrases, "tokens": tokens}


def find_foreign_terms(text, row_text, vocab):
    """Dataset terms used in the text that are NOT in this product's own row."""
    text = norm(text)
    flagged = set()
    for p in vocab["phrases"]:
        if contains_term(text, p) and not contains_term(row_text, p):
            flagged.add(p)
    row_words = set(re.findall(r"[a-z]+", row_text))
    text_words = set(re.findall(r"[a-z]+", text))
    for tok in vocab["tokens"]:
        if tok in text_words and tok not in row_words:
            flagged.add(tok)
    # drop single words already covered by a longer flagged phrase
    return sorted(t for t in flagged if not any(t != o and t in o for o in flagged))


def find_foreign_numbers(text, row_text):
    row_nums = set(re.findall(r"\d+(?:\.\d+)?", row_text))
    return sorted(set(re.findall(r"\d+(?:\.\d+)?", norm(text))) - row_nums)


def find_banned(text):
    t = norm(text)
    return [b for b in BANNED_CLAIMS if b in t]


def validate_output(parsed, row_text, vocab):
    """Python-side checks of the AI output. Returns a list of problems."""
    issues = []
    title, desc = parsed["title"], parsed["description"]
    if len(title) > TITLE_MAX:
        issues.append(f"Title is {len(title)} characters (max {TITLE_MAX}).")
    words = len(desc.split())
    if not DESC_MIN <= words <= DESC_MAX:
        issues.append(f"Description has {words} words (must be {DESC_MIN}-{DESC_MAX}).")
    all_text = " ".join([title, desc, " ".join(parsed["keywords"])])
    foreign = find_foreign_terms(all_text, row_text, vocab)
    if foreign:
        issues.append("Attribute words not in this row: " + ", ".join(foreign) + ".")
    nums = find_foreign_numbers(all_text, row_text)
    if nums:
        issues.append("Numbers not in this row: " + ", ".join(nums) + ".")
    banned = find_banned(all_text)
    if banned:
        issues.append("Unverifiable claim(s): " + ", ".join(banned) + ".")
    return issues


# ----------------------------------------------------------------------------
# Groq calls
# ----------------------------------------------------------------------------
def call_groq(client, user_prompt):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
        max_tokens=2000,  # gpt-oss is a reasoning model; leave room for it
    )
    return resp.choices[0].message.content or ""


def parse_ai_json(raw, expected_id):
    """Strip code fences, parse safely, and verify the structure."""
    if not raw or not raw.strip():
        raise ValueError("The model returned an empty response.")
    text = re.sub(r"```(?:json)?", "", raw).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in the response.")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON ({e}).")
    if not isinstance(data, dict):
        raise ValueError("JSON is not an object.")
    for k in ("product_id", "title", "description", "keywords"):
        if k not in data:
            raise ValueError(f"Missing key '{k}'.")
    if str(data["product_id"]).strip() != expected_id:
        raise ValueError(f"product_id '{data['product_id']}' does not match '{expected_id}'.")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("Title is empty or not text.")
    if not isinstance(data["description"], str) or not data["description"].strip():
        raise ValueError("Description is empty or not text.")
    kws = data["keywords"]
    if (not isinstance(kws, list) or len(kws) != KEYWORD_COUNT
            or not all(isinstance(k, str) and k.strip() for k in kws)):
        raise ValueError(f"keywords must be a list of exactly {KEYWORD_COUNT} non-empty strings.")
    return {
        "title": " ".join(data["title"].split()),
        "description": " ".join(data["description"].split()),
        "keywords": [k.strip() for k in kws],
    }


def generate_product(client, rec, tone, vocab):
    """Generate for ONE product. API errors propagate to the caller."""
    missing = [m.strip() for m in rec["missing_fields"].split(",") if m.strip()]
    attrs_json = json.dumps(build_attributes(rec, missing), ensure_ascii=False, indent=2)
    tone_text = TONE_PREMIUM if tone == "Premium" else TONE_FRIENDLY
    missing_note = ""
    if missing:
        missing_note = (
            "NOTE: these attributes are missing: " + ", ".join(missing)
            + ". Do not invent them and do not mention that they are missing.\n"
        )
    row_text = build_row_text(rec, missing)

    prompt = (GENERATE_PROMPT.replace("{tone_instructions}", tone_text)
              .replace("{attributes_json}", attrs_json)
              .replace("{missing_note}", missing_note))
    parsed, problems, previous = None, [], ""
    for attempt in range(MAX_ATTEMPTS):
        if attempt > 0:  # ONE retry, listing the exact problems
            prompt = (RETRY_PROMPT.replace("{problems}", "\n".join("- " + p for p in problems))
                      .replace("{previous}", previous)
                      .replace("{tone_instructions}", tone_text)
                      .replace("{attributes_json}", attrs_json))
        raw = call_groq(client, prompt)
        previous = raw
        try:
            candidate = parse_ai_json(raw, rec["product_id"])
        except ValueError as e:
            problems = [f"Invalid AI output: {e}"]
            continue
        parsed = candidate
        problems = validate_output(parsed, row_text, vocab)
        if not problems:
            break
    if parsed is None:
        raise ValueError("; ".join(problems))
    if len(parsed["title"]) > TITLE_MAX:  # last-resort shortening, flagged for review
        parsed["title"] = parsed["title"][:TITLE_MAX].rsplit(" ", 1)[0]
        problems.append("Title was shortened in Python to fit 70 characters.")
    return parsed, problems


# ----------------------------------------------------------------------------
# UI helpers
# ----------------------------------------------------------------------------
def highlight_rows(row):
    bad = row["title_chars"] > TITLE_MAX or not DESC_MIN <= row["description_words"] <= DESC_MAX
    return ["background-color: #ffe0e0" if bad else ""] * len(row)


def show_results(res):
    st.subheader("Results")
    c = st.columns(5)
    c[0].metric("Generated", len(res))
    c[1].metric("Passed all checks", int((res["status"] == "Pass").sum()))
    c[2].metric("Needs review", int((res["status"] == "Needs review").sum()))
    c[3].metric("Avg title length", f"{res['title_chars'].mean():.1f}")
    c[4].metric("Avg description words", f"{res['description_words'].mean():.1f}")

    st.caption("Before/after table. Rows in red break the title or description length limit.")
    view = res.drop(columns=["tone"]).copy()
    view["keywords"] = view["keywords"].apply(lambda k: "; ".join(k))
    st.dataframe(view.style.apply(highlight_rows, axis=1))

    for _, r in res.iterrows():
        icon = "✅" if r["status"] == "Pass" else "⚠️"
        with st.expander(f"{icon} {r['product_id']} - {r['title']}"):
            st.markdown(f"**Before (features):** {r['before_text'] or '(empty)'}")
            st.markdown(f"**Title ({r['title_chars']} chars):** {r['title']}")
            st.markdown(f"**Description ({r['description_words']} words):** {r['description']}")
            st.markdown("**Keywords:** " + "; ".join(r["keywords"]))
            if r["issues"]:
                st.warning(r["issues"])

    out = res.copy()
    out["keywords"] = out["keywords"].apply(lambda k: "; ".join(k))
    out = out[["product_id", "title", "description", "keywords", "tone", "status"]]
    st.download_button(
        "Download catalogue CSV",
        data=out.to_csv(index=False).encode("utf-8-sig"),  # BOM so Excel shows the rupee sign
        file_name="catalogue_output.csv",
        mime="text/csv",
        disabled=out.empty,
    )


# ----------------------------------------------------------------------------
# Main app
# ----------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="Product Catalogue Description Writer", layout="wide")
    st.title("Product Catalogue Description Writer")
    st.caption("Upload product attributes and get titles, descriptions and keywords in a fixed brand tone.")

    api_key = get_api_key()
    if not api_key:
        st.error("GROQ_API_KEY not found. Add it to .streamlit/secrets.toml, a .env file, "
                 "or the GROQ_API_KEY environment variable, then restart the app.")
        st.stop()

    # ---- Controls ----
    tone = st.sidebar.selectbox("Brand tone", ["Premium", "Friendly"])
    skip_flagged = st.sidebar.checkbox("Skip products with missing attributes", value=False)
    st.sidebar.caption(f"Model: {MODEL} (Groq)")

    # ---- Upload ----
    st.header("1. Upload data")
    uploaded = st.file_uploader("Upload products.csv", type=["csv"])
    use_sample = st.checkbox("Use sample data")
    if use_sample:
        if not os.path.exists(SAMPLE_PATH):
            st.error(f"Sample file {SAMPLE_PATH} not found. Run: python generate_data.py")
            st.stop()
        source = SAMPLE_PATH
    elif uploaded is not None:
        source = uploaded
    else:
        st.info("Upload a CSV file or tick 'Use sample data' to begin.")
        st.stop()

    df, err = read_csv_safely(source)
    if err:
        st.error(err)
        st.stop()

    df = add_quality_columns(df)
    st.dataframe(df[REQUIRED_COLS])
    st.caption(f"{len(df)} products loaded.")

    bad_price = df[(df["price"].str.strip() != "") & df["price_num"].isna()]
    if not bad_price.empty:
        st.warning(f"{len(bad_price)} product(s) have an unreadable price: "
                   + ", ".join(bad_price["product_id"].head(10)))

    # ---- Data quality ----
    st.header("2. Data quality")
    flagged = df[df["missing_count"] > 0]
    m = st.columns(2)
    m[0].metric("Total products", len(df))
    m[1].metric("Flagged (missing attributes)", len(flagged))
    if flagged.empty:
        st.success("All products have every key attribute.")
    else:
        st.warning(f"{len(flagged)} product(s) are missing key attributes. "
                   "The AI is told not to invent them.")
        st.dataframe(flagged[["product_id", "missing_count", "missing_fields"]])

    # ---- Select products ----
    st.header("3. Generate")
    eligible = df[df["missing_count"] == 0] if skip_flagged else df
    ids = eligible["product_id"].tolist()
    select_all = st.checkbox("Select all eligible products (uses many API calls)")
    if select_all:
        selected = ids
    else:
        selected = st.multiselect(
            f"Products to generate (default: first {DEFAULT_BATCH})",
            options=ids,
            default=ids[:DEFAULT_BATCH],
            key=f"sel_{skip_flagged}_{hash(tuple(ids))}",
        )
    st.caption(f"{len(selected)} product(s) selected, tone: {tone}.")

    if st.button("Generate", type="primary"):
        if not selected:
            st.warning("Select at least one product.")
        else:
            client = Groq(api_key=api_key)
            vocab = build_vocab(df)
            records = {r["product_id"]: r for r in df.to_dict("records")}
            rows, failures = [], []
            bar = st.progress(0.0, text="Starting...")
            for i, pid in enumerate(selected):
                bar.progress(i / len(selected), text=f"Generating {pid} ({i + 1}/{len(selected)})")
                rec = records[pid]
                try:
                    parsed, problems = generate_product(client, rec, tone, vocab)
                except groq.AuthenticationError:
                    st.error("Authentication failed. Check your GROQ_API_KEY.")
                    break
                except groq.RateLimitError:
                    st.warning("Groq rate limit reached. Showing what was generated so far; "
                               "wait a little or select fewer products.")
                    failures.append(f"{pid}: rate limit")
                    break
                except groq.APIConnectionError:
                    failures.append(f"{pid}: network/connection error")
                    continue
                except groq.APIStatusError as e:
                    failures.append(f"{pid}: API error {getattr(e, 'status_code', '')}")
                    continue
                except ValueError as e:
                    failures.append(f"{pid}: {e}")
                    continue
                except Exception as e:
                    failures.append(f"{pid}: unexpected error ({e})")
                    continue
                rows.append({
                    "product_id": pid,
                    "before_text": rec["features"],
                    "before_chars": len(rec["features"]),
                    "before_words": len(rec["features"].split()),
                    "title": parsed["title"],
                    "title_chars": len(parsed["title"]),
                    "description": parsed["description"],
                    "description_chars": len(parsed["description"]),
                    "description_words": len(parsed["description"].split()),
                    "keywords": parsed["keywords"],
                    "tone": tone,
                    "status": "Pass" if not problems else "Needs review",
                    "issues": " | ".join(problems),
                })
            bar.progress(1.0, text="Done")
            if failures:
                st.warning(f"{len(failures)} product(s) failed:\n\n" + "\n".join("- " + f for f in failures))
            if rows:
                st.session_state["results"] = pd.DataFrame(rows)
            else:
                st.error("No descriptions were generated. See the messages above.")

    res = st.session_state.get("results")
    if res is not None and not res.empty:
        show_results(res)

    st.divider()
    st.caption(
        "**Responsible AI note:** Descriptions must use only attributes from the product row. "
        "Python checks length and flags attributes or claims not in the data. "
        "AI writes text only; all counts come from pandas. "
        "Review all AI output by hand before publishing. Use synthetic data only."
    )


if __name__ == "__main__":
    main()
