"""Streamlit UI:  streamlit run app.py"""
import streamlit as st
import factlock as f

st.title("FactLock Copy Assistant")
st.caption("Generate ad copy from a fact sheet, then verify every claim.")
facts = st.text_area("Fact sheet (one fact per line)", height=180,
                     value=open("sample_facts.txt", encoding="utf-8").read())
c1, c2 = st.columns(2)
tone = c1.selectbox("Tone", ["emotion-led", "proof-led"])
lang = c2.selectbox("Language", ["English", "Hindi"])
if st.button("Generate"):
    st.session_state["copy"], st.session_state["src"] = f.generate(facts, tone, lang)
copy = st.text_area("Ad copy (edit freely, it is re-checked)",
                    value=st.session_state.get("copy", ""), height=120)
if copy:
    st.caption(f"Source: {st.session_state.get('src', 'manual')}")
    fs = f.verify(copy, facts)
    (st.success if f.passed(fs) else st.error)("PASS" if f.passed(fs) else "FAIL")
    for x in fs:
        st.write(f"**{x.level}** {x.rule}: {x.detail}")
