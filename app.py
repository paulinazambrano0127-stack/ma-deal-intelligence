"""M&A Deal Intelligence & AI Evaluation - Streamlit + Supabase.

Run locally:  streamlit run app.py
"""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import ai_eval, db, diligence, insights, memo, ui, valuation
from src.ui import CHARCOAL, GREY, INK, MIST, PAPER, SILVER

st.set_page_config(page_title="M&A Deal Intelligence & AI Evaluation", layout="wide")
ui.inject()

URL = st.secrets["SUPABASE_URL"]
KEY = st.secrets["SUPABASE_KEY"]
DEMO_EMAIL = st.secrets.get("DEMO_EMAIL", "")
DEMO_PASSWORD = st.secrets.get("DEMO_PASSWORD", "")

AGENT_COLORS = {insights.BASELINE: SILVER, insights.CANDIDATE: INK}
FAILURE_COLORS = [INK, CHARCOAL, GREY, SILVER]
LABELS = {
    "target_id": "ID", "company": "Company", "sector": "Sector", "stage": "Stage", "deal_type": "Deal type",
    "hq_country": "HQ", "revenue_ltm_musd": "Revenue LTM ($m)", "revenue_growth_pct": "Growth %",
    "ebitda_margin_pct": "EBITDA margin %", "rule_of_40": "Rule of 40", "asking_ev_musd": "Asking EV ($m)",
    "ev_mid": "Fair EV ($m)", "price_gap_pct": "Price gap %", "risk_score": "Risk (1-5)",
    "red_flag_count": "Red flags", "attractiveness": "Score", "implied_multiple": "EV/Revenue",
    "case_id": "Case", "agent": "Agent", "task_type": "Task", "difficulty": "Difficulty",
    "prompt_summary": "Prompt", "expected_value_musd": "Expected ($m)", "agent_value_musd": "Agent ($m)",
    "error_pct": "Error %", "risk_coverage_pct": "Risk coverage %", "reasoning_score": "Reasoning (1-5)",
    "hallucination": "Hallucination", "passed": "Passed", "failure_mode": "Failure mode", "grader_notes": "Grader notes",
}


def table(data, **kwargs):
    st.dataframe(data.rename(columns=LABELS), hide_index=True, width="stretch", **kwargs)


def chart(fig, height=None):
    fig.update_layout(legend_title_text="")
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


if "client" not in st.session_state:
    st.session_state.client = db.create_db_client(URL, KEY)
    st.session_state.user = None


# ------------------------------------------------------------------ login
def login_page():
    left, right = st.columns([1.3, 1], gap="large")
    with left:
        ui.hero("Corporate development / AI evaluation",
                "Deal intelligence, measured. AI agents, evaluated.",
                "Screen acquisition targets, value them, surface diligence risks, and benchmark AI agents on "
                "real corporate-finance workflows before they touch a deal.",
                ["Comps + DCF", "Due diligence", "IC memo", "Agent benchmark"])
    with right:
        st.markdown('<div style="height:2.2rem"></div><div class="m-eyebrow">Sign in</div>', unsafe_allow_html=True)
        st.markdown("### Access the workbench")
        if DEMO_EMAIL:
            st.caption(f"Demo account: {DEMO_EMAIL} / {DEMO_PASSWORD}")
        with st.form("login"):
            email = st.text_input("Email", value=DEMO_EMAIL)
            password = st.text_input("Password", type="password", value=DEMO_PASSWORD)
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            try:
                session = db.sign_in(st.session_state.client, email, password)
                st.session_state.user = session.user.email
                st.rerun()
            except Exception as e:
                st.error(f"Could not sign in: {e}")


@st.cache_data(ttl=300, show_spinner="Loading deal data…")
def load_data(_client, user: str):
    targets = diligence.enrich_targets(insights.targets_frame(db.fetch_targets(_client)))
    cases = ai_eval.grade(ai_eval.cases_frame(db.fetch_eval_cases(_client)))
    return targets, cases


