# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
from collections import Counter
import plotly.graph_objects as go
import streamlit as st

from ui import inject_css, RISK_COLORS
from provided import CASES, chat_panel

inject_css()

main, side = st.columns([5, 3], gap="large")

with side:
    chat_panel()

with main:
    st.markdown("#### ANALYTICS")
    st.caption("Queue health and fraud pattern overview")
    st.divider()

    cases = list(CASES.values())

    # ── KPI row ───────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    urgent_count = sum(1 for c in cases if c["status"] == "Urgent")
    avg_risk = sum(c["riskScore"] for c in cases) / len(cases)
    avg_conf = sum(c["confidence"] for c in cases) / len(cases)
    high_conf = sum(1 for c in cases if c["confidence"] >= 0.8)

    k1.metric("Total Cases", len(cases))
    k2.metric("Urgent", urgent_count)
    k3.metric("Avg Risk Score", f"{avg_risk:.0f}")
    k4.metric("High Confidence (≥80%)", high_conf)

    st.markdown("&nbsp;", unsafe_allow_html=True)

    chart1, chart2 = st.columns(2, gap="medium")

    # ── Risk level distribution ───────────────────────────────────────────────
    with chart1:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Risk Level Distribution</div>', unsafe_allow_html=True)
        level_order = ["crit", "high", "med", "low"]
        level_counts = Counter(c["riskLevel"] for c in cases)
        counts = [level_counts.get(l, 0) for l in level_order]
        colors = [RISK_COLORS[l] for l in level_order]
        labels = [l.upper() for l in level_order]

        fig1 = go.Figure(go.Bar(
            x=labels, y=counts,
            marker_color=colors,
            text=counts, textposition="outside",
            textfont={"size": 12, "color": "#9ba0aa"},
        ))
        fig1.update_layout(
            height=240,
            margin={"l": 0, "r": 0, "t": 10, "b": 0},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis={"tickfont": {"size": 11, "color": "#9ba0aa"}, "showgrid": False},
            yaxis={"visible": False},
            showlegend=False,
        )
        st.plotly_chart(fig1, use_container_width=True, config={"displayModeBar": False})

    # ── Fraud cluster breakdown ───────────────────────────────────────────────
    with chart2:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Active Fraud Clusters</div>', unsafe_allow_html=True)
        cluster_counts = Counter(c["cluster"] for c in cases if c.get("cluster"))
        cl_ids = list(cluster_counts.keys())
        cl_vals = [cluster_counts[k] for k in cl_ids]

        fig2 = go.Figure(go.Bar(
            x=cl_vals, y=cl_ids,
            orientation="h",
            marker_color="#4f5ae0",
            text=cl_vals, textposition="outside",
            textfont={"size": 11, "color": "#9ba0aa"},
        ))
        fig2.update_layout(
            height=240,
            margin={"l": 0, "r": 40, "t": 10, "b": 0},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis={"visible": False, "showgrid": False},
            yaxis={"tickfont": {"size": 11, "color": "#9ba0aa"}, "automargin": True},
            showlegend=False,
        )
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    # ── Confidence distribution ───────────────────────────────────────────────
    st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Model Confidence by Case</div>', unsafe_allow_html=True)
    sorted_cases = sorted(cases, key=lambda c: c["confidence"], reverse=True)
    conf_ids = [c["id"] for c in sorted_cases]
    conf_vals = [c["confidence"] for c in sorted_cases]
    conf_colors = [
        RISK_COLORS["crit"] if v >= 0.85 else
        RISK_COLORS["high"] if v >= 0.7 else
        RISK_COLORS["med"] if v >= 0.5 else
        RISK_COLORS["low"]
        for v in conf_vals
    ]
    fig3 = go.Figure(go.Bar(
        x=conf_ids, y=conf_vals,
        marker_color=conf_colors,
        text=[f"{int(v*100)}%" for v in conf_vals],
        textposition="outside",
        textfont={"size": 11, "color": "#9ba0aa"},
    ))
    fig3.update_layout(
        height=220,
        margin={"l": 0, "r": 0, "t": 10, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"tickfont": {"size": 11, "color": "#9ba0aa"}, "showgrid": False},
        yaxis={"tickformat": ".0%", "tickfont": {"size": 10, "color": "#6e7380"}, "showgrid": False, "range": [0, 1.1]},
        showlegend=False,
    )
    st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})
