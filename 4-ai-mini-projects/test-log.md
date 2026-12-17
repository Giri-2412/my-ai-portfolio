# Test Log

Fill the **Actual** column after real runs (write Pass or Fail plus what you saw). Do not guess.

| Test # | Input | Expected | Actual (Pass/Fail) | Notes |
|---|---|---|---|---|
| 1 | Sample data, Premium tone, first 10 products (default selection) | 10 rows generated; every title <= 70 chars; every description 60-90 words; 5 keywords each; Premium style | TBD | Normal |
| 2 | Sample data, Friendly tone, same 10 products | Same limits met; wording is visibly warmer/simpler than test 1 | TBD | Normal |
| 3 | Select 3 Kurta + 3 Headphones products (P003, P009, P027 and P004, P010, P016), Premium | Descriptions use only that row's material, colour, size and features; no foreign attribute words | TBD | Normal; read each one by hand |
| 4 | Select 3 Cookware + 3 Desk Lamp products, Friendly | Status Pass or clear reasons in Issues; no invented numbers | TBD | Normal |
| 5 | Generate, then click "Download catalogue CSV" and open in Excel | CSV has product_id, title, description, keywords, tone, status; rupee/special characters display correctly | TBD | Normal |
| 6 | Product with only 2 attributes: P021 and P056 (category + brand only) | No crash; flagged in Data quality; AI does not invent material/colour/size/price; length issues (if any) shown as Needs review | TBD | Edge case |
| 7 | Very long brand name: P015 (70+ characters) | Title still <= 70 characters; status Pass or Needs review with reason | TBD | Edge case |
| 8 | Empty file (0 bytes) uploaded | st.error "The file is empty."; app stops without a crash | TBD | Invalid input |
| 9 | CSV with wrong columns (e.g. only name, cost) | st.error listing the missing required columns | TBD | Invalid input |
| 10 | Banned-claim / invented-attribute detection: run `find_banned()` on "Best in India, clinically proven" and `validate_output()` on a text that says "leather" for P003 (a Linen kurta) | Both banned phrases flagged; "leather" flagged as an attribute not in the row | TBD | Risky input (unit-style check, see README) |

## Prompt change and re-test

| Field | Your entry |
|---|---|
| Change made | TBD (see prompts/prompts.md, v2) |
| Reason | TBD |
| Tests re-run | TBD |
| Before (v1) | TBD (e.g. 6/10 descriptions inside 60-90 words) |
| After (v2) | TBD |
| Did it help? | TBD (answer honestly: yes / no / partly, with numbers) |

## Hand review of 10 descriptions

| Product ID | Only row attributes used? | No unverifiable claims? | Tone matches? | Notes |
|---|---|---|---|---|
| TBD | TBD | TBD | TBD | |
