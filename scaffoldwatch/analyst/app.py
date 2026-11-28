"""Web app: screen a spectrum, ask questions, get tables, charts and analysis.

Start it with:  python -m scaffoldwatch.analyst app
"""
import dataclasses
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import altair as alt
import pandas as pd
import streamlit as st

from scaffoldwatch import guidance, library
from scaffoldwatch.analyst import charts, config, tables
from scaffoldwatch.analyst.session import Analyst, read_precursor

EXAMPLES = {
    "Carfentanil (measured)": ("carfentanil.txt", "Carfentanil"),
    "Alfentanil, a miss (measured)": ("alfentanil_missed.txt", "Alfentanil"),
    "Prallethrin, a false flag (measured)": ("prallethrin_false_flag.txt", None),
    "Isotonitazene (ILLUSTRATIVE, not measured)": ("isotonitazene_illustrative.txt", None),
}
SUGGESTIONS = ["Why was this sample flagged or not?", "Chart how close it is to each reference",
               "How reliable is this result? Show a table", "What should I do next?"]

st.set_page_config(page_title="ScaffoldWatch Analyst", layout="wide")


def draw(chart: charts.Chart):
    """Interactive version of a chart (hover for values)."""
    data = pd.DataFrame(chart.rows())
    st.markdown(f"**{chart.title}**")
    tips = [alt.Tooltip(field=c, type="nominal" if c == chart.x and chart.kind != "spectrum"
                        else "quantitative") for c in [chart.x, *chart.y]]
    base = alt.Chart(data)
    if chart.kind == "spectrum":
        plot = base.mark_rule(strokeWidth=2, color=charts.COLORS[0]).encode(
            x=alt.X(field=chart.x, type="quantitative", title=chart.x,
                    scale=alt.Scale(zero=False, padding=12)),
            y=alt.Y(field=chart.y[0], type="quantitative", title=chart.y[0]), tooltip=tips)
    else:
        long = data.melt(id_vars=[chart.x], value_vars=chart.y, var_name="measure",
                         value_name="value")
        category = dict(field=chart.x, type="nominal", sort=None, title=None,
                        axis=alt.Axis(labelLimit=260, labelAngle=0))
        value = dict(field="value", type="quantitative",
                     title=chart.y[0] if len(chart.y) == 1 else None)
        color = (alt.value(charts.COLORS[0]) if len(chart.y) == 1 else
                 alt.Color("measure:N", scale=alt.Scale(range=list(charts.COLORS)),
                           legend=alt.Legend(orient="top", title=None)))
        enc = dict(color=color, tooltip=[f"{chart.x}:N", "measure:N", "value:Q"])
        if chart.kind == "barh":
            enc.update(y=alt.Y(**category), x=alt.X(**value))
            if len(chart.y) > 1:
                enc["yOffset"] = "measure:N"
        else:
            enc.update(x=alt.X(**category), y=alt.Y(**value))
            if len(chart.y) > 1:
                enc["xOffset"] = "measure:N"
        plot = alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(**enc)
        if chart.kind == "barh":
            plot = plot.properties(height=alt.Step(24))
    st.altair_chart(plot, width="stretch")


def show_table(table: tables.Table, key: str):
    st.markdown(f"**{table.title}**")
    st.dataframe(pd.DataFrame(table.rows, columns=table.columns), hide_index=True,
                 width="stretch")
    st.caption(f"{table.note}  \nSource: {table.source}")
    st.download_button("Download CSV", table.to_csv(), f"{table.name}.csv", "text/csv",
                       key=f"csv-{key}")


def show_answer(answer, key: str):
    label = {"ai": f"AI analysis ({analyst.settings.model})",
             "offline": "Offline analysis (no AI model used)",
             "refused": "Not answered"}[answer.mode]
    st.caption(label)
    for w in answer.warnings:
        st.warning(w)
    st.markdown(answer.text)
    for chart in answer.charts:
        draw(chart)
    for n, table in enumerate(answer.tables):
        with st.expander(f"Table: {table.title}", expanded=len(table.rows) <= 12):
            show_table(table, f"{key}-{n}")
    if answer.passages:
        with st.expander("Passages searched"):
            for p in answer.passages:
                st.markdown(f"**[{p.id}] {p.title}** - {p.source}")


# --- sidebar: connection and sample ---------------------------------------------------
settings = config.load()
with st.sidebar:
    st.header("OpenAI connection")
    typed = st.text_input("API key", type="password",
                          placeholder="Loaded from your settings" if settings.api_key else "sk-...",
                          help="Kept in memory for this session only. It is not saved.")
    if typed:
        settings = dataclasses.replace(settings, api_key=typed.strip())
    model = st.text_input("Model", settings.model)
    settings = dataclasses.replace(settings, model=model.strip() or settings.model)
    use_ai = st.toggle("Use OpenAI", value=settings.ai_enabled, disabled=not settings.ai_enabled)
    if not use_ai:
        settings = dataclasses.replace(settings, api_key=None)

