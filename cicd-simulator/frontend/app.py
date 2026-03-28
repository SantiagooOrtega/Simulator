import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import streamlit as st
from models import PipelineConfig, PipelineStatus, StageStatus
from pipeline_engine import PipelineEngine, PipelineHistoryManager

# ── Page configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CI/CD Pipeline Simulator",
    page_icon="⚙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Syne:wght@400;600;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Syne', sans-serif;
    }

    .stApp {
        background-color: #0d1117;
        color: #e6edf3;
    }

    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #30363d;
    }

    h1, h2, h3 {
        font-family: 'Syne', sans-serif;
        font-weight: 800;
    }

    .pipeline-title {
        font-family: 'Syne', sans-serif;
        font-size: 2.4rem;
        font-weight: 800;
        color: #58a6ff;
        letter-spacing: -0.5px;
        margin-bottom: 0;
    }

    .pipeline-subtitle {
        color: #8b949e;
        font-size: 0.95rem;
        margin-top: 4px;
        margin-bottom: 2rem;
    }

    .metric-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }

    .metric-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 2rem;
        font-weight: 700;
        color: #58a6ff;
    }

    .metric-label {
        font-size: 0.8rem;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 4px;
    }

    .run-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.6rem;
        transition: border-color 0.2s;
    }

    .run-card:hover {
        border-color: #58a6ff;
    }

    .run-card.success {
        border-left: 4px solid #3fb950;
    }

    .run-card.failed {
        border-left: 4px solid #f85149;
    }

    .stage-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
        gap: 8px;
        margin: 1rem 0;
    }

    .stage-cell {
        border-radius: 8px;
        padding: 10px 8px;
        text-align: center;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
    }

    .stage-success {
        background: #1a2d1a;
        border: 1px solid #3fb950;
        color: #3fb950;
    }

    .stage-failed {
        background: #2d1a1a;
        border: 1px solid #f85149;
        color: #f85149;
    }

    .stage-skipped {
        background: #1c1f26;
        border: 1px solid #484f58;
        color: #484f58;
    }

    .stage-pending {
        background: #1c1f26;
        border: 1px solid #d29922;
        color: #d29922;
    }

    .log-block {
        background: #0d1117;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 1rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #8b949e;
        max-height: 200px;
        overflow-y: auto;
        line-height: 1.6;
    }

    .badge-success {
        background: #1a2d1a;
        color: #3fb950;
        border: 1px solid #3fb950;
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .badge-failed {
        background: #2d1a1a;
        color: #f85149;
        border: 1px solid #f85149;
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .stButton > button {
        background: #58a6ff;
        color: #0d1117;
        border: none;
        border-radius: 8px;
        font-family: 'Syne', sans-serif;
        font-weight: 700;
        font-size: 0.95rem;
        padding: 0.6rem 1.5rem;
        width: 100%;
        transition: background 0.2s, transform 0.1s;
    }

    .stButton > button:hover {
        background: #79c0ff;
        transform: translateY(-1px);
    }

    .stButton > button:active {
        transform: translateY(0);
    }

    div[data-testid="stSelectbox"] label,
    div[data-testid="stSlider"] label,
    div[data-testid="stMultiSelect"] label {
        color: #8b949e;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .separator {
        border: none;
        border-top: 1px solid #30363d;
        margin: 1.5rem 0;
    }

    [data-testid="stExpander"] {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Session state initialization ──────────────────────────────────────────────
if "history_manager" not in st.session_state:
    st.session_state.history_manager = PipelineHistoryManager()

if "engine" not in st.session_state:
    st.session_state.engine = PipelineEngine()

if "last_run" not in st.session_state:
    st.session_state.last_run = None

history_manager: PipelineHistoryManager = st.session_state.history_manager
engine: PipelineEngine = st.session_state.engine

# ── Available stage definitions ───────────────────────────────────────────────
ALL_STAGES = [
    "Checkout SCM",
    "Tool Install",
    "Pre-Config Pipeline",
    "Build Jar",
    "Build Image",
    "Push Artifacts",
    "Tag Docker Image",
    "Deploy",
    "Post Actions",
]

PRESET_PIPELINES = {
    "Completo (9 etapas)": ALL_STAGES,
    "Build y Test (4 etapas)": [
        "Checkout SCM",
        "Tool Install",
        "Build Jar",
        "Build Image",
    ],
    "Solo Deploy (3 etapas)": [
        "Checkout SCM",
        "Pre-Config Pipeline",
        "Deploy",
    ],
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        "<div style='font-family:Syne;font-weight:800;font-size:1.3rem;color:#58a6ff;'>"
        "CI/CD Simulator</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='color:#8b949e;font-size:0.8rem;margin-bottom:1.5rem;'>"
        "Simulador de Pipeline de Integración y Despliegue</div>",
        unsafe_allow_html=True,
    )

    st.markdown("#### Configurar Pipeline")

    pipeline_name = st.text_input("Nombre del pipeline", value="my-app-pipeline")
    branch = st.selectbox("Rama", ["main", "develop", "staging", "hotfix"])

    preset = st.selectbox("Preset de etapas", list(PRESET_PIPELINES.keys()))
    default_stages = PRESET_PIPELINES[preset]

    selected_stages = st.multiselect(
        "Etapas del pipeline",
        ALL_STAGES,
        default=default_stages,
    )

    fail_probability = st.slider(
        "Probabilidad de fallo (%)",
        min_value=0,
        max_value=80,
        value=15,
        step=5,
    ) / 100

    fail_fast = st.checkbox("Detener al primer fallo", value=True)

    st.markdown("<hr class='separator'>", unsafe_allow_html=True)

    run_clicked = st.button("Ejecutar Pipeline", use_container_width=True)

    if st.button("Limpiar historial", use_container_width=True):
        history_manager.clear()
        st.session_state.last_run = None
        st.rerun()

# ── Main content ──────────────────────────────────────────────────────────────
st.markdown(
    "<div class='pipeline-title'>Pipeline de Integracion y Despliegue</div>",
    unsafe_allow_html=True,
)
st.markdown(
    "<div class='pipeline-subtitle'>Simulador CI/CD — Construido con Python y Streamlit</div>",
    unsafe_allow_html=True,
)

# ── Metrics row ───────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

total_runs = history_manager.get_run_count()
success_rate = history_manager.get_success_rate()
avg_duration = history_manager.get_average_duration()
all_runs = history_manager.get_all_runs()
last_status = all_runs[0].status.value.upper() if all_runs else "N/A"

with col1:
    st.markdown(
        f"<div class='metric-card'>"
        f"<div class='metric-value'>{total_runs}</div>"
        f"<div class='metric-label'>Ejecuciones totales</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with col2:
    color = "#3fb950" if success_rate >= 70 else "#f85149"
    st.markdown(
        f"<div class='metric-card'>"
        f"<div class='metric-value' style='color:{color};'>{success_rate}%</div>"
        f"<div class='metric-label'>Tasa de exito</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with col3:
    st.markdown(
        f"<div class='metric-card'>"
        f"<div class='metric-value'>{avg_duration}s</div>"
        f"<div class='metric-label'>Duracion promedio</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with col4:
    status_color = "#3fb950" if last_status == "SUCCESS" else ("#f85149" if last_status == "FAILED" else "#8b949e")
    st.markdown(
        f"<div class='metric-card'>"
        f"<div class='metric-value' style='color:{status_color};font-size:1.3rem;'>{last_status}</div>"
        f"<div class='metric-label'>Ultimo estado</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.markdown("<hr class='separator'>", unsafe_allow_html=True)

# ── Run pipeline ──────────────────────────────────────────────────────────────
if run_clicked:
    if not selected_stages:
        st.error("Selecciona al menos una etapa para ejecutar el pipeline.")
    else:
        config = PipelineConfig(
            name=pipeline_name,
            description="Pipeline simulado",
            stages=selected_stages,
            branch=branch,
            fail_fast=fail_fast,
        )
        run_number = history_manager.get_run_count() + 1

        with st.spinner(f"Ejecutando pipeline #{run_number}..."):
            run = engine.run(config, run_number, fail_probability)

        history_manager.add_run(run)
        st.session_state.last_run = run
        st.rerun()

# ── Last run detail ───────────────────────────────────────────────────────────
if st.session_state.last_run:
    run = st.session_state.last_run
    is_success = run.status == PipelineStatus.SUCCESS
    status_badge = (
        "<span class='badge-success'>SUCCESS</span>"
        if is_success
        else "<span class='badge-failed'>FAILED</span>"
    )

    st.markdown(
        f"<div style='display:flex;align-items:center;gap:12px;margin-bottom:0.8rem;'>"
        f"<span style='font-family:Syne;font-size:1.2rem;font-weight:700;color:#e6edf3;'>"
        f"Ultima ejecucion — #{run.run_number}</span>"
        f"{status_badge}"
        f"<span style='color:#8b949e;font-size:0.85rem;font-family:JetBrains Mono,monospace;'>"
        f"{run.commit_hash[:7]} · {run.branch} · {run.total_duration_seconds:.1f}s"
        f"</span></div>",
        unsafe_allow_html=True,
    )

    # Stage grid
    stage_cells = ""
    for stage in run.stage_results:
        if stage.status == StageStatus.SUCCESS:
            css = "stage-success"
            icon = "✓"
            dur = f"{stage.duration_seconds:.0f}s"
        elif stage.status == StageStatus.FAILED:
            css = "stage-failed"
            icon = "✗"
            dur = f"{stage.duration_seconds:.0f}s"
        elif stage.status == StageStatus.SKIPPED:
            css = "stage-skipped"
            icon = "—"
            dur = "skip"
        else:
            css = "stage-pending"
            icon = "○"
            dur = "—"

        stage_cells += (
            f"<div class='stage-cell {css}'>"
            f"<div style='font-size:1.1rem;'>{icon}</div>"
            f"<div style='margin-top:4px;'>{stage.stage_name}</div>"
            f"<div style='color:#8b949e;margin-top:2px;'>{dur}</div>"
            f"</div>"
        )

    st.markdown(
        f"<div class='stage-grid'>{stage_cells}</div>",
        unsafe_allow_html=True,
    )

    # Stage logs expandable
    with st.expander("Ver logs detallados por etapa"):
        for stage in run.stage_results:
            if stage.status == StageStatus.SKIPPED:
                continue
            color = (
                "#3fb950"
                if stage.status == StageStatus.SUCCESS
                else "#f85149"
            )
            st.markdown(
                f"<div style='color:{color};font-family:Syne;font-weight:700;"
                f"font-size:0.9rem;margin-top:1rem;margin-bottom:4px;'>"
                f"{stage.stage_name} — {stage.duration_seconds:.1f}s</div>",
                unsafe_allow_html=True,
            )
            log_html = "<br>".join(
                f"<span style='color:#3fb950;'>$</span> {line}"
                for line in stage.logs
            )
            st.markdown(
                f"<div class='log-block'>{log_html}</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<hr class='separator'>", unsafe_allow_html=True)

# ── History table ─────────────────────────────────────────────────────────────
st.markdown(
    "<div style='font-family:Syne;font-weight:700;font-size:1.1rem;"
    "color:#e6edf3;margin-bottom:1rem;'>Historial de Ejecuciones</div>",
    unsafe_allow_html=True,
)

all_runs = history_manager.get_all_runs()

if not all_runs:
    st.markdown(
        "<div style='color:#8b949e;font-size:0.9rem;padding:1.5rem;"
        "background:#161b22;border:1px solid #30363d;border-radius:10px;"
        "text-align:center;'>Aun no hay ejecuciones. "
        "Configura y ejecuta tu primer pipeline.</div>",
        unsafe_allow_html=True,
    )
else:
    # Header row
    cols = st.columns([1, 2, 2, 2, 2, 2])
    headers = ["#", "Estado", "Rama", "Commit", "Duracion", "Etapas"]
    for col, header in zip(cols, headers):
        col.markdown(
            f"<div style='color:#8b949e;font-size:0.75rem;"
            f"text-transform:uppercase;letter-spacing:1px;'>{header}</div>",
            unsafe_allow_html=True,
        )

    for run in all_runs:
        is_success = run.status == PipelineStatus.SUCCESS
        border_color = "#3fb950" if is_success else "#f85149"
        status_text = "SUCCESS" if is_success else "FAILED"
        status_color = "#3fb950" if is_success else "#f85149"
        total_stages = len(run.stage_results)
        passed = sum(1 for s in run.stage_results if s.status == StageStatus.SUCCESS)

        cols = st.columns([1, 2, 2, 2, 2, 2])
        cols[0].markdown(
            f"<div style='font-family:JetBrains Mono,monospace;"
            f"color:#8b949e;padding:8px 0;'>#{run.run_number}</div>",
            unsafe_allow_html=True,
        )
        cols[1].markdown(
            f"<div style='color:{status_color};font-weight:700;"
            f"font-family:JetBrains Mono,monospace;padding:8px 0;'>{status_text}</div>",
            unsafe_allow_html=True,
        )
        cols[2].markdown(
            f"<div style='color:#e6edf3;padding:8px 0;'>{run.branch}</div>",
            unsafe_allow_html=True,
        )
        cols[3].markdown(
            f"<div style='font-family:JetBrains Mono,monospace;"
            f"color:#8b949e;padding:8px 0;'>{run.commit_hash[:7]}</div>",
            unsafe_allow_html=True,
        )
        cols[4].markdown(
            f"<div style='font-family:JetBrains Mono,monospace;"
            f"color:#e6edf3;padding:8px 0;'>{run.total_duration_seconds:.1f}s</div>",
            unsafe_allow_html=True,
        )
        cols[5].markdown(
            f"<div style='color:#8b949e;padding:8px 0;'>{passed}/{total_stages} OK</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<div style='border-bottom:1px solid #21262d;margin:0;'></div>",
            unsafe_allow_html=True,
        )
