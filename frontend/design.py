"""Shared visual identity and responsive sign-in layout."""

from base64 import b64encode
from pathlib import Path

import streamlit as st


def artwork(name: str, svg: str) -> str:
    encoded = b64encode(svg.encode()).decode()
    return f'<img class="{name}" alt="" src="data:image/svg+xml;base64,{encoded}">'


LOGO = artwork(
    "ir-logo",
    """
 <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" fill="none">
  <path d="M3 13 20 3l17 10-17 10Z" fill="#59e5c1"/>
  <path d="m3 20 17 10 17-10M3 27l17 10 17-10"
        stroke="#26b299" stroke-width="3.6" stroke-linejoin="round"/>
 </svg>""",
)
BRAND = f'<div class="ir-brand">{LOGO}IntelliResolve</div>'


def waves():
    """Draw two families of flowing contour lines in the sign-in panel."""
    paths = []
    for i in range(45):
        paths.append(
            f'<path d="M-20 {110 + 4 * i} C145 {120 - 2 * i} 204 {390 - 4 * i} 350 {146 + i} '
            f'S505 {40 + 4 * i} 630 {55 + 3 * i}"/>'
        )
    for i in range(31):
        paths.append(
            f'<path d="M-20 {230 + 3 * i} Q120 {40 + 5 * i} 285 {191 + 3 * i} '
            f'T630 {106 + 7 * i}" opacity=".5"/>'
        )
    return f"""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 340" preserveAspectRatio="none"
         fill="none" aria-hidden="true">
      <defs><linearGradient id="sea">
        <stop stop-color="#358bb1"/><stop offset=".52" stop-color="#49d6c5"/>
        <stop offset="1" stop-color="#9affcf"/>
      </linearGradient></defs>
      <g stroke="url(#sea)" stroke-width=".85" opacity=".78">{"".join(paths)}</g>
    </svg>"""


def styles():
    st.html(Path(__file__).with_name("theme.css"))


def sign_in(api):
    with st.container(key="access_shell"):
        left, right = st.columns([1, 1], gap=None, vertical_alignment="center")
        with left:
            st.html(f"""
            <section class="ir-cover">
              {BRAND}
              <div class="ir-intro">
                <div class="ir-headline">From issue to<br><span>resolution.</span></div>
                <p>Investigate issues, define requirements and track every decision in one workspace.</p>
              </div>
              {artwork("ir-waves", waves())}
            </section>""")
        with right, st.container(key="credentials"):
            st.html("""
            <div class="ir-welcome">
              <h1>Welcome back</h1>
              <p>Sign in to your IntelliResolve workspace.</p>
            </div>""")
            with st.form("access", border=False):
                name = st.text_input(
                    "Username",
                    placeholder="Enter your username",
                    autocomplete="username",
                    icon=":material/person:",
                    required=True,
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    autocomplete="current-password",
                    placeholder="Enter your password",
                    icon=":material/lock:",
                    required=True,
                )
                if st.form_submit_button(
                    "Sign in",
                    type="primary",
                    width="stretch",
                    icon=":material/arrow_forward:",
                    icon_position="right",
                ):
                    st.session_state.token = api(
                        "/login", {"name": name.strip(), "password": password}
                    )["token"]
                    st.rerun()
            with st.expander("Need help signing in?", icon=":material/help_outline:"):
                st.write(
                    "Use the account your workspace administrator created for you. Contact them if you need access or a password reset."
                )
                st.caption(
                    "Setting up IntelliResolve locally? Create your first account from the project directory."
                )
                st.code(
                    "python -m app.security requester1 requester", language="powershell"
                )
