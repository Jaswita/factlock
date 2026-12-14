import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import factlock as f

FACTS = (pathlib.Path(__file__).resolve().parents[1] / "sample_facts.txt").read_text(encoding="utf-8")
AI_POST = ("For over 30 years, 80-year-old Satish has given everything to the poor orphans "
           "of his village. His 72 children are starving. Just Rs. 500 feeds a child! "
           "100% tax-deductible under Section 80G. Thousands have already donated, "
           "so don't be left behind! Change lives forever.")

def rules(copy): return {x.rule for x in f.verify(copy, FACTS)}

def test_bad_ai_post_fails_on_many_rules():
    fs = f.verify(AI_POST, FACTS)
    assert not f.passed(fs)
    detail = " ".join(x.detail for x in fs)
    for bad in ("'30'", "'500'", "orphan", "starving", "village", "80g", "thousands", "forever"):
        assert bad in detail

def test_clean_copy_passes():
    copy = "72 children. Free education, food and a safe place to stay. Run by Satish, 80, from his savings. Help keep it going"
    assert f.passed(f.verify(copy, FACTS))

def test_hindi_templates_pass_and_devanagari_digits_normalised():
    for tone in ("emotion-led", "proof-led"):
        for lang in ("English", "Hindi"):
            assert f.passed(f.verify(f._template(tone, lang), FACTS)), (tone, lang)
    assert "unsupported-number" in rules("७३ बच्चे")
    assert f.passed(f.verify("७२ बच्चे", FACTS))

def test_invented_name_warns_not_fails():
    fs = f.verify("Help Satish at Sunrise Academy in Hyderabad today", FACTS)
    assert f.passed(fs) and any(x.rule == "unknown-name" for x in fs)

def test_term_allowed_if_in_facts():
    assert f.passed(f.verify("Help the orphans", FACTS + "\nThe children are orphans."))

def test_generate_falls_back_to_template(monkeypatch=None):
    import os
    os.environ.pop("ANTHROPIC_API_KEY", None)
    copy, src = f.generate(FACTS)
    assert src == "template" and f.passed(f.verify(copy, FACTS))

def test_word_boundary_no_false_positive():
    assert f.passed(f.verify("Help the school keep going", FACTS))
    assert "risky-term" not in rules("Poorly lit rooms are not our story")

def test_indian_number_formats_match():
    facts = "Goal: Rs.30,00,000. Supporters: 1839."
    assert f.passed(f.verify("Raising Rs 30 lakh with 1,839 supporters", facts))
    assert not f.passed(f.verify("Raising Rs 40 lakh", facts))
    assert not f.passed(f.verify("Raising Rs 30,000", facts))
