"""Intentionally vulnerable SAST fixture. Never deploy this module."""
def render_profile(display_name: str) -> str:
    # Deliberate CWE-79: untrusted value is inserted into HTML.
    return f"<html><h1>{display_name}</h1></html>"