def fmt(v, suffix="", prefix=""):
    return "—" if v is None else f"{prefix}{v:,}{suffix}"


# ------------------------------------------------------------------ dashboard
def dashboard_page():
    client = st.session_state.client
    targets, cases = load_data(client, st.session_state.user)

    with st.sidebar:
        st.markdown('<div class="m-eyebrow">Workbench</div>', unsafe_allow_html=True)
        st.write(st.session_state.user)
        if st.button("Sign out"):
            client.auth.sign_out()
            st.session_state.clear()
            st.cache_data.clear()
            st.rerun()
        st.header("Deal filters")
        sectors = st.multiselect("Sector", sorted(targets["sector"].unique()) if len(targets) else [])
        st.header("AI evaluation filters")
        tasks = st.multiselect("Task type", ai_eval.TASK_TYPES)
        levels = st.multiselect("Difficulty", ai_eval.DIFFICULTY_ORDER)
        st.caption("Leave empty to include everything.")

    ui.hero("Corporate development / AI evaluation", "M&A Deal Intelligence & AI Evaluation",
            "Fictional technology targets and synthetic evaluation cases, built to demonstrate corporate "
            "development analysis and the design of benchmarks for AI agents in finance.",
            ["24 targets", "5 sectors", "60 test cases", "2 agent versions"])

    if targets.empty and cases.empty:
        st.warning("No data yet. Run `sql/seed.sql` in the Supabase SQL Editor to load demo data.")
        return

    t = targets[targets["sector"].isin(sectors)] if sectors else targets
    c = cases
    if tasks:
        c = c[c["task_type"].isin(tasks)]
    if levels:
        c = c[c["difficulty"].isin(levels)]

    dk, ak = insights.deal_kpis(t), insights.ai_kpis(c)
    delta = ("" if ak["candidate_pass_pct"] is None or ak["baseline_pass_pct"] is None
             else f"{ak['candidate_pass_pct'] - ak['baseline_pass_pct']:+.0f} pts vs baseline")
    ui.kpi_grid([
        ("Active targets", fmt(dk["active_targets"]), "Screening to signed"),
        ("In diligence", fmt(dk["in_due_diligence"]), "Open workstreams"),
        ("Pipeline EV", fmt(round(dk["pipeline_asking_ev_musd"] / 1000, 1), "bn", "$"), "Seller asking prices"),
        ("Median multiple", fmt(dk["median_multiple"], "x"), "EV / LTM revenue"),
        ("Overpriced", fmt(dk["overpriced_targets"]), "> 30% above fair value"),
        ("Agent pass rate", fmt(ak["candidate_pass_pct"], "%"), delta),
    ])

    ui.section("00", "Key insights", "Generated from the data")
    ui.insight_grid([("Deal pipeline", insights.deal_insights(t)),
                     ("AI evaluation", insights.ai_insights(c))])

    st.markdown("<div style='height:1.6rem'></div>", unsafe_allow_html=True)
    tabs = st.tabs(["01 Screening", "02 Valuation", "03 Deep-dive", "04 Diligence", "05 AI evaluation"])
    with tabs[0]:
        screening_tab(t)
    with tabs[1]:
        valuation_tab(t)
    with tabs[2]:
        deep_dive_tab(t)
    with tabs[3]:
        risk_tab(t)
    with tabs[4]:
        ai_tab(c)

    ui.footer("M&A Deal Intelligence & AI Evaluation", "Synthetic data for demonstration")


