# Reflection: My AI Portfolio

## 1. What this repository is

This repository is my hands-on record of learning to work with AI, organised as four stages that build on each other:

| Folder | Focus | What it contains |
|---|---|---|
| `1-prompt-templates` | Prompting | Placeholder only (readme, no templates yet) |
| `2-ai-coding` | How language models behave | 3 Colab notebooks: sentiment analysis and text generation with Hugging Face `pipeline`, and a tokenizer experiment with `tiktoken` |
| `3-productivity` | Automating routine work | 3 pandas notebooks: sales report generator, spreadsheet analysis (pivot table, price per unit, top records), and a score-based email generator |
| `4-ai-mini-projects` | A complete AI application | **Product Catalogue Description Writer**, a Streamlit app that calls `openai/gpt-oss-20b` through Groq |

Read in order, the folders move from *understanding* models, to *using Python for everyday tasks*, to *building something with guardrails around an LLM*.

## 2. What I learned in each stage

**Stage 2: models are not magic.** Running a default sentiment pipeline and a small GPT-2 generator showed me what a model does when I give it almost no instruction (GPT-2 continues text; it does not follow instructions). The tokenizer notebook was the most interesting experiment: I compared an English sentence, a long misspelled word, code, and a Tamil word and sentence, and looked at characters versus tokens. It made clear that the same meaning can cost a different number of tokens depending on the language, which matters for cost and context limits, especially for Indian-language users.

**Stage 3: not every task needs an LLM.** The report, spreadsheet and email notebooks use plain pandas and rules (for example, score ≥ 80 gets "Excellent work", ≥ 60 gets "Good progress"). The sales report produced a total of 132,700 with East as the best region. Doing this deterministically taught me that exact numbers should come from code, not from a model that might guess.

**Stage 4: the real lesson is validation.** The Product Catalogue Writer is the strongest piece of work here. The LLM only writes the text; Python does everything that must be correct:

- validates the CSV columns, IDs and prices before anything is generated;
- flags products with missing attributes and sends only the attributes that exist;
- parses the strict JSON reply and checks title length (≤ 70 characters), description length (60 to 90 words), keyword count (5), attribute words or numbers that are not in the product row, and banned claims such as "best in India" or "clinically proven";
- retries once on failure and otherwise marks the item "Needs review" instead of silently publishing it.

Keeping the prompts as named constants, adding `.env.example`, `secrets.toml.example` and a `.gitignore` so no API key is committed, and using synthetic data are all good responsible-AI habits.

## 3. What went well

- **A clear learning progression** that is easy to follow from folder 1 to 4.
- **Design thinking in the mini project:** treating the LLM as an unreliable component and checking its output in code.
- **Responsible AI:** no real data, no committed secrets, hallucination and unverifiable-claim checks, human "Needs review" status.
- **Curiosity beyond the brief:** the Tamil tokenizer test.
- **`app.py` compiles cleanly** and is organised into small, named functions (`validate_output`, `find_banned`, `generate_product`, and so on).

## 4. What is unfinished or needs fixing

I want to be honest about the gaps, because they matter as much as the strengths.

1. **Documentation is mostly empty.** The root `README.md` and the readmes in folders 1 to 3 contain only a blank line, so a visitor cannot tell what the repo is. Folder 1 has no actual prompt templates yet.
2. **Duplicate readme files.** `4-ai-mini-projects` has both `README.md` and `readme.md`. These collide on Windows and macOS; keep one.
3. **Sample-data path mismatch.** `app.py` loads `data/products.csv` and `generate_data.py` writes to `data/products.csv`, but the committed file sits at `4-ai-mini-projects/products.csv`. Ticking "Use sample data" will show "file not found" until the file is moved into a `data/` folder (or the path is changed).
4. **Docs describe a different layout.** The README and prompts mention `prompts/prompts.md` and `.streamlit/secrets.toml`, but the repo has flat `prompts.md` and `secrets.toml.example`.
5. **Testing is planned, not done.** Every row in `test-log.md` says "TBD", the prompt v2 change is not filled in, and the README still has TODOs (dataset note, test summary, improvement and re-test, live app link). The earlier version of this reflection praised "built-in testing", but no results have been recorded yet.
6. **Notebooks are not reproducible from the repo.** The productivity notebooks read `sales.csv` and `students.csv`, which are not included. The sentiment notebook is about 214 KB because it stores widget state, and its Colab badges still point to an older repo (`Giri-2412/genaai`).
7. **Dependencies are unpinned** (`streamlit`, `pandas`, `groq`) and there are no automated tests.

## 5. What I will do next

1. Write a real root `README.md` with the four-stage overview, a short description of each project and how to run the mini project.
2. Run the 10 tests in `test-log.md`, record real Pass/Fail results, apply the single prompt change from `prompts.md` (v2), re-test and report the numbers honestly.
3. Fix the data path, delete the duplicate `readme.md`, and make the docs match the real folder layout.
4. Add `sales.csv` and `students.csv` (synthetic) so the notebooks run, clear stored widget output, and update the Colab links.
5. Add the prompt templates to folder 1.
6. Pin dependency versions, add a few automated tests for `validate_output`, `find_banned` and `read_csv_safely`, and deploy the app on Streamlit Community Cloud so the README has a live link.
7. Split `app.py` (about 24 KB) into smaller modules once the tests exist.

## 6. Conclusion

This repository shows a sensible journey from understanding how models work to building an application that does not blindly trust them. The best idea in it is the division of labour: the LLM writes, Python verifies. The main weakness is that the packaging, testing and documentation have not caught up with the quality of the code. Finishing the tests and the README would turn it from a good set of experiments into a portfolio that someone else can understand, run and trust.
