"""Remediation reference for the SAST exercise."""
from html import escape

def render_profile(display_name: str) -> str:
    return f"<html><h1>{escape(display_name)}</h1></html>"
