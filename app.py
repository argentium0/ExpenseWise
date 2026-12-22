"""ExpenseWise — Personal Expense Analytics & Monthly Spending Forecast.

Serves the ExpenseWise full-viewport web interface starting with a required
CSV upload flow (compatible with Kaggle personal finance and expense CSVs).
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from src.frontend.builder import (
    CSS_PATH,
    HTML_PATH,
    JS_PATH,
    LOGO_PATH,
    build_expensewise_html,
    get_favicon_data_uri,
)

st.set_page_config(
    page_title="ExpenseWise — Personal Expense Analytics & Forecast",
    page_icon=get_favicon_data_uri(),
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner=False)
def _get_compiled_app(cache_key: tuple[float, ...]) -> str:
    _ = cache_key
    return build_expensewise_html()


def main() -> None:
    st.markdown(
        """
        <style>
        html, body, .stApp {
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            background-color: #F2F2F2 !important;
        }
        #MainMenu,
        footer,
        header[data-testid="stHeader"],
        section[data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stAppDeployButton"],
        [data-testid="stDeployButton"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        [data-testid="stToolbar"] {
            display: none !important;
            visibility: hidden !important;
        }
        .main .block-container,
        [data-testid="stAppViewBlockContainer"],
        [data-testid="stMainBlockContainer"] {
            padding: 0 !important;
            margin: 0 !important;
            max-width: 100vw !important;
            width: 100vw !important;
        }
        iframe {
            position: fixed !important;
            inset: 0 !important;
            top: 0 !important;
            left: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            border: none !important;
            margin: 0 !important;
            padding: 0 !important;
            z-index: 9999 !important;
            display: block !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    cache_key = (
        LOGO_PATH.stat().st_mtime,
        CSS_PATH.stat().st_mtime,
        HTML_PATH.stat().st_mtime,
        JS_PATH.stat().st_mtime,
    )
    compiled_html = _get_compiled_app(cache_key)
    if hasattr(st, "iframe"):
        st.iframe(compiled_html, width="stretch", height=960)
    else:
        components.html(compiled_html, height=960, scrolling=True)


if __name__ == "__main__":
    main()
