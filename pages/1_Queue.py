# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
import streamlit as st

from ui import inject_css, risk_badge, status_badge, RISK_COLORS
from provided import CASES, chat_panel

inject_css()

main, side = st.columns([5, 3], gap="large")

with side:
    chat_panel()

with main:
    st.markdown("#### CASE QUEUE")
    st.caption("Review and prioritise flagged cases")

    # Filters
    f1, f2 = st.columns(2)
    risk_filter = f1.selectbox(
        "Risk level", ["All", "crit", "high", "med", "low"],
        label_visibility="collapsed", key="q_risk"
    )
    status_filter = f2.selectbox(
        "Status", ["All", "Urgent", "Pending"],
        label_visibility="collapsed", key="q_status"
    )

    cases = list(CASES.values())
    if risk_filter != "All":
        cases = [c for c in cases if c["riskLevel"] == risk_filter]
    if status_filter != "All":
        cases = [c for c in cases if c["status"] == status_filter]
    cases = sorted(cases, key=lambda c: c["riskScore"], reverse=True)

    st.caption(f"{len(cases)} cases")
    st.markdown("")

    # Table
    rows_html = ""
    for c in cases:
        score = c["riskScore"]
        color = RISK_COLORS.get(c["riskLevel"], "#9ba0aa")
        level = c["riskLevel"].upper()
        status_color = "#f87171" if c["status"] == "Urgent" else "#9ba0aa"
        conf_pct = int(c["confidence"] * 100)
        cluster = c.get("clusterLabel") or "—"
        rows_html += (
            f'<tr style="border-bottom:1px solid #252938;cursor:pointer" '
            f'onmouseover="this.style.background=\'#171927\'" onmouseout="this.style.background=\'transparent\'">'
            f'<td style="padding:10px 12px;color:#6a76f0;font-weight:600;font-family:monospace;white-space:nowrap">{c["id"]}</td>'
            f'<td style="padding:10px 12px;color:#f1f2f5;white-space:nowrap">{c["user"]["flag"]} {c["user"]["name"]}</td>'
            f'<td style="padding:10px 12px">'
            f'<span style="color:{color};font-weight:700;font-size:1rem">{score}</span>'
            f'<span style="display:inline-block;margin-left:6px;background:{color}22;color:{color};'
            f'padding:1px 6px;border-radius:999px;font-size:0.68rem;font-weight:600">{level}</span>'
            f'</td>'
            f'<td style="padding:10px 12px;color:#9ba0aa;font-size:0.82rem;max-width:200px">{c["reason"]}</td>'
            f'<td style="padding:10px 12px;color:#9ba0aa;font-size:0.78rem">{cluster}</td>'
            f'<td style="padding:10px 12px"><span style="color:{status_color};font-size:0.75rem;font-weight:600">{c["status"].upper()}</span></td>'
            f'<td style="padding:10px 12px;color:#6e7380;font-size:0.78rem">{c["sla"]}</td>'
            f'<td style="padding:10px 12px;color:#6e7380;font-size:0.78rem">{conf_pct}%</td>'
            f'</tr>'
        )

    st.markdown(
        f'<table style="width:100%;border-collapse:collapse;background:#12141d;border-radius:8px;overflow:hidden">'
        f'<thead><tr style="background:#171927">'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Case</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Customer</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Risk</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Trigger</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Cluster</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Status</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">SLA</th>'
        f'<th style="padding:8px 12px;text-align:left;color:#6e7380;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.06em">Confidence</th>'
        f'</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        f'</table>',
        unsafe_allow_html=True,
    )
