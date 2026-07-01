"""
Streamlit app for Candidate Ranking Demo
Hosted version: https://huggingface.co/spaces/YOUR_USERNAME/redrob-ranker
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from rank import CandidateExtractor, RankingEngine

st.set_page_config(page_title="Redrob Candidate Ranker", page_icon="🎯", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #07111f 0%, #132a4a 45%, #1f3b73 100%);
    }
    [data-testid="stHeader"] {
        background: rgba(0,0,0,0);
    }
    [data-testid="stSidebar"] {
        background: rgba(5, 10, 25, 0.82);
        backdrop-filter: blur(10px);
    }
    .hero-card {
        padding: 1.4rem 1.5rem;
        border-radius: 20px;
        background: rgba(255,255,255,0.10);
        border: 1px solid rgba(255,255,255,0.16);
        box-shadow: 0 12px 30px rgba(0,0,0,0.2);
        margin-bottom: 1rem;
    }
    .info-card {
        padding: 1rem 1.1rem;
        border-radius: 16px;
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.12);
        margin-bottom: 0.8rem;
    }
    .metric-card {
        padding: 0.9rem 1rem;
        border-radius: 14px;
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.12);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-card">
        <h1 style="margin:0 0 0.3rem 0; color:#ffffff;">🎯 Redrob Intelligent Candidate Ranking</h1>
        <p style="margin:0; color:#dce7ff; font-size:1.02rem;">
            A polished, explainable ranking experience for discovering the strongest-fit candidates.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="info-card">
        <strong>What this demo does</strong><br>
        It evaluates candidate profiles using skills, experience, education, engagement signals, and role fit to generate a ranked shortlist.
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.header("⚙️ Controls")
st.sidebar.markdown("Adjust the demo size and launch the ranking engine.")

candidates_file = "candidates.jsonl"
sample_size = st.sidebar.slider("Sample size", 100, 5000, 1000, step=100)
run_button = st.sidebar.button("🚀 Run Ranking", use_container_width=True)

if run_button:
    with st.spinner("Loading candidate profiles..."):
        candidates = CandidateExtractor.load_candidates(candidates_file)
        candidates = candidates[:sample_size]
        st.sidebar.success(f"Loaded {len(candidates)} candidates")

    with st.spinner("Ranking candidates..."):
        engine = RankingEngine(candidates_file)
        engine.candidates = candidates
        results = engine.rank_all()
        engine.save_submission("demo_submission.csv", results)
        st.sidebar.success("✅ Ranking complete")

    st.subheader("📊 Ranked Candidates")

    df = pd.DataFrame(results, columns=["Candidate ID", "Rank", "Score", "Reasoning"])
    df["Score"] = df["Score"].apply(lambda x: f"{x:.4f}")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown('<div class="metric-card"><b>Total Ranked</b><br><h3>' + str(len(results)) + '</h3></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="metric-card"><b>Top Score</b><br><h3>' + f"{results[0][2]:.4f}" + '</h3></div>', unsafe_allow_html=True)
    with col3:
        avg_score = sum(r[2] for r in results) / len(results) if results else 0.0
        st.markdown('<div class="metric-card"><b>Average Score</b><br><h3>' + f"{avg_score:.4f}" + '</h3></div>', unsafe_allow_html=True)
    with col4:
        min_score = results[-1][2] if results else 0.0
        st.markdown('<div class="metric-card"><b>Lowest Score</b><br><h3>' + f"{min_score:.4f}" + '</h3></div>', unsafe_allow_html=True)

    st.dataframe(df, use_container_width=True, height=550, hide_index=True)

    csv_data = df.to_csv(index=False)
    st.download_button(label="📥 Download CSV", data=csv_data, file_name="submission.csv", mime="text/csv")

st.markdown("---")

# Info tabs
tab1, tab2, tab3 = st.tabs(["📖 About", "🔍 Sample Data", "⚙️ How It Works"])

with tab1:
    st.markdown(
        """
        ### Challenge Overview

        Recruiters often miss strong candidates because keyword filters miss the full story behind a profile.
        This solution ranks candidates by combining multiple signals such as role relevance, skill depth, experience, and engagement.
        """
    )

with tab2:
    st.markdown("### Sample Candidate Profile")
    if Path("sample_candidates.json").exists():
        with open("sample_candidates.json", encoding="utf-8") as f:
            sample = json.load(f)
            if sample:
                st.json(sample[0])
    else:
        st.info("sample_candidates.json not found")

with tab3:
    st.markdown(
        """
        ### Ranking Algorithm

        1. **Skills Matching (30%)** – AI/ML core skills, proficiency, endorsement depth
        2. **Experience Relevance (30%)** – years of experience, current role fit, progression
        3. **Education Quality (10%)** – institution tier and academic profile
        4. **Engagement Signals (20%)** – response rate, profile activity, endorsements
        5. **Location & Availability (10%)** – role suitability and flexibility
        """
    )

st.markdown(
    """
    <div style="text-align:center; color:#dce7ff; padding-top:0.8rem;">
        <small>Redrob Hackathon 2026 | Intelligent Candidate Discovery & Ranking Challenge</small>
    </div>
    """,
    unsafe_allow_html=True,
)
