# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
from typing import Optional
import plotly.graph_objects as go
import streamlit as st

from ui import inject_css, risk_badge, verdict_chip, outcome_badge, RISK_COLORS
from provided import CASES, CLUSTERS, chat_panel

inject_css()

main, side = st.columns([5, 3], gap="large")

with side:
    chat_panel()

with main:
    # Case selector
    case_ids = list(CASES.keys())
    default_idx = case_ids.index("C003") if "C003" in case_ids else 0
    selected_id = st.selectbox(
        "Case", case_ids, index=default_idx,
        format_func=lambda cid: f"{cid} — {CASES[cid]['user']['name']} · Risk {CASES[cid]['riskScore']}",
        label_visibility="collapsed",
    )
    c = CASES[selected_id]
    user = c["user"]

    st.divider()

    # ── Header ────────────────────────────────────────────────────────────────
    score_color = RISK_COLORS.get(c["riskLevel"], "#9ba0aa")
    h1, h2 = st.columns([3, 2])
    with h1:
        st.markdown(
            f'<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px">Case {c["id"]} · {c["flagged"]}</div>'
            f'<div style="font-size:1.3rem;font-weight:700;color:#f1f2f5">{user["flag"]} {user["name"]}</div>'
            f'<div style="color:#9ba0aa;font-size:0.82rem;margin-top:2px">{user["email"]}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap">'
            f'<span style="color:#9ba0aa;font-size:0.78rem">🌍 {user["country"]}</span> &nbsp;'
            f'<span style="color:#9ba0aa;font-size:0.78rem">🕐 Account age: {user["accountAge"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(
            f'<div style="text-align:right">'
            f'<div style="font-size:3rem;font-weight:800;color:{score_color};line-height:1">{c["riskScore"]}</div>'
            f'<div style="color:#6e7380;font-size:0.75rem;margin-top:2px">RISK SCORE</div>'
            f'<div style="margin-top:6px">{risk_badge(c["riskLevel"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("&nbsp;", unsafe_allow_html=True)

    # ── AI Verdict + Summary ──────────────────────────────────────────────────
    st.markdown(
        f'<div style="background:#12141d;border:1px solid #252938;border-radius:8px;padding:14px 16px">'
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">'
        f'<span style="color:#9ba0aa;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">AI Verdict</span>'
        f'&nbsp;{verdict_chip(c["aiVerdict"], c["aiVerdictTone"])}'
        f'<span style="color:#6e7380;font-size:0.72rem;margin-left:auto">confidence {int(c["confidence"]*100)}%</span>'
        f'</div>'
        f'<div style="color:#9ba0aa;font-size:0.82rem;line-height:1.5">{c["aiSummary"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("&nbsp;", unsafe_allow_html=True)

    # ── Feature attribution + Activity (side by side) ─────────────────────────
    attr_col, act_col = st.columns(2, gap="medium")

    with attr_col:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Feature Attribution</div>', unsafe_allow_html=True)
        attrs = c.get("attributes", [])
        if attrs:
            bar_colors = [RISK_COLORS["crit"] if a["dir"] == "up" else RISK_COLORS["low"] for a in attrs]
            fig = go.Figure(go.Bar(
                x=[a["weight"] for a in attrs],
                y=[a["name"] for a in attrs],
                orientation="h",
                marker_color=bar_colors,
                text=[a["value"] for a in attrs],
                textposition="outside",
                textfont={"size": 10, "color": "#9ba0aa"},
            ))
            fig.update_layout(
                height=max(180, len(attrs) * 42),
                margin={"l": 0, "r": 60, "t": 0, "b": 0},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis={"showgrid": False, "visible": False},
                yaxis={"tickfont": {"size": 11, "color": "#9ba0aa"}, "automargin": True},
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.caption("No feature attribution data")

    with act_col:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Activity Timeline</div>', unsafe_allow_html=True)
        activity = c.get("activity", [])
        if activity:
            for item in activity:
                flag_marker = "🚩" if item["flag"] else "·"
                flag_color = "#f87171" if item["flag"] else "#6e7380"
                meta_str = " · ".join(item["meta"])
                st.markdown(
                    f'<div style="border-bottom:1px solid #252938;padding:7px 0;display:flex;gap:10px">'
                    f'<span style="color:#6e7380;font-size:0.72rem;min-width:80px;margin-top:1px">{item["time"]}</span>'
                    f'<div>'
                    f'<div style="color:{flag_color};font-size:0.82rem;font-weight:500">{flag_marker} {item["title"]}</div>'
                    f'<div style="color:#6e7380;font-size:0.72rem;margin-top:2px">{meta_str}</div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("No activity recorded")

    st.markdown("&nbsp;", unsafe_allow_html=True)

    # ── Cluster + Similar cases ────────────────────────────────────────────────
    cluster_id = c.get("cluster")
    sim_col, clus_col = st.columns(2, gap="medium")

    with sim_col:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Similar Past Cases</div>', unsafe_allow_html=True)
        similar = c.get("similar", [])
        if similar:
            for s in similar:
                oc = s["outcome"]
                oc_color = "#4ade80" if oc == "approved" else "#f87171" if oc == "rejected" else "#fbbf24"
                st.markdown(
                    f'<div style="border-bottom:1px solid #252938;padding:7px 0">'
                    f'<span style="color:#6a76f0;font-family:monospace;font-size:0.78rem">{s["id"]}</span>'
                    f'<span style="color:#9ba0aa;font-size:0.78rem;margin-left:8px">{s["title"]}</span>'
                    f'<span style="color:{oc_color};font-size:0.72rem;font-weight:600;float:right;margin-top:2px">{oc.upper()}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("No similar cases on record")

    with clus_col:
        st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px">Fraud Cluster</div>', unsafe_allow_html=True)
        if cluster_id and cluster_id in CLUSTERS:
            cl = CLUSTERS[cluster_id]
            st.markdown(
                f'<div style="background:#12141d;border:1px solid #252938;border-radius:8px;padding:12px 14px">'
                f'<div style="color:#6a76f0;font-family:monospace;font-weight:600;font-size:0.85rem">{cluster_id} · {cl["name"]}</div>'
                f'<div style="color:#9ba0aa;font-size:0.78rem;margin-top:6px;line-height:1.5">{cl["description"]}</div>'
                f'<div style="margin-top:8px">',
                unsafe_allow_html=True,
            )
            for ind in cl.get("typical_indicators", []):
                st.markdown(
                    f'<div style="color:#6e7380;font-size:0.72rem;margin-top:3px">· {ind}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown("</div></div>", unsafe_allow_html=True)
        else:
            st.caption("No cluster match")

    st.markdown("&nbsp;", unsafe_allow_html=True)
    st.divider()

    # ── Decision actions ──────────────────────────────────────────────────────
    st.markdown('<div style="color:#6e7380;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:12px">Decision</div>', unsafe_allow_html=True)
    a1, a2, a3, a4 = st.columns(4)
    if a1.button("✅ Approve", use_container_width=True, key="btn_approve"):
        st.toast(f"Case {selected_id} approved", icon="✅")
    if a2.button("❌ Reject", use_container_width=True, key="btn_reject"):
        st.toast(f"Case {selected_id} rejected — fraud confirmed", icon="❌")
    if a3.button("⬆ Escalate", use_container_width=True, key="btn_escalate"):
        st.toast(f"Case {selected_id} escalated to specialist", icon="⬆")
    if a4.button("📋 Request Data", use_container_width=True, key="btn_request"):
        st.toast(f"More data requested for {selected_id}", icon="📋")
