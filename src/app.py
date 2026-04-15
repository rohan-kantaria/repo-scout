import os
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src.*` imports work when Streamlit
# runs this file directly (Streamlit adds src/ to sys.path, not the root).
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dotenv import load_dotenv
from github import GithubException
from src.github_client import fetch_repo_data
from src.summarizer import summarize_readme
from src.insights import generate_insights
from src.utils import parse_github_url
from src.error_handler import classify_github_error, classify_value_error

load_dotenv()

st.set_page_config(page_title="RepoScout", page_icon="🔭", layout="centered")

st.title("🔭 RepoScout")
st.caption("Instant AI-powered insights on any public GitHub repository.")

# Session state: track whether analysis is in progress
if "analyzing" not in st.session_state:
    st.session_state.analyzing = False

url_input = st.text_input(
    "GitHub Repository URL",
    placeholder="https://github.com/owner/repo",
    disabled=st.session_state.analyzing,
)

analyze_clicked = st.button(
    "Analyzing..." if st.session_state.analyzing else "Analyze",
    type="primary",
    disabled=st.session_state.analyzing,
)

if analyze_clicked and not st.session_state.analyzing:
    st.session_state.analyzing = True
    st.rerun()

if st.session_state.analyzing:
    if not url_input.strip():
        st.session_state.analyzing = False
        st.error("Please enter a GitHub repository URL.")
        st.stop()

    try:
        owner, repo = parse_github_url(url_input)
    except ValueError as exc:
        st.session_state.analyzing = False
        st.error(classify_value_error(exc))
        st.stop()

    token = os.getenv("GITHUB_TOKEN")

    with st.spinner("Fetching repository data from GitHub..."):
        try:
            data = fetch_repo_data(owner, repo, token=token)
        except GithubException as exc:
            st.session_state.analyzing = False
            st.error(classify_github_error(exc))
            st.stop()
        except Exception as exc:
            st.session_state.analyzing = False
            st.error(f"Unexpected error fetching repository data: {exc}")
            st.stop()

    metadata = data["metadata"]
    readme = data["readme"]
    languages = data["languages"]

    with st.spinner("Generating AI summary and insights (this may take a few seconds)..."):
        try:
            summary = summarize_readme(readme)
            insights = generate_insights(metadata, readme)
        except EnvironmentError as exc:
            st.session_state.analyzing = False
            st.error(str(exc))
            st.stop()
        except Exception as exc:
            st.session_state.analyzing = False
            st.error(f"AI generation error: {exc}")
            st.stop()

    st.session_state.analyzing = False

    # --- Custom CSS ---
    st.markdown("""
    <style>
    .report-card {
        background-color: #f8f9fa;
        border-radius: 12px;
        padding: 1.5rem;
        margin-top: 1rem;
        border: 1px solid #e0e0e0;
    }
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        color: #1f2937;
    }
    .metric-label {
        font-size: 0.8rem;
        color: #6b7280;
    }
    </style>
    """, unsafe_allow_html=True)

    # --- Report Card ---
    with st.container():
        st.markdown('<div class="report-card">', unsafe_allow_html=True)

        # Header
        st.subheader(f"[{metadata['full_name']}]({metadata['html_url']})")
        if metadata["description"]:
            st.write(metadata["description"])

        col1, col2, col3 = st.columns(3)
        col1.metric("⭐ Stars", f"{metadata['stars']:,}")
        col2.metric("🍴 Forks", f"{metadata['forks']:,}")
        col3.metric("🐛 Open Issues", f"{metadata['open_issues']:,}")
        st.caption(f"Last pushed: {str(metadata['pushed_at'])[:10]}")

        st.divider()

        # Summary
        st.markdown("**📄 Summary**")
        st.write(summary)
        if readme is None:
            st.info("ℹ️ No README found — summary is based on metadata only.")

        st.divider()

        # Tech Stack
        st.markdown("**🛠 Tech Stack**")
        if languages:
            total_bytes = sum(languages.values())
            for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
                pct = count / total_bytes * 100
                st.write(f"- **{lang}** ({pct:.1f}%)")
        else:
            st.warning("No language breakdown available.")

        st.divider()

        # AI Insights
        st.markdown("**🤖 AI Insights**")
        for bullet in insights:
            st.markdown(f"- {bullet}")
        st.caption(
            "⚠️ AI-generated. May not be fully accurate — verify independently."
        )

        st.markdown("</div>", unsafe_allow_html=True)
