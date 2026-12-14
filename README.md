# FactLock

**A fact-locked ad copy assistant for fundraising campaigns. It generates ad copy from a fact sheet, then checks every claim against that sheet before the copy goes anywhere near a donor.**

Built for the Milaap Digital Marketing & Automation Intern assignment (Task 3: writing ad copy).

---

## The problem

AI writes fundraising copy fast, but it invents details: years, places, labels like "orphans", cost-per-child figures, tax claims, and "thousands have donated". One wrong claim can break donor trust, damage the platform's reputation, or get an ad rejected.

## The idea

Do not trust the writer to check itself. FactLock works in two steps:

1. **Generate.** Takes a fact sheet, a tone and a language, and returns ad copy. It uses the Claude API if a key is set, or built-in templates if not.
2. **Verify.** A deterministic checker, which is plain code and not AI, compares the copy to the fact sheet and returns PASS or FAIL with reasons. Code cannot be talked into a claim the way a model can.

## What the checker catches

| Rule | Level | Example |
|---|---|---|
| Number not in the fact sheet (handles `1,839`, `30,00,000`, `30 lakh`, Devanagari digits) | FAIL | "30 years", "Rs. 500 feeds a child" |
| Risky term not in the fact sheet | FAIL | orphan, starving, 80G, thousands, village, "don't be left behind" |
| Capitalised word not in the fact sheet | WARN | invented names or places |
| Copy longer than 25 words (on-image text) | WARN | long copy |

## Example

Fact sheet (`sample_facts.txt`): Satish is 80, runs a free school for 72 children, using his savings.

```
$ python cli.py check sample_facts.txt bad_post.txt

RESULT: FAIL
  [FAIL] unsupported-number: '30' is not in the fact sheet
  [FAIL] unsupported-number: '500' is not in the fact sheet
  [FAIL] risky-term: 'orphan': Label not in the facts; harms dignity
  [FAIL] risky-term: 'starving': Shock claim; can fail ad review
  [FAIL] risky-term: '80g': Unverified tax claim
  [FAIL] risky-term: 'thousands': Fabricated social proof unless the facts say so
  ...
```

```
$ python cli.py make sample_facts.txt emotion-led Hindi

80 साल की उम्र में, अपनी जमा-पूँजी लगाकर वो 72 बच्चों को पढ़ा रहे हैं। स्कूल को सहारा दें →

RESULT: PASS
```

## Quick start

Requires Python 3.9 or newer. No packages are needed for the core tool.

```bash
git clone https://github.com/Jaswita/factlock.git
cd factlock

python cli.py check sample_facts.txt bad_post.txt        # verify existing copy
python cli.py make  sample_facts.txt emotion-led Hindi   # generate, then verify
```

Run the tests:

```bash
pip install pytest
python -m pytest -q          # 8 tests
```

Optional web page:

```bash
pip install streamlit
streamlit run app.py
```

Optional AI generation: set `ANTHROPIC_API_KEY` in your environment. Without it, the tool uses fixed templates, so the checker works fully offline. Never commit a key.

## Tech stack

| Part | Technology |
|---|---|
| Core logic | Python 3 (standard library only) |
| Interface | Command line, plus an optional Streamlit page |
| Generation | Optional Claude API through plain HTTPS (`urllib`) |
| Testing | pytest |

## Project structure

```
factlock/
├── factlock.py        core: generate() and verify()
├── cli.py             command line: check / make
├── app.py             optional Streamlit page
├── sample_facts.txt   the Satish fact sheet
├── bad_post.txt       the flawed AI post from the assignment
├── test_campaign/     real Milaap campaign test (facts and two copies)
├── task2_prompting/   prompt 1 and prompt 2 outputs
└── tests/             automated tests
```

## Tested on a real campaign

`test_campaign/` holds facts from a live Milaap fundraiser (Hamari Pahchan NGO, Delhi education). The checker caught an invented "thousands of children" and "change a child's life forever". It also wrongly rejected two correct numbers, `1,839` and `Rs 30 lakh`, because it compared text. That bug was fixed by normalising numbers, and a test now covers it.

## Limitations

- It is a safety net, not proof of truth. A false claim written in plain words that avoids the rules can pass.
- The risky-term list is a starting point and should grow from real ad-review rejections.
- It checks facts and policy risks, not tone, taste or whether a story is respectful. A person still reviews the final copy.
- Fact sheets must be written by a human who has read the campaign page.

## Idea for next steps

Turn a campaign's new update into fresh ad copy, using only facts from that update. A person approves it, and sensitive updates, such as bad medical news, are never auto-promoted.

## Author

Manduva Jaswita, B.Tech CSE, Amrita School of Engineering.