# ------------------------------------------------------------------ tabs
def screening_tab(t):
    active = t[t["stage"].isin(diligence.ACTIVE_STAGES)]
    fair = active[active["price_gap_pct"] <= diligence.PREMIUM_LIMIT_PCT]
    top = fair.sort_values("attractiveness", ascending=False).head(3)
    ui.section("01", "Top opportunities", "Active, reasonably priced, ranked by score")
    if len(top):
        ui.deal_cards([r for _, r in top.iterrows()])

    ui.section("01.1", "Pipeline", "Targets by stage")
    pipe = diligence.pipeline_summary(t)
    pipe["shade"] = ["active" if s in diligence.ACTIVE_STAGES else "inactive" for s in pipe["stage"]]
    fig = px.bar(pipe, x="stage", y="targets", text="targets", color="shade",
                 color_discrete_map={"active": INK, "inactive": SILVER}, hover_data={"asking_ev_musd": ":,.0f"})
    fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="Targets")
    fig.update_traces(textposition="outside", textfont={"family": ui.MONO})
    chart(fig, 320)

    ui.section("01.2", "Screening ranking",
               "Score = fit 30% + quality 25% + valuation 20% + risk 25%")
    view = t.sort_values("attractiveness", ascending=False)[
        ["company", "stage", "attractiveness", "price_gap_pct", "risk_score", "red_flag_count", "sector",
         "revenue_ltm_musd", "revenue_growth_pct", "ebitda_margin_pct", "rule_of_40", "asking_ev_musd", "ev_mid"]]
    table(view, column_config={"Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100,
                                                                        format="%.0f", color=INK)})
    st.download_button("Download screening (CSV)", view.to_csv(index=False), "screening.csv", "text/csv")


def valuation_tab(t):
    active = t[t["stage"].isin(diligence.ACTIVE_STAGES)].sort_values("ev_mid")
    if active.empty:
        st.info("No active targets for the selected filters.")
        return
    ui.section("02", "Price vs value", "Comps-based fair value range against the seller's ask")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=active["company"], x=active["ev_high"] - active["ev_low"], base=active["ev_low"],
                         orientation="h", marker_color=MIST, marker_line={"color": GREY, "width": 1},
                         name="Fair value range"))
    fig.add_trace(go.Scatter(y=active["company"], x=active["ev_mid"], mode="markers", name="Fair value mid",
                             marker={"color": GREY, "size": 9, "symbol": "line-ns-open", "line": {"width": 2}}))
    fig.add_trace(go.Scatter(y=active["company"], x=active["asking_ev_musd"], mode="markers", name="Asking price",
                             marker={"color": INK, "size": 10, "symbol": "diamond"}))
    fig.update_layout(xaxis_title="Enterprise value (USD m)", legend_orientation="h", legend_y=1.06, bargap=0.45)
    chart(fig, 34 * len(active) + 130)

    ui.section("02.1", "Quality drives valuation", "Rule of 40 vs implied EV / revenue, sized by revenue")
    fig2 = px.scatter(t, x="rule_of_40", y="implied_multiple", symbol="sector", size="revenue_ltm_musd",
                      hover_name="company", color_discrete_sequence=[INK])
    fig2.update_traces(marker={"line": {"color": PAPER, "width": 1}, "opacity": 0.85})
    fig2.add_vline(x=40, line_dash="dot", line_color=GREY, annotation_text="Rule of 40",
                   annotation_font={"family": ui.MONO, "size": 10, "color": GREY})
    fig2.update_layout(xaxis_title="Rule of 40 (growth % + EBITDA margin %)", yaxis_title="EV / LTM revenue (x)",
                       legend_orientation="h", legend_y=-0.2)
    chart(fig2, 460)
    with st.expander("Methodology"):
        st.markdown(
            "Each sector has a base EV/Revenue multiple, adjusted by **+2% per point of Rule of 40 above 40** "
            "(bounded between 0.4x and 2x the base). The fair value range is the adjusted multiple x LTM revenue "
            "+/- 15%. See `docs/valuation-methodology.md`.")
        st.table({"Sector": list(valuation.SECTOR_BASE_MULTIPLE),
                  "Base EV/Revenue": [f"{m:.1f}x" for m in valuation.SECTOR_BASE_MULTIPLE.values()]})


