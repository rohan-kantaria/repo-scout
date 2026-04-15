import os
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src.*` imports work when Streamlit
# runs this file directly (Streamlit adds src/ to sys.path, not the root).
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dotenv import load_dotenv
from src.github_client import get_repo_metadata, get_readme_content, get_language_stats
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
            metadata = get_repo_metadata(owner, repo, token=token)
            readme = get_readme_content(owner, repo, token=token)
            languages = get_language_stats(owner, repo, token=token)
        except Exception as exc:
            st.error(f"GitHub API error: {exc}")
            st.stop()

    st.subheader(metadata["full_name"])
    if metadata["description"]:
        st.write(metadata["description"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Stars", f"{metadata['stars']:,}")
    col2.metric("Forks", f"{metadata['forks']:,}")
    col3.metric("Open Issues", f"{metadata['open_issues']:,}")

    st.caption(f"Last pushed: {metadata['pushed_at'][:10]}")

    st.subheader("Languages")
    if languages:
        total_bytes = sum(languages.values())
        for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
            pct = count / total_bytes * 100
            st.write(f"- **{lang}** ({pct:.1f}%)")
    else:
        st.write("No language data available.")

    st.subheader("README (raw)")
    if readme:
        st.text_area("README content", readme[:3000], height=300)
    else:
        st.warning("This repository has no README.")
