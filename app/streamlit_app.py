"""
streamlit_app.py - Streamlit interface for the Thrashing / Working-Set simulator.

The reasoning (working-set sizes, total demand D, thrashing test D > m) is done
by the C program build/wset. This file only collects the input, calls the
program with --csv, and draws the results. The highlighted window in the
"Window Inspector" tab is drawn here for display, and is cross-checked
against the number the C program returned.

Run from the repository root:  streamlit run app/streamlit_app.py
"""
import io
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "build" / "wset"
MAX_PROCS = 8
COLORS = ["#7C5CFF", "#1FB6FF", "#2EE6A6", "#FFB84D",
          "#FF6B9A", "#B58CFF", "#6EE7F9", "#C6F26B"]
RED = "#FF4D6D"

# Preset scenarios: (delta, frames, [reference strings]).
PRESETS = {
    "💻 Student laptop (Chrome + VS Code + Zoom)": (5, 8, [
        "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15",
        "20 21 22 20 23 24 20 25 26 20 27 28",
        "40 41 42 43 40 41 42 43 40 41 42 43"],
        ["Chrome", "VS Code", "Zoom"]),
    "🎮 Gaming PC (smooth)": (4, 9, [
        "1 2 3 1 2 3 1 2 3 1 2 3 1 2 3",
        "10 10 11 10 10 11 10 10 11 10 10 11",
        "20 21 20 21 20 21 20 21 20 21"],
        ["Game", "Discord", "Spotify"]),
    "Thrashing (overloaded)": (5, 6, [
        "1 2 3 4 5 6 7 8 9 10 11 12",
        "20 21 22 23 24 25 26 27 28 29 30 31",
        "1 2 3 1 2 3 1 2 3 1 2 3"]),
    "Healthy system (good locality)": (4, 10, [
        "1 2 1 2 3 1 2 1 2 3 1 2 1 2 3",
        "5 5 6 5 5 6 5 5 6 5 5 6 5 5 6",
        "9 9 9 10 9 9 9 10 9 9 9 10 9 9 9"]),
    "Boundary (D equals frames)": (3, 3, ["1 2 3 1 2 3 1 2 3"]),
}

st.set_page_config(page_title="Thrashing and Working-Set Lab",
                   page_icon="🧠", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1250px;}
