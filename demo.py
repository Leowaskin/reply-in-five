"""Streamlit demo for the saved arena run and live email drafting."""

import os
from html import escape

import streamlit as st

from build_demo import MISSING_LABELS, TERM_LABELS, TRAPS, format_term, load_cases
from src.run_arena import DEFAULT_PROFILE, process_email


def show_case(email, answer):
    category = answer["category"].replace("_", " ")
    st.subheader(email["subject"])
    st.caption(f"{category} · {answer['confidence']:.0%} confidence")
    email_column, terms_column, reply_column = st.columns(3, gap="medium")
    with email_column:
        st.markdown("#### Email")
        st.text(email["body"])
    with terms_column:
        st.markdown("#### Extracted terms")
        terms = answer["deal_terms"]
        for key, label in TERM_LABELS.items():
            if key == "review_deadline" and not terms.get(key):
                continue
            st.caption(label)
            st.text(format_term(key, terms.get(key)))
        if terms["missing_info"]:
            st.markdown("**Missing information**")
            flags = ", ".join(escape(MISSING_LABELS.get(key, key)) for key in terms["missing_info"])
            st.markdown(f'<span style="color: #a01924">{flags}</span>', unsafe_allow_html=True)
    with reply_column:
        st.markdown("#### Reply draft")
        if answer["reply_draft"]:
            st.text(answer["reply_draft"])
        else:
            st.caption("No reply drafted.")


def draft_live(email):
    try:
        from google.genai.errors import APIError
    except ImportError:
        st.error(
            "The Python environment running Streamlit needs google-genai. "
            "Run `python -m pip install google-genai` in that environment, "
            "then restart with `python -m streamlit run demo.py`."
        )
        return

    try:
        with st.spinner("Processing email…"):
            answer = process_email(email, DEFAULT_PROFILE)
    except APIError as error:
        messages = {
            400: "Gemini rejected the request. Check the API key and model configuration.",
            401: "Gemini rejected the API key. Check GEMINI_API_KEY.",
            403: "Gemini denied access. Check the API key and its project permissions.",
            404: "The configured Gemini model is unavailable. Check GEMINI_MODEL.",
            429: "The Gemini rate or quota limit was reached. Wait and retry, or check your project quota.",
        }
        st.error(messages.get(error.code, f"Gemini returned HTTP {error.code}. Try again."))
    except Exception as error:
        st.error(f"The email could not be processed ({type(error).__name__}).")
    else:
        show_case(email, answer)


def main():
    st.set_page_config(page_title="Reply in Five", layout="wide")
    st.title("Reply in Five")
    saved, live = st.tabs(["Saved arena run", "Paste your own email"])

    with saved:
        cases = load_cases()
        st.caption(f"{len(cases)} emails")
        selected = st.selectbox(
            "Email",
            range(len(cases)),
            format_func=lambda index: cases[index][0]["subject"],
        )
        email, answer = cases[selected]
        if trap := TRAPS.get(email["id"]):
            st.info(trap)
        show_case(email, answer)

    with live:
        with st.form("live_email"):
            subject = st.text_input("Subject")
            body = st.text_area("Email body", height=200)
            submitted = st.form_submit_button("Draft reply")
        if submitted:
            if not body.strip():
                st.warning("Paste an email body first.")
            elif not os.environ.get("GEMINI_API_KEY"):
                st.error("Set GEMINI_API_KEY to use live mode.")
            else:
                email = {"id": "live", "subject": subject.strip() or "(No subject)", "body": body.strip()}
                draft_live(email)


if __name__ == "__main__":
    main()