fingerprint = (hash(settings.api_key), settings.model)
if st.session_state.get("fingerprint") != fingerprint:
    old = st.session_state.get("analyst")
    try:
        new = Analyst(settings)
    except RuntimeError as exc:
        st.error(str(exc))
        new = Analyst(dataclasses.replace(settings, api_key=None))
    if old:
        new.samples, new.history, new.read = old.samples, old.history, old.read
    st.session_state.update(analyst=new, fingerprint=fingerprint)
    st.session_state.setdefault("chat", [])
analyst: Analyst = st.session_state.analyst

with st.sidebar:
    if analyst.ai_enabled:
        st.info("AI on: your questions, sample names, search passages and tables built from "
                "your sample are sent to OpenAI. Use no personal data. API use is billed to "
                "your OpenAI account.")
    else:
        st.info("Offline: nothing leaves this computer. Add a key for AI analysis.")

    st.header("Screen a spectrum")
    source = st.radio("Sample from", ["Example", "Upload files", "Paste peaks"])
    names = sorted({r["name"] for r, _ in library.load()})
    jobs, default_hold, precursor = [], None, None
    if source == "Example":
        choice = st.selectbox("Example", list(EXAMPLES))
        filename, default_hold = EXAMPLES[choice]
        text = (config.ROOT / "examples" / filename).read_text()
        jobs = [(choice, text)]
    elif source == "Upload files":
        files = st.file_uploader("Peak lists ('mz intensity' per line)", ["txt", "csv", "tsv"],
                                 accept_multiple_files=True)
        jobs = [(f.name, f.getvalue().decode("utf-8", "replace")) for f in files or []]
    else:
        name = st.text_input("Sample name", "my sample")
        text = st.text_area("Peaks ('mz intensity' per line)", height=160)
        jobs = [(name, text)] if text.strip() else []
    if source != "Example":
        precursor = st.number_input("Precursor [M+H]+ m/z (0 = read from file)", 0.0,
                                    step=0.0001, format="%.4f") or None
    options = ["none", *names]
    hold = st.selectbox("Hide a compound from the library", options,
                        index=options.index(default_hold or "none"),
                        key=f"hold-{source}-{default_hold}",
                        help="Imitates a molecule the library has never seen.")
    audience = st.selectbox("Write the alert for", list(guidance.AUDIENCES))
    if st.button("Screen spectrum", type="primary", width="stretch", disabled=not jobs):
        done = 0
        for name, text in jobs:
            try:
                analyst.screen(name, precursor or read_precursor(text), text,
                               None if hold == "none" else hold, audience)
                done += 1
            except ValueError as exc:
                st.error(f"{name}: {exc}")
        if done:
            st.session_state.pop("analysis", None)
    if st.button("Clear session", width="stretch"):
        analyst.clear()
        st.session_state.chat = []
        st.session_state.pop("analysis", None)

# --- main page ------------------------------------------------------------------------
st.title("ScaffoldWatch Analyst")
st.caption("Research prototype. A flag is a lead for an accredited laboratory. "
           "'No signal' never means a sample is safe.")
result_tab, analysis_tab, ask_tab = st.tabs(["Screening result", "Further analysis",
                                             "Ask questions"])

with result_tab:
    if not analyst.samples:
        st.markdown("Choose a sample in the sidebar and press **Screen spectrum**.")
    else:
        sample = analyst.samples[-1]
        r = sample.result
        families = ", ".join(f"{f['class']} ({f['support']})" for f in r["findings"])
        if families:
            st.warning(f"**Class signal:** {families}")
        else:
            st.info("**No signal found.** This does not mean the sample is safe.")
        a, b, c = st.columns(3)
        a.metric("Precursor m/z", r["precursor_mz"])
        b.metric("Peaks used", r["peaks_used"])
        c.metric("Families flagged", len(r["findings"]))
        show_table(tables.build("findings", analyst.samples), "findings")
        draw(charts.make_chart(tables.build("sample_peaks", analyst.samples)))
        if len(analyst.samples) > 1:
            show_table(tables.build("sample_summary", analyst.samples), "summary")
        with st.expander("Safety alert", expanded=True):
            st.text(r["alert"])
        st.caption(r["disclaimer"])

with analysis_tab:
    if not analyst.samples:
        st.markdown("Screen a sample first.")
    else:
        st.markdown(f"Latest sample: **{analyst.samples[-1].name}**")
        if st.button("Analyse this result", type="primary"):
            with st.spinner("Building tables, charts and analysis..."):
                st.session_state.analysis = analyst.analyze()
        if "analysis" in st.session_state:
            done = st.session_state.analysis
            show_answer(done, "analysis")
            report = "\n\n".join([done.text, *[t.to_markdown() for t in done.tables]])
            st.download_button("Download report (Markdown)", report, "analysis.md")

with ask_tab:
    st.markdown("Ask about the sample, the method or the test results. You can ask for a "
                "table or a chart.")
    picked = None
    for column, text in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
        if column.button(text, width="stretch"):
            picked = text
    for n, (question, answer) in enumerate(st.session_state.chat):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            show_answer(answer, f"chat{n}")
    question = st.chat_input("Type a question") or picked
    if question:
        with st.spinner("Working..."):
            st.session_state.chat.append((question, analyst.ask(question)))
        st.rerun()
