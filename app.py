import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.drone_agent.database import Database
from src.drone_agent.simulator import demo_records, simulate_session
from src.drone_agent.pipeline import process_observation
from src.drone_agent.rules import evaluate_rules
from src.drone_agent.video import process_uploaded_video

st.set_page_config(page_title="FlytBase | Drone Security Analyst", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
.metric-card {padding: 1rem; border: 1px solid rgba(128,128,128,.25); border-radius: 12px;}
.small-muted {color: #888; font-size: .85rem;}
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_db():
    return Database()

db = get_db()

st.title("🛡️ Drone Security Analyst")
st.caption("A rule-driven prototype for drone video, telemetry, frame indexing and security alerts.")

with st.sidebar:
    st.header("Control centre")
    st.write("**Data source**")
    mode = st.radio("Choose input", ["Demo simulation", "Upload video"], label_visibility="collapsed")
    st.divider()
    st.caption("Prototype mode: deterministic event rules; no Gemini or LLM dependency.")

if mode == "Demo simulation":
    st.subheader("Run a simulated monitoring session")
    st.write("Generate timestamped frame observations and matching drone telemetry, then process them through the same ingestion pipeline.")
    col_a, col_b = st.columns([1, 3])
    with col_a:
        if st.button("▶ Run demo session", type="primary", use_container_width=True):
            records = demo_records()
            for record in records:
                process_observation(db, record)
            st.session_state["last_run"] = datetime.now().isoformat()
            st.success(f"Processed {len(records)} simulated frames.")
    with col_b:
        st.info("The demo includes vehicle sightings, a person near the gate, a loitering sequence and telemetry changes.")
else:
    st.subheader("Upload and analyse a video")
    st.warning("Video inference runs on CPU in this Streamlit deployment. Large or long videos may exceed resource limits.")
    uploaded = st.file_uploader("Choose an MP4, MOV or AVI video", type=["mp4", "mov", "avi"])
    confidence = st.slider("Detection confidence", 0.10, 0.90, 0.35, 0.05)
    sample_every = st.slider("Analyse one frame every N seconds", 1, 10, 1)
    if uploaded and st.button("Analyse video", type="primary"):
        with st.spinner("Running object detection and indexing sampled frames..."):
            try:
                result = process_uploaded_video(db, uploaded, confidence, sample_every)
                st.success(f"Processed {result['frames']} frames; stored {result['detections']} detections.")
            except Exception as exc:
                st.error(f"Video processing failed: {exc}")

frames = db.fetch_frames(limit=1000)
events = db.fetch_events(limit=1000)
alerts = db.fetch_alerts(limit=1000)

st.divider()
st.subheader("Monitoring overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Indexed frames", db.count("frames"))
c2.metric("Object observations", db.count("observations"))
c3.metric("Detected events", db.count("events"))
c4.metric("Security alerts", db.count("alerts"))

tab1, tab2, tab3, tab4 = st.tabs(["Live activity", "Alerts", "Frame index", "Search"])

with tab1:
    st.markdown("#### Recent events")
    if events:
        df = pd.DataFrame(events)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No events yet. Run the demo session or upload a video.")
    st.markdown("#### Recent object observations")
    obs = db.fetch_observations(limit=100)
    if obs:
        st.dataframe(pd.DataFrame(obs), use_container_width=True, hide_index=True)
    else:
        st.info("No object observations recorded.")

with tab2:
    st.markdown("#### Alert feed")
    if alerts:
        adf = pd.DataFrame(alerts)
        st.dataframe(adf, use_container_width=True, hide_index=True)
        if st.button("Acknowledge all visible alerts"):
            db.acknowledge_all()
            st.rerun()
    else:
        st.success("No alerts currently recorded.")

with tab3:
    st.markdown("#### Frame-by-frame index")
    if frames:
        fdf = pd.DataFrame(frames)
        st.dataframe(fdf, use_container_width=True, hide_index=True)
    else:
        st.info("No indexed frames.")

with tab4:
    st.markdown("#### Search indexed observations")
    q1, q2 = st.columns(2)
    with q1:
        object_query = st.text_input("Object contains", placeholder="person, car, truck")
    with q2:
        location_query = st.text_input("Location contains", placeholder="main gate")
    if st.button("Search index"):
        results = db.search(object_query=object_query, location_query=location_query)
        if results:
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
        else:
            st.info("No matching indexed observations.")

st.divider()
st.caption("Prototype note: object labels from uploaded video are model predictions, not verified identities. Make decisions using corroborated evidence and review alerts before action.")
