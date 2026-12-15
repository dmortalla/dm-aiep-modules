"""Native presentation for the approved personal branding."""

from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent / "assets"


def render_brand_header() -> None:
    """Display the approved banner without adding an HTML surface."""
    st.image(str(ASSETS / "brand-header.png"), width="stretch", output_format="PNG")


def render_brand_footer(key: str) -> None:
    """Display the author signature and fixed destinations in native controls."""
    with st.container(border=True):
        logo, identity, links = st.columns([1.1, 2.5, 3.4], vertical_alignment="center")
        with logo:
            st.image(str(ASSETS / "ad-astra-logo.png"), width=103, output_format="PNG")
        with identity:
            st.markdown("**Darrell Mortalla**")
            st.caption("Independent AI Engineering")
        with links:
            st.link_button(
                "GitHub",
                "https://github.com/dmortalla/dm-aiep-modules/tree/main/module-06",
                key=f"{key}_github",
            )
            st.link_button(
                "LinkedIn",
                "https://www.linkedin.com/in/darrell-mortalla-77857012a",
                key=f"{key}_linkedin",
            )
            st.link_button("Portfolio", "https://dmortalla.dev", key=f"{key}_portfolio")
