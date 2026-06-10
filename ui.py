"""UI helpers for Fraud Detector."""
from pathlib import Path
from typing import Optional
import streamlit as st

DATA = Path(__file__).parent / "data"

RISK_COLORS = {
    "low":  "#4ade80",
    "med":  "#fbbf24",
    "high": "#fb923c",
    "crit": "#f87171",
}
RISK_BG = {
    "low":  "#0f2a1d",
    "med":  "#2a1f0a",
    "high": "#2a160a",
    "crit": "#2a0e12",
}
OUTCOME_COLORS = {
    "approved": "#4ade80",
    "rejected": "#f87171",
    "escalated": "#fbbf24",
}


def inject_css() -> None:
    css = (Path(__file__).parent / "assets" / "style.css").read_text()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def risk_badge(level: str, score: Optional[int] = None) -> str:
    color = RISK_COLORS.get(level, "#9ba0aa")
    bg = RISK_BG.get(level, "#1f2230")
    label = f"{level.upper()}" + (f" {score}" if score is not None else "")
    return (
        f'<span style="background:{bg};color:{color};border:1px solid {color}33;'
        f'padding:2px 8px;border-radius:999px;font-size:0.72rem;font-weight:600;'
        f'letter-spacing:0.04em">{label}</span>'
    )


def status_badge(status: str) -> str:
    color = "#f87171" if status.lower() == "urgent" else "#9ba0aa"
    bg = "#2a0e12" if status.lower() == "urgent" else "#1f2230"
    return (
        f'<span style="background:{bg};color:{color};border:1px solid {color}44;'
        f'padding:2px 8px;border-radius:999px;font-size:0.72rem;font-weight:600">'
        f'{status}</span>'
    )


def verdict_chip(verdict: str, tone: str) -> str:
    color = RISK_COLORS.get(tone, "#9ba0aa")
    bg = RISK_BG.get(tone, "#1f2230")
    return (
        f'<span style="background:{bg};color:{color};border:1px solid {color}44;'
        f'padding:3px 10px;border-radius:6px;font-size:0.78rem;font-weight:600">'
        f'{verdict}</span>'
    )


def outcome_badge(outcome: str) -> str:
    color = OUTCOME_COLORS.get(outcome, "#9ba0aa")
    return (
        f'<span style="color:{color};font-weight:600;font-size:0.78rem">'
        f'{outcome.upper()}</span>'
    )


def alert_banner(case: dict) -> None:
    uid = case["user"]["name"]
    score = case["riskScore"]
    reason = case["reasonDetail"]
    sla = case["sla"]
    st.markdown(
        f'<div class="fraud-alert">'
        f'<span style="color:#f87171;font-size:1.1rem">⚠</span>'
        f'<div>'
        f'<div style="color:#f87171;font-weight:600;font-size:0.85rem">URGENT — {uid} · Risk {score}%</div>'
        f'<div style="color:#9ba0aa;font-size:0.78rem;margin-top:2px">{reason}</div>'
        f'<div style="color:#6e7380;font-size:0.72rem;margin-top:4px">SLA: {sla} remaining</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )
