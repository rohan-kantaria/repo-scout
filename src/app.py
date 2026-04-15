import os
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src.*` imports work when Streamlit
# runs this file directly (Streamlit adds src/ to sys.path, not the root).
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dotenv import load_dotenv
from src.github_client import fetch_repo_data
from src.summarizer import summarize_readme
from src.insights import generate_insights
from src.utils import parse_github_url

load_dotenv()

st.set_page_config(page_title="RepoScout", page_icon="🔭", layout="centered")

st.title("🔭 RepoScout")
st.caption("Instant AI-powered insights on any public GitHub repository.")

url_input = st.text_input(
    "GitHub Repository URL",
    placeholder="https://github.com/owner/repo",
)

analyze_clicked = st.button("Analyze", type="primary")

if analyze_clicked:
    if not url_input.strip():
        st.error("Please enter a GitHub repository URL.")
        st.stop()

    try:
        owner, repo = parse_github_url(url_input)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    token = os.getenv("GITHUB_TOKEN")

    with st.spinner("Fetching repository data..."):
        try:
            data = fetch_repo_data(owner, repo, token=token)
        except Exception as exc:
            st.error(f"GitHub API error: {exc}")
            st.stop()

    metadata = data["metadata"]
    readme = data["readme"]
    languages = data["languages"]

    with st.spinner("Generating AI summary and insights..."):
        try:
            summary = summarize_readme(readme)
            insights = generate_insights(metadata, readme)
        except EnvironmentError as exc:
            st.error(str(exc))
            st.stop()
        except Exception as exc:
            st.error(f"AI generation error: {exc}")
            st.stop()

    # --- Report Card ---
    st.subheader(metadata["full_name"])
    if metadata["description"]:
        st.write(metadata["description"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Stars", f"{metadata['stars']:,}")
    col2.metric("Forks", f"{metadata['forks']:,}")
    col3.metric("Open Issues", f"{metadata['open_issues']:,}")
    st.caption(f"Last pushed: {str(metadata['pushed_at'])[:10]}")

    st.divider()

    st.subheader("Summary")
    st.write(summary)

    st.divider()

    st.subheader("Tech Stack")
    if languages:
        total_bytes = sum(languages.values())
        for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
            pct = count / total_bytes * 100
            st.write(f"- **{lang}** ({pct:.1f}%)")
    else:
        st.write("No language data available.")

    st.divider()

    st.subheader("AI Insights")
    for bullet in insights:
        st.markdown(f"- {bullet}")
    st.caption("⚠️ AI-generated insights may not be fully accurate. Verify important claims independently.")