def deep_dive_tab(t):
    if t.empty:
        st.info("No targets for the selected filters.")
        return
    ranked = t.assign(active=t["stage"].isin(diligence.ACTIVE_STAGES)).sort_values(
        ["active", "attractiveness"], ascending=[False, False])
    company = st.selectbox("Target (active pipeline first, by screening score)", ranked["company"])
    r = t[t["company"] == company].iloc[0]

    ui.kpi_grid([
        ("Revenue LTM", f"${r['revenue_ltm_musd']:.1f}m", r["sector"]),
        ("Growth", f"{r['revenue_growth_pct']:.0f}%", "Year over year"),
        ("EBITDA margin", f"{r['ebitda_margin_pct']:.0f}%", f"Rule of 40: {r['rule_of_40']:.0f}"),
        ("NRR", f"{r['nrr_pct']:.0f}%", "Net revenue retention"),
        ("Top customer", f"{r['top_customer_pct']:.0f}%", "Share of revenue"),
        ("Score", f"{r['attractiveness']:.0f}", r["stage"]),
    ])

    ui.section("03", "DCF model", "Five-year unlevered free cash flow")
    a, b, c_ = st.columns(3)
    wacc = a.slider("WACC %", 8.0, 18.0, 12.0, 0.5)
    g = b.slider("Terminal growth %", 1.0, 5.0, 3.0, 0.5)
    target_margin = c_.slider("Target EBITDA margin (year 5) %", 0.0, 40.0, 25.0, 1.0)
    args = dict(revenue=r["revenue_ltm_musd"], growth_pct=r["revenue_growth_pct"],
                ebitda_margin_pct=r["ebitda_margin_pct"], target_margin_pct=target_margin)
    model = valuation.dcf(wacc_pct=wacc, terminal_growth_pct=g, **args)

    left, right = st.columns([3, 2], gap="large")
    with left:
        proj = model["projections"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=[f"Y{y}" for y in proj["year"]], y=proj["revenue"], name="Revenue", marker_color=MIST,
                             marker_line={"color": GREY, "width": 1}))
        fig.add_trace(go.Bar(x=[f"Y{y}" for y in proj["year"]], y=proj["fcf"], name="Unlevered FCF",
                             marker_color=INK))
        fig.update_layout(barmode="overlay", title="Revenue and free cash flow (USD m)", legend_orientation="h",
                          legend_y=1.12, yaxis_title=None)
        chart(fig, 300)
        st.caption(f"PV of FCF ${model['pv_fcf']:,.0f}m + PV of terminal value ${model['pv_terminal_value']:,.0f}m "
                   f"= EV ${model['enterprise_value']:,.0f}m. Terminal value is {model['tv_share_pct']:.0f}% of EV.")
    with right:
        bars = [("Comps low", r["ev_low"], MIST), ("Comps mid", r["ev_mid"], SILVER), ("Comps high", r["ev_high"], MIST),
                ("DCF", model["enterprise_value"], GREY), ("Asking", r["asking_ev_musd"], INK)]
        fig = go.Figure(go.Bar(x=[b_[0] for b_ in bars], y=[b_[1] for b_ in bars],
                               marker_color=[b_[2] for b_ in bars], marker_line={"color": INK, "width": 1},
                               text=[f"{b_[1]:,.0f}" for b_ in bars], textposition="outside",
                               textfont={"family": ui.MONO, "size": 11}))
        fig.update_layout(title="Valuation summary (USD m)", yaxis_title=None, showlegend=False,
                          xaxis={"tickangle": 0})
        chart(fig, 340)

    with st.expander("Projection table"):
        cols = ["year", "revenue", "growth_pct", "ebitda", "ebitda_margin_pct", "fcf", "pv_fcf"]
        names = ["Year", "Revenue", "Growth %", "EBITDA", "EBITDA margin %", "Unlevered FCF", "PV of FCF"]
        st.dataframe(model["projections"][cols].set_axis(names, axis=1), hide_index=True, width="stretch",
                     column_config={n: st.column_config.NumberColumn(format="%.1f") for n in names[1:]})

    ui.section("03.1", "Sensitivity", "Enterprise value (USD m) by WACC and terminal growth")
    waccs, gs = [wacc - 2, wacc - 1, wacc, wacc + 1, wacc + 2], [g - 1, g - 0.5, g, g + 0.5, g + 1]
    sens = valuation.dcf_sensitivity(waccs, gs, **args)
    z = sens.values.astype(float)
    fig = go.Figure(go.Heatmap(z=z, x=list(sens.columns), y=list(sens.index), showscale=False,
                               colorscale=[[0, PAPER], [1, CHARCOAL]]))
    mid = (z.max() + z.min()) / 2 if z.size else 0
    for i, row in enumerate(z):
        for j, val in enumerate(row):
            fig.add_annotation(x=sens.columns[j], y=sens.index[i], text=f"{val:,.0f}", showarrow=False,
                               font={"family": ui.MONO, "size": 12, "color": PAPER if val > mid else INK})
    fig.update_layout(yaxis={"autorange": "reversed"}, xaxis={"side": "top"})
    chart(fig, 280)

    ui.section("03.2", "Red flags and memo")
    flags = r["red_flags"] or ["No quantitative red flags."]
    st.markdown("\n".join(f"- {f}" for f in flags))
    text = memo.ic_memo(r, model["enterprise_value"])
    with st.expander("Investment committee memo (draft)"):
        st.markdown(text)
    st.download_button("Download IC memo (Markdown)", text, f"IC_memo_{r['target_id']}.md", "text/markdown")


