# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
from collections import Counter

import plotly.graph_objects as go
import streamlit as st

from ui import inject_css, alert_banner, RISK_COLORS
from provided import CASES, chat_panel

st.set_page_config(
    page_title="Fraud Detector",
    page_icon="🛡",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_css()


def overview() -> None:
    main, side = st.columns([5, 3], gap="large")

    with side:
        chat_panel()

    with main:
        st.markdown(
            '<h1 style="color:#f1f2f5;letter-spacing:-0.03em">🛡 FRAUD DETECTOR</h1>',
            unsafe_allow_html=True,
        )
        st.caption("AI-assisted fraud case review platform")
        st.divider()

        # KPI row
        cases = list(CASES.values())
        urgent = [c for c in cases if c["status"] == "Urgent"]
        sla_at_risk = [c for c in cases if c["sla"].endswith("min") or c["sla"].endswith("m")]
        avg_conf = sum(c["confidence"] for c in cases) / len(cases)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Open Cases", len(cases))
        k2.metric("Urgent", len(urgent), delta=f"{len(urgent)} need action", delta_color="inverse")
        k3.metric("Avg Confidence", f"{avg_conf:.0%}")
        k4.metric("SLA at Risk", len(sla_at_risk), delta_color="inverse")

        st.markdown("&nbsp;", unsafe_allow_html=True)

        # Alert banner — highest risk open case
        top_case = max(cases, key=lambda c: c["riskScore"])
        alert_banner(top_case)

        st.markdown("&nbsp;", unsafe_allow_html=True)

        # ── Mini charts ───────────────────────────────────────────────────────
        chart_left, chart_right = st.columns(2, gap="medium")

        _DARK_LAYOUT = dict(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin={"l": 0, "r": 40, "t": 4, "b": 0},
            showlegend=False,
            font={"color": "#9ba0aa", "size": 11},
        )

        with chart_left:
            st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px">Risk Distribution</div>', unsafe_allow_html=True)
            level_order = ["crit", "high", "med", "low"]
            level_counts = Counter(c["riskLevel"] for c in cases)
            fig1 = go.Figure(go.Bar(
                x=[l.upper() for l in level_order],
                y=[level_counts.get(l, 0) for l in level_order],
                marker_color=[RISK_COLORS[l] for l in level_order],
                text=[level_counts.get(l, 0) for l in level_order],
                textposition="outside",
                textfont={"size": 12, "color": "#9ba0aa"},
            ))
            fig1.update_layout(height=200, xaxis={"showgrid": False, "tickfont": {"size": 11, "color": "#9ba0aa"}}, yaxis={"visible": False}, **_DARK_LAYOUT)
            st.plotly_chart(fig1, use_container_width=True, config={"displayModeBar": False})

        with chart_right:
            st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px">Active Clusters</div>', unsafe_allow_html=True)
            cluster_counts = Counter(c["cluster"] for c in cases if c.get("cluster"))
            cl_ids = list(cluster_counts.keys())
            cl_vals = [cluster_counts[k] for k in cl_ids]
            fig2 = go.Figure(go.Bar(
                x=cl_vals, y=cl_ids, orientation="h",
                marker_color="#4f5ae0",
                text=cl_vals, textposition="outside",
                textfont={"size": 11, "color": "#9ba0aa"},
            ))
            fig2.update_layout(height=200, xaxis={"visible": False, "showgrid": False}, yaxis={"tickfont": {"size": 11, "color": "#9ba0aa"}, "automargin": True}, **_DARK_LAYOUT)
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

        # ── Signal timeline for top case ──────────────────────────────────────
        st.markdown(
            f'<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px">'
            f'Top Case Signals — <span style="color:#6a76f0;font-family:monospace">{top_case["id"]}</span>'
            f' · {top_case["user"]["name"]}</div>',
            unsafe_allow_html=True,
        )
        activity = top_case.get("activity", [])
        if activity:
            rows = ""
            for item in activity:
                flag_color = "#f87171" if item["flag"] else "#6e7380"
                marker = "🚩" if item["flag"] else "·"
                meta_str = " · ".join(item["meta"])
                rows += (
                    f'<tr style="border-bottom:1px solid #252938">'
                    f'<td style="padding:7px 10px;color:#6e7380;font-size:0.72rem;white-space:nowrap">{item["time"]}</td>'
                    f'<td style="padding:7px 10px;color:{flag_color};font-size:0.82rem">{marker} {item["title"]}</td>'
                    f'<td style="padding:7px 10px;color:#6e7380;font-size:0.72rem">{meta_str}</td>'
                    f'</tr>'
                )
            st.markdown(
                f'<table style="width:100%;border-collapse:collapse;background:#12141d;border-radius:8px;overflow:hidden">'
                f'<tbody>{rows}</tbody></table>',
                unsafe_allow_html=True,
            )
        st.markdown("&nbsp;", unsafe_allow_html=True)

        # Queue summary table
        st.markdown("#### Open Queue")
        rows_html = ""
        sorted_cases = sorted(cases, key=lambda c: c["riskScore"], reverse=True)
        for c in sorted_cases:
            score = c["riskScore"]
            color = RISK_COLORS.get(c["riskLevel"], "#9ba0aa")
            status_color = "#f87171" if c["status"] == "Urgent" else "#9ba0aa"
            rows_html += (
                f'<tr style="border-bottom:1px solid #252938">'
                f'<td style="padding:8px 10px;color:#6a76f0;font-weight:600;font-family:monospace">{c["id"]}</td>'
                f'<td style="padding:8px 10px;color:#f1f2f5">{c["user"]["flag"]} {c["user"]["name"]}</td>'
                f'<td style="padding:8px 10px">'
                f'<span style="color:{color};font-weight:700">{score}</span>'
                f'<span style="color:#6e7380;font-size:0.72rem"> / 100</span>'
                f'</td>'
                f'<td style="padding:8px 10px;color:#9ba0aa;font-size:0.82rem">{c["reason"]}</td>'
                f'<td style="padding:8px 10px"><span style="color:{status_color};font-size:0.75rem;font-weight:600">{c["status"].upper()}</span></td>'
                f'<td style="padding:8px 10px;color:#6e7380;font-size:0.78rem">{c["sla"]}</td>'
                f'</tr>'
            )

        st.markdown(
            f'<table style="width:100%;border-collapse:collapse;background:#12141d;border-radius:8px;overflow:hidden">'
            f'<thead><tr style="background:#171927">'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">Case</th>'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">Customer</th>'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">Risk Score</th>'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">Trigger</th>'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">Status</th>'
            f'<th style="padding:8px 10px;text-align:left;color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.05em">SLA</th>'
            f'</tr></thead>'
            f'<tbody>{rows_html}</tbody>'
            f'</table>',
            unsafe_allow_html=True,
        )


pg = st.navigation([
    st.Page(overview, title="Overview", icon="🏠", default=True),
    st.Page("pages/1_Queue.py", title="Case Queue", icon="📋"),
    st.Page("pages/2_Case.py", title="Case Detail", icon="🔍"),
    st.Page("pages/3_Analytics.py", title="Analytics", icon="📊"),
])
pg.run()
