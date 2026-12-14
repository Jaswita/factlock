# FactLock Copy Assistant

Generates fundraising ad copy from a **fact sheet**, then **verifies every claim** against it.
Built for the Milaap Digital Marketing Intern assignment (Task 3: writing ad copy).

## Why two steps
AI drafts fast but invents details (years, places, labels, tax claims). The verifier is
plain code with no AI, so it cannot be fooled the same way. A human reviews one PASS/FAIL
report instead of re-reading every line.

## What the verifier checks
| Rule | Level | Example caught |
|---|---|---|
| Number not in the fact sheet (Devanagari digits normalised) | FAIL | "30 years", "Rs. 500" |
| Risky term not in the fact sheet | FAIL | orphan, starving, 80G, thousands, village, "don't be left behind" |
| Capitalised word not in the fact sheet | WARN | invented names or places |
| On-image text over 25 words | WARN | long copy |

It is a safety net, not a proof of truth: it cannot catch a false claim made in plain
words that avoids these rules. A person still reviews the final copy.

## Run
```
cd factlock
python cli.py check sample_facts.txt bad_post.txt        # verify existing copy
python cli.py make  sample_facts.txt emotion-led Hindi   # generate, then verify
python -m pytest -q                                      # 8 tests
pip install streamlit && streamlit run app.py            # optional web UI
```
Set `ANTHROPIC_API_KEY` in your environment to generate with Claude. Without it, the tool
falls back to fixed templates, so the checker works offline. Never commit a key.

## Files
`factlock.py` core logic, `cli.py` command line, `app.py` Streamlit UI,
`sample_facts.txt` the Satish fact sheet, `bad_post.txt` the AI post from Task 2, `tests/`.