def risk_tab(t):
    active = t[t["stage"].isin(diligence.ACTIVE_STAGES)].sort_values("risk_score", ascending=False)
    if active.empty:
        st.info("No active targets for the selected filters.")
        return
    ui.section("04", "Risk heatmap", "Diligence ratings by workstream, 1 = low, 5 = high")
    cats = diligence.RISK_CATEGORIES
    z = active[[f"risk_{c}" for c in cats]].values
    x = [c.title() for c in cats]
    fig = go.Figure(go.Heatmap(z=z, x=x, y=active["company"], zmin=1, zmax=5, showscale=False, xgap=2, ygap=2,
                               colorscale=[[0, PAPER], [0.5, SILVER], [1, INK]]))
    for i, company in enumerate(active["company"]):
        for j, cat in enumerate(x):
            v = int(z[i][j])
            fig.add_annotation(x=cat, y=company, text=str(v), showarrow=False,
                               font={"family": ui.MONO, "size": 11, "color": PAPER if v >= 4 else INK})
    fig.update_layout(yaxis={"autorange": "reversed"}, xaxis={"side": "top"})
    chart(fig, 28 * len(active) + 90)

    flags = active["red_flags"].explode().dropna()
    if len(flags):
        ui.section("04.1", "Red flags across the pipeline", "Number of active targets affected")
        themes = flags.str.split(":| \\(").str[0].value_counts().reset_index()
        themes.columns = ["red_flag", "targets"]
        fig2 = px.bar(themes, x="targets", y="red_flag", orientation="h", text="targets",
                      color_discrete_sequence=[INK])
        fig2.update_traces(textposition="outside", textfont={"family": ui.MONO})
        fig2.update_layout(yaxis={"categoryorder": "total ascending"}, yaxis_title=None, xaxis_title="Targets")
        chart(fig2, 40 * len(themes) + 90)


