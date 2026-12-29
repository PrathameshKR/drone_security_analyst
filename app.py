import os
import tempfile
from datetime import datetime, timezone
import streamlit as st
import pandas as pd

from src.drone_agent.database.connection import get_engine, init_db
from src.drone_agent.database.repositories import Repository
from src.drone_agent.pipeline import process_video
from src.drone_agent.simulator import run_demo
from src.drone_agent.clip.embedding_generator import get_encoder

st.set_page_config(page_title="FlytBase Drone Security Analyst", page_icon="🛡️", layout="wide")

@st.cache_resource
def services():
    engine = get_engine()
    init_db(engine)
    return engine, Repository(engine)

try:
    engine, repo = services()
except Exception as exc:
    st.error("Database connection failed. Check DATABASE_URL in Streamlit Secrets.")
    st.exception(exc)
    st.stop()

st.title("🛡️ Drone Security Analyst")
st.caption("Multi-object tracking · temporal event understanding · CLIP search · persistent evidence indexing")

with st.sidebar:
    st.header("Monitoring controls")
    mode = st.radio("Input mode", ["Demo simulation", "Upload video"])
    st.caption("Processing is a bounded job. Streamlit Community Cloud is not a continuous GPU worker.")

if mode == "Demo simulation":
    st.subheader("Run deterministic demonstration")
    st.write("Creates a reproducible multi-frame session with tracks, temporal events and evidence metadata.")
    if st.button("Run demo session", type="primary"):
        with st.spinner("Creating demo session..."):
            try:
                result = run_demo(repo)
                st.success(f"Demo completed: {result['frames']} frames, {result['tracks']} tracks, {result['events']} events.")
            except Exception as exc:
                st.exception(exc)
else:
    st.subheader("Upload surveillance video")
    uploaded = st.file_uploader("Video file", type=["mp4", "mov", "avi", "mkv"])
    col1, col2 = st.columns(2)
    with col1:
        sample_rate = st.number_input("Sample one frame every (seconds)", min_value=1, max_value=10, value=1)
    with col2:
        conf = st.slider("YOLO confidence", 0.10, 0.90, 0.35, 0.05)
    enable_clip = st.checkbox("Generate CLIP embeddings (slower)", value=False)
    if uploaded and st.button("Process video", type="primary"):
        with st.spinner("Processing video. Keep this page open until the job finishes."):
            try:
                result = process_video(repo, uploaded, int(sample_rate), float(conf), enable_clip)
                st.success(f"Processed {result['frames']} frames, {result['detections']} detections, {result['tracks']} tracks and {result['events']} events.")
            except Exception as exc:
                st.exception(exc)

st.divider()
stats = repo.stats()
cols = st.columns(5)
for col, key, label in zip(cols, ["frames","detections","tracks","events","alerts"],
                           ["Indexed frames","Detections","Tracks","Events","Alerts"]):
    col.metric(label, stats[key])

tabs = st.tabs(["Events & alerts", "Tracks", "Frame index", "Search"])
with tabs[0]:
    a,b = st.columns(2)
    with a:
        st.markdown("#### Events")
        events = repo.list_events(200)
        st.dataframe(pd.DataFrame(events), use_container_width=True, hide_index=True) if events else st.info("No events yet.")
    with b:
        st.markdown("#### Alerts")
        alerts = repo.list_alerts(200)
        st.dataframe(pd.DataFrame(alerts), use_container_width=True, hide_index=True) if alerts else st.info("No alerts yet.")
with tabs[1]:
    tracks = repo.list_tracks(300)
    st.dataframe(pd.DataFrame(tracks), use_container_width=True, hide_index=True) if tracks else st.info("No tracks yet.")
with tabs[2]:
    frames = repo.list_frames(300)
    st.dataframe(pd.DataFrame(frames), use_container_width=True, hide_index=True) if frames else st.info("No frames indexed.")
with tabs[3]:
    query = st.text_input("Search objects, events or frame descriptions")
    if st.button("Search"):
        results = repo.search(query)
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True) if results else st.info("No matches.")
    st.caption("Metadata search matches labels and descriptions. Semantic search compares a text query with stored CLIP frame embeddings.")
    if st.button("Semantic CLIP search") and query.strip():
        try:
            encoder = get_encoder()
            vector = encoder.encode_text([query.strip()])[0]
            semantic_results = repo.semantic_search(vector, 20)
            st.dataframe(pd.DataFrame(semantic_results), use_container_width=True, hide_index=True) if semantic_results else st.info("No CLIP embeddings found. Process a video with CLIP embeddings enabled.")
        except Exception as exc:
            st.error(f"CLIP search failed: {exc}")