.hero {padding: 1.7rem 2rem; border-radius: 20px; margin-bottom: 1.2rem;
       background: linear-gradient(120deg, #5b3df5 0%, #1fb6ff 100%);
       box-shadow: 0 10px 40px rgba(91,61,245,.35);}
.hero h1 {margin: 0; font-size: 2.1rem; color: #fff;}
.hero p {margin: .35rem 0 0; color: #e9f4ff; font-size: 1.02rem;}
.badge {display:inline-block; padding: 3px 11px; margin: 10px 6px 0 0;
        border-radius: 999px; background: rgba(255,255,255,.18);
        color: #fff; font-size: .78rem; letter-spacing: .04em;}
.kpi {background: #131A33; border: 1px solid #232c52; border-radius: 16px;
      padding: 1rem 1.2rem; height: 100%;}
.kpi .l {color: #8f9bc7; font-size: .74rem; text-transform: uppercase;
         letter-spacing: .09em;}
.kpi .v {font-size: 1.85rem; font-weight: 700; margin-top: .15rem;}
.kpi .s {color: #8f9bc7; font-size: .82rem;}
.chip {display: inline-block; min-width: 34px; text-align: center;
       padding: 4px 9px; margin: 3px 2px; border-radius: 9px;
       font-family: monospace; font-size: .92rem;}
.chip.past {background: #1b2347; color: #6b77a5;}
.chip.future {border: 1px dashed #2b3563; color: #3f4a78;}
</style>
""", unsafe_allow_html=True)


def ensure_binary():
    """Build the C program with make if build/wset does not exist yet."""
    if not BIN.exists():
        subprocess.run(["make"], cwd=ROOT, capture_output=True, text=True)
    return BIN.exists()


def run_c(delta, frames, ref_strings):
    """Call the C program on one configuration.

    Returns (DataFrame, None) on success or (None, error text) on failure.
    The input is written to a temporary file in the same format as data/*.txt.
    """
    lines = [f"delta {delta}", f"frames {frames}"]
    for i, text in enumerate(ref_strings, start=1):
        clean = " ".join(text.replace(",", " ").split())
        lines.append(f"process {i} {clean}")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tmp:
        tmp.write("\n".join(lines) + "\n")
        path = tmp.name
    try:
        res = subprocess.run([str(BIN), "--csv", path],
                             capture_output=True, text=True, timeout=20)
    finally:
        Path(path).unlink(missing_ok=True)
    if res.returncode != 0:
        msg = res.stderr.strip().replace(path, "your input")
        return None, msg or "The C program failed."
    return pd.read_csv(io.StringIO(res.stdout)), None


@st.cache_data(show_spinner=False)
def delta_sweep(frames, ref_strings, max_delta):
    """Run the C program for delta = 1..max_delta (peak demand, thrash steps)."""
    rows = []
    for d in range(1, max_delta + 1):
        df, err = run_c(d, frames, list(ref_strings))
        if err:
            return None
        rows.append({"delta": d, "peak_demand": int(df["D"].max()),
                     "thrashing_steps": int(df["thrashing"].sum())})
    return pd.DataFrame(rows)


def load_preset():
    """Copy the chosen preset into the widget state (selectbox callback)."""
    delta, frames, refs, *rest = PRESETS[st.session_state["preset"]]
    st.session_state["names"] = rest[0] if rest else []
    st.session_state["delta"] = delta
    st.session_state["frames"] = frames
    st.session_state["nprocs"] = len(refs)
    for i in range(MAX_PROCS):
        st.session_state[f"p{i}"] = refs[i] if i < len(refs) else ""


def thrash_runs(df):
    """Return (start, end) time ranges where thrashing == 1."""
    runs, start = [], None
    for t, flag in zip(df["t"], df["thrashing"]):
        if flag and start is None:
            start = t
        if not flag and start is not None:
            runs.append((start, t - 1))
            start = None
    if start is not None:
        runs.append((start, int(df["t"].iloc[-1])))
    return runs


def pname(i):
    """Display name of process i (preset name, else P1, P2, ...)."""
    names = st.session_state.get("names", [])
    return names[i] if i < len(names) else f"P{i + 1}"


def set_frames(n):
    """Button callback: set the frames slider to n."""
    st.session_state["frames"] = n


def kpi(label, value, sub, color="#E8ECF8"):
    st.markdown(f'<div class="kpi"><div class="l">{label}</div>'
                f'<div class="v" style="color:{color}">{value}</div>'
                f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- start up
if not ensure_binary():
    st.error("Could not build the C program. Run `make` in the repository root "
             "and check for errors, then reload this page.")
    st.stop()
if "delta" not in st.session_state:
    st.session_state["preset"] = "💻 Student laptop (Chrome + VS Code + Zoom)"
    load_preset()

# ----------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("## ⚙️ Simulation setup")
    st.selectbox("Scenario", list(PRESETS), key="preset", on_change=load_preset)
    st.slider("Window size  Δ", 1, 20, key="delta",
              help="How many recent references define the working set.")
    st.slider("Available frames  m", 1, 40, key="frames",
              help="Physical memory frames shared by all processes.")
    st.slider("Number of processes", 1, MAX_PROCS, key="nprocs")
    st.markdown("**Page reference strings**")
    for i in range(st.session_state["nprocs"]):
        st.text_input(f"{pname(i)} (process {i + 1})", key=f"p{i}",
                      help="Page numbers separated by spaces or commas.")
    st.caption("Results update instantly. The C program checks the input and "
               "reports any problem.")

delta = st.session_state["delta"]
frames = st.session_state["frames"]
refs_text = [st.session_state[f"p{i}"] for i in range(st.session_state["nprocs"])]

# -------------------------------------------------------------------- hero
st.markdown("""
<div class="hero">
  <h1>🧠 Thrashing &amp; Working-Set Lab</h1>
  <p>See when processes demand more memory than the system has, and how the
     working-set window Δ tells us before the system collapses.</p>
  <span class="badge">CS-330 Operating Systems</span>
  <span class="badge">C simulation engine</span>
  <span class="badge">Streamlit interface</span>
</div>
""", unsafe_allow_html=True)

df, err = run_c(delta, frames, refs_text)
if err:
    st.error(f"⚠️ {err}")
    st.info("Fix the input in the sidebar (page numbers must be whole "
            "numbers, not negative, and every process needs at least one).")
    st.stop()

nproc = len(refs_text)
steps = len(df)
n_thrash = int(df["thrashing"].sum())
peak = int(df["D"].max())
first = df.loc[df["thrashing"] == 1, "t"]
is_thrashing = n_thrash > 0

c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi("System status", "THRASHING" if is_thrashing else "STABLE",
        f"first at t = {int(first.iloc[0])}" if is_thrashing else "D never exceeded m",
        RED if is_thrashing else "#2EE6A6")
with c2:
    kpi("Peak demand D", peak, f"available frames m = {frames}",
        RED if peak > frames else "#E8ECF8")
with c3:
    kpi("Thrashing steps", f"{n_thrash} / {steps}",
        f"{100 * n_thrash / steps:.0f}% of the run")
with c4:
    kpi("Frames needed", peak,
        f"add {peak - frames} more frames to fix" if peak > frames
        else "your memory is enough",
        "#FFB84D" if peak > frames else "#2EE6A6")

st.write("")
if is_thrashing:
    means = {pname(i): df[df.columns[1 + i]].mean() for i in range(nproc)}
    hungry = max(means, key=means.get)
    with st.container(border=True):
        st.markdown("### 🛠️ How to fix this thrashing")
        st.markdown(
            f"1. **Add memory:** at least **{peak}** frames are needed "
            f"(you have {frames}).\n"
            f"2. **Run fewer programs:** close or suspend **{hungry}**, it "
            "needs the most frames on average.\n"
            "3. **Improve locality:** programs that reuse the same pages "
            "have smaller working sets.")
        st.button(f"✅ Try fix 1: set frames = {min(peak, 40)}",
                  on_click=set_frames, args=(min(peak, 40),))
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📈 Timeline", "🔍 Window Inspector", "🧪 Delta Sweep", "📄 Data", "📘 How it works"])

# ---------------------------------------------------------------- timeline
with tab1:
    fig = go.Figure()
    for i in range(nproc):
        col = df.columns[1 + i]
        fig.add_trace(go.Scatter(
            x=df["t"], y=df[col], name=pname(i), mode="lines", stackgroup="wss",
            line=dict(width=1.5, color=COLORS[i % len(COLORS)]),
            hovertemplate=f"{pname(i)}: %{{y}} pages<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=df["t"], y=[frames] * steps, name=f"frames m = {frames}", mode="lines",
        line=dict(color=RED, width=2.5, dash="dash"), hoverinfo="skip"))
    for a, b in thrash_runs(df):
        fig.add_vrect(x0=a - 0.5, x1=b + 0.5, fillcolor=RED, opacity=0.13,
                      line_width=0)
    fig.update_layout(
        template="plotly_dark", height=430, margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        title="Working-set size of each process (stacked = total demand D)",
        xaxis_title="time step t (reference number)",
        yaxis_title="pages in working set",
        legend=dict(orientation="h", y=-0.2), hovermode="x unified")
    st.plotly_chart(fig, width="stretch")
    if is_thrashing:
        st.error("The red zones are where total demand D is above the frames m: "
                 "processes keep taking each other's pages, so page faults "
                 "explode and the CPU waits for the disk.")
    else:
        st.success("Total demand D stays at or below m, so every working set "
                   "fits in memory.")

# --------------------------------------------------------------- inspector
with tab2:
    st.markdown("Move the slider to see the window **Δ** slide over each "
                "reference string. Coloured pages are the working set.")
    t = st.slider("Time step t", 0, steps - 1, min(steps - 1, delta), key="t_sel")
    row = df.iloc[t]
    start = max(0, t - delta + 1)
    all_ok = True
    for i, text in enumerate(refs_text):
        pages = text.replace(",", " ").split()
        col = df.columns[1 + i]
        chips = []
        for idx, page in enumerate(pages):
            if idx > t:
                cls, style = "chip future", ""
            elif idx >= start:
                cls = "chip"
                style = f"background:{COLORS[i % len(COLORS)]};color:#0B1020;font-weight:700;"
            else:
                cls, style = "chip past", ""
            chips.append(f'<span class="{cls}" style="{style}">{page}</span>')
        in_window = set(pages[start:t + 1]) if t < len(pages) else set()
        shown = len(in_window) if t < len(pages) else 0
        all_ok = all_ok and shown == int(row[col])
        st.markdown(f"**{pname(i)}**  ·  working set size = **{int(row[col])}**")
        st.markdown("".join(chips), unsafe_allow_html=True)
    st.write("")
    d_now = int(row["D"])
    st.progress(min(d_now / frames, 1.0),
                text=f"Demand D = {d_now} of {frames} frames")
    if d_now > frames:
        st.error(f"At t = {t}: D = {d_now} > m = {frames} → THRASHING")
    else:
        st.success(f"At t = {t}: D = {d_now} ≤ m = {frames} → OK")
    st.caption("✅ Highlighted window matches the C program's result."
               if all_ok else
               "⚠️ Display and C result differ for this step; check the input.")

# ------------------------------------------------------------------- sweep
with tab3:
    st.markdown("How does the window size **Δ** change the picture? The C "
                "program is run again for every Δ from 1 upward.")
    longest = max(len(s.replace(",", " ").split()) for s in refs_text)
    max_d = min(longest, 20)
    sweep = delta_sweep(frames, tuple(refs_text), max_d)
    if sweep is None:
        st.warning("Could not run the sweep for this input.")
    else:
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=sweep["delta"], y=sweep["thrashing_steps"],
                              name="thrashing steps",
                              marker_color="rgba(124,92,255,.55)", yaxis="y2"))
        fig2.add_trace(go.Scatter(x=sweep["delta"], y=sweep["peak_demand"],
                                  name="peak demand D", mode="lines+markers",
                                  line=dict(color="#1FB6FF", width=3)))
        fig2.add_trace(go.Scatter(x=sweep["delta"], y=[frames] * len(sweep),
                                  name=f"frames m = {frames}", mode="lines",
                                  line=dict(color=RED, dash="dash", width=2)))
        fig2.add_vline(x=delta, line_dash="dot", line_color="#8f9bc7",
                       annotation_text="current Δ")
        fig2.update_layout(
            template="plotly_dark", height=420,
            margin=dict(l=10, r=10, t=40, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            title="Effect of the window size Δ",
            xaxis_title="window size Δ", yaxis_title="peak demand D (pages)",
            yaxis2=dict(title="thrashing steps", overlaying="y", side="right",
                        showgrid=False),
            legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig2, width="stretch")
        st.caption("A larger Δ remembers more pages, so the demand D grows. "
                   "If Δ is too small the working set is underestimated; if it "
                   "is too large it overestimates and wastes memory.")

# -------------------------------------------------------------------- data
with tab4:
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button("⬇️ Download results as CSV", df.to_csv(index=False),
                       file_name="working_set_results.csv", mime="text/csv")

# ------------------------------------------------------------------- guide
with tab5:
    st.markdown(f"""
### The idea in four lines
1. **Working set** WS(t, Δ): the distinct pages a process referenced in its last Δ references.
2. **WSS** = size of that set (how many frames the process needs right now).
3. **Total demand** D = sum of the WSS of all processes.
4. If **D > m** (available frames) the system is **thrashing**: it spends more time swapping pages than running.

### What this program does
- `src/wset.c` (C): computes WSS for every process at every time step, then D and the thrashing flag.
- `src/main.c` (C): reads the input file and prints a table or CSV.
- `app/streamlit_app.py` (Python): collects your input, runs the C program with `--csv`, and draws the charts.

**Your current setup:** Δ = {delta}, m = {frames}, {nproc} process(es), {steps} time steps.

*Reference: A. Silberschatz et al., Operating System Concepts, Virtual-Memory chapter
(sections on Thrashing and the Working-Set Model).*
""")