def ai_tab(c):
    if c.empty:
        st.info("No evaluation cases for the selected filters.")
        return
    pc = ai_eval.paired_comparison(c, insights.BASELINE, insights.CANDIDATE)
    ui.kpi_grid([
        ("Test cases", fmt(pc["cases"]), "Same cases, both agents"),
        ("Baseline pass", fmt(pc["baseline_pass_pct"], "%"), "Agent v1"),
        ("Cases fixed", fmt(len(pc["fixed"])), "Failed before, pass now"),
        ("Regressions", fmt(len(pc["regressions"])), "Passed before, fail now"),
        ("Hallucinations", fmt(insights.ai_kpis(c)["candidate_hallucination_pct"], "%"), "Candidate, all tasks"),
        ("Candidate pass", fmt(pc["candidate_pass_pct"], "%"), "Agent v2"),
    ])
    with st.expander("Evaluation rubric"):
        st.markdown(
            "A case **passes** only if every applicable criterion passes:\n"
            "1. **Factual grounding**: no hallucinated facts (all tasks).\n"
            "2. **Numerical accuracy**: error <= 15% for valuation and DCF tasks, <= 5% for financial statements.\n"
            f"3. **Risk coverage**: >= {ai_eval.MIN_RISK_COVERAGE_PCT:.0f}% of expected risks identified (due diligence).\n"
            f"4. **Reasoning quality**: reviewer score >= {ai_eval.MIN_REASONING_SCORE}/5 (all tasks).\n\n"
            "Full framework: `docs/ai-evaluation-framework.md`.")

    ui.section("05", "Pass rate by task", "Baseline in grey, candidate in black")
    pr = ai_eval.pass_rate(c, ["task_type", "agent"])
    fig = px.bar(pr, x="pass_rate_pct", y="task_type", color="agent", barmode="group", orientation="h",
                 color_discrete_map=AGENT_COLORS, text="pass_rate_pct")
    fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside", textfont={"family": ui.MONO})
    fig.update_layout(xaxis_range=[0, 105], xaxis_title="% of cases passed", yaxis_title=None,
                      legend_orientation="h", legend_y=1.1)
    chart(fig, 380)

    left, right = st.columns(2, gap="large")
    with left:
        ui.section("05.1", "Failure taxonomy")
        tax = ai_eval.failure_taxonomy(c)
        fig = px.bar(tax, x="agent", y="cases", color="failure_mode",
                     category_orders={"failure_mode": ai_eval.FAILURE_MODES},
                     color_discrete_sequence=FAILURE_COLORS)
        fig.update_traces(marker_line={"color": PAPER, "width": 1})
        fig.update_layout(xaxis_title=None, yaxis_title="Failed cases", legend_orientation="h", legend_y=-0.18)
        chart(fig, 380)
    with right:
        ui.section("05.2", "Hallucination rate")
        hr = ai_eval.hallucination_rate(c, ["task_type", "agent"])
        fig = px.bar(hr, x="hallucination_rate_pct", y="task_type", color="agent", barmode="group",
                     orientation="h", color_discrete_map=AGENT_COLORS)
        fig.update_layout(yaxis_title=None, xaxis_title="% of cases with a hallucinated fact",
                          legend_orientation="h", legend_y=-0.25)
        chart(fig, 380)

    numeric = c.dropna(subset=["error_pct"])
    if len(numeric):
        ui.section("05.3", "Numerical error vs ground truth", "Dotted line = 15% tolerance")
        fig = px.strip(numeric, x="error_pct", y="task_type", color="agent", color_discrete_map=AGENT_COLORS,
                       stripmode="overlay", hover_data=["case_id", "difficulty"])
        fig.update_traces(marker={"size": 9, "line": {"color": PAPER, "width": 1}})
        fig.add_vline(x=15, line_dash="dot", line_color=INK)
        fig.update_layout(xaxis_title="Absolute error %", yaxis_title=None, legend_orientation="h", legend_y=1.12)
        chart(fig, 300)

    ui.section("05.4", f"Regressions to review ({len(pc['regressions'])})",
               "Baseline passed, candidate fails")
    reg = c[c["case_id"].isin(pc["regressions"]) & (c["agent"] == insights.CANDIDATE)]
    table(reg[["case_id", "task_type", "difficulty", "prompt_summary", "failure_mode", "grader_notes"]])

    ui.section("05.5", "Case explorer")
    view = c[["case_id", "agent", "task_type", "difficulty", "prompt_summary", "expected_value_musd",
              "agent_value_musd", "error_pct", "risk_coverage_pct", "reasoning_score", "hallucination",
              "passed", "failure_mode", "grader_notes"]]
    table(view)
    st.download_button("Download graded cases (CSV)", view.to_csv(index=False), "ai_eval_graded.csv", "text/csv")


if st.session_state.user:
    dashboard_page()
else:
    login_page()
