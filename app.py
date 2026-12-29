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
from src.drone_agent.telemetry import TELEMETRY_SCENARIOS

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
st.caption("Multi-object tracking · temporal event understanding · CLIP search · synchronized simulated telemetry")

with st.sidebar:
    st.header("Monitoring controls")
    mode = st.radio("Input mode", ["Demo simulation", "Upload video"])
    telemetry_scenario = st.selectbox(
        "Telemetry scenario",
        TELEMETRY_SCENARIOS,
        help="Inject a repeatable operational condition to demonstrate telemetry alerts.",
    )
    now_utc = datetime.now(timezone.utc)
    mission_date = st.date_input("Mission date (UTC)", value=now_utc.date())
    mission_time = st.time_input(
        "Mission start time (UTC)",
        value=now_utc.time().replace(tzinfo=None, second=0, microsecond=0),
    )
    mission_start_time = datetime.combine(
        mission_date, mission_time, tzinfo=timezone.utc
    )
    st.caption("Telemetry is synthetic, timestamp-aligned to sampled video frames, and stored with frame metadata.")
    st.caption("Processing is a bounded job. Streamlit Community Cloud is not a continuous GPU worker.")

if mode == "Demo simulation":
    st.subheader("Run deterministic demonstration")
    st.write("Creates a reproducible multi-frame session with tracks, temporal events, telemetry readings and safety alerts.")
    if st.button("Run demo session", type="primary"):
        with st.spinner("Creating demo session..."):
            try:
                result = run_demo(
                    repo,
                    telemetry_scenario=telemetry_scenario,
                    mission_start_time=mission_start_time,
                )
                st.session_state["active_session_id"] = result["session_id"]
                st.success(
                    f"Demo completed: {result['frames']} frames, {result['tracks']} tracks, "
                    f"{result['events']} events, {result['telemetry_records']} telemetry readings "
                    f"and {result['telemetry_alerts']} telemetry alerts."
                )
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
    enable_clip = st.checkbox("Generate and store CLIP embeddings (slower)", value=False)
    if uploaded and st.button("Process video", type="primary"):
        with st.spinner("Processing video. Keep this page open until the job finishes."):
            try:
                result = process_video(
                    repo,
                    uploaded,
                    int(sample_rate),
                    float(conf),
                    enable_clip,
                    telemetry_scenario=telemetry_scenario,
                    mission_start_time=mission_start_time,
                )
                st.session_state["active_session_id"] = result["session_id"]
                st.success(
                    f"Processed {result['frames']} frames, {result['detections']} detections, "
                    f"{result['tracks']} tracks, {result['events']} events, "
                    f"{result['telemetry_records']} telemetry readings and "
                    f"{result['telemetry_alerts']} telemetry alerts."
                )
            except Exception as exc:
                st.exception(exc)

st.divider()
stats = repo.stats()
cols = st.columns(5)
for col, key, label in zip(cols, ["frames", "detections", "tracks", "events", "alerts"],
                           ["Indexed frames", "Detections", "Tracks", "Events", "Alerts"]):
    col.metric(label, stats[key])

tabs = st.tabs(["Events & alerts", "Tracks", "Frame index", "Telemetry", "Search"])
with tabs[0]:
    a, b = st.columns(2)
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
    st.markdown("#### Simulated drone telemetry")
    active_session_id = st.session_state.get("active_session_id")
    readings = repo.list_telemetry(session_id=active_session_id, limit=500)
    if not readings:
        st.info("No telemetry readings yet. Run a demo session or process a video; telemetry is generated for every sampled frame.")
    else:
        latest = readings[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Battery", f"{latest['battery_pct']:.1f}%")
        m2.metric("Altitude", f"{latest['altitude_m']:.1f} m")
        m3.metric("GPS", latest["gps_status"].title())
        m4.metric("Geofence", latest["geofence_status"].title())

        telemetry_df = pd.DataFrame(readings).sort_values("timestamp")
        chart_df = telemetry_df.set_index("timestamp")[["battery_pct", "altitude_m"]]
        st.markdown("**Battery and altitude over the mission**")
        st.line_chart(chart_df, use_container_width=True)
        st.markdown("**Timestamped telemetry history**")
        visible_columns = [
            "timestamp", "elapsed_seconds", "latitude", "longitude",
            "altitude_m", "speed_mps", "heading_deg", "battery_pct",
            "gps_status", "gps_satellites", "flight_status",
            "geofence_status", "distance_from_home_m", "location_zone", "scenario",
        ]
        st.dataframe(
            telemetry_df[visible_columns],
            use_container_width=True,
            hide_index=True,
        )
        st.caption("All readings in this panel are simulated. They are joined to the frame index by session and timestamp.")

with tabs[4]:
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
