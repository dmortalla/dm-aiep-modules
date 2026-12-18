"""Native presentation for the approved personal branding."""

from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent / "assets"


def render_brand_header() -> None:
    """Display the approved banner without adding an HTML surface."""
    st.image(str(ASSETS / "brand-header.png"), width="stretch", output_format="PNG")


def render_brand_footer(key: str) -> None:
    """Display the author signature and fixed destinations in native controls."""
    with st.container(
        key=f"personal_footer_{key}",
        border=True,
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="small",
    ):
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            width="content",
            gap="small",
        ):
            with st.container(key=f"personal_logo_{key}", width="content"):
                st.image(
                    str(ASSETS / "ad-astra-logo.png"),
                    width=103,
                    output_format="PNG",
                )
            st.markdown(
                "**Darrell Mortalla**  \n*Independent AI Engineering*",
                width="content",
            )
        with st.container(
            horizontal=True,
            horizontal_alignment="right",
            vertical_alignment="center",
            width="content",
            gap="small",
        ):
            st.link_button(
                "GitHub",
                "https://github.com/dmortalla/dm-aiep-modules/tree/main/module-06",
                key=f"{key}_github",
                icon=":material/code:",
                type="tertiary",
            )
            st.link_button(
                "LinkedIn",
                "https://www.linkedin.com/in/darrell-mortalla-77857012a",
                key=f"{key}_linkedin",
                icon=":material/person:",
                type="tertiary",
            )
            st.link_button(
                "Portfolio",
                "https://dmortalla.dev",
                key=f"{key}_portfolio",
                icon=":material/work:",
                type="tertiary",
            )
