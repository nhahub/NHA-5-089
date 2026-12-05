import streamlit as st
from streamlit_option_menu import option_menu


def render_navbar():

    with st.sidebar:

        # =====================================
        # SIDEBAR THEME
        # =====================================

        st.markdown(
            """
            <style>
            [data-testid="stSidebar"] {
                background-color: #171A53;
            }

            [data-testid="stSidebar"] hr {
                border-color: rgba(255,255,255,0.18);
            }

            [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
                color: #E2E8F0;
            }
            </style>
            """,
            unsafe_allow_html=True
        )

        # =====================================
        # BRAND IDENTITY
        # =====================================

        st.html("""
        <div style="padding:15px 5px 30px 5px;">
            <div style="
                font-family:Inter,sans-serif;
                font-size:27px;
                font-weight:900;
                letter-spacing:1px;
                color:#FFFFFF;
            ">
                TELESCOPE
            </div>

            <div style="
                font-size:10px;
                font-weight:600;
                letter-spacing:2px;
                color:#A5B4FC;
                margin-top:4px;
            ">
                TELECOM INTELLIGENCE
            </div>
        </div>
        """)

        # =====================================
        # WORKSPACE LABEL
        # =====================================

        st.html("""
        <div style="
            font-size:11px;
            font-weight:700;
            color:#A5B4FC;
            letter-spacing:1.5px;
            padding:5px 10px 12px 10px;
        ">
            WORKSPACE
        </div>
        """)

        # =====================================
        # NAVIGATION MENU
        # =====================================

        selected = option_menu(
            menu_title=None,

            options=[
                "AI Assistant",
                "Market Overview",
                "Smart Recommendations",
                "Offer Explorer",
                "Customer Insights",
                "Provider Comparison",
            ],

            icons=[
                "stars",
                "grid-1x2",
                "lightbulb",
                "search",
                "heart-pulse",
                "arrow-left-right",
            ],

            default_index=0,
            orientation="vertical",

            styles={
                "container": {
                    "padding": "5px",
                    "background-color": "#171A53",
                },

                "icon": {
                    "font-size": "17px",
                    "color": "#A5B4FC",
                },

                "nav-link": {
                    "font-size": "13px",
                    "font-family": "Inter, sans-serif",
                    "font-weight": "600",
                    "text-align": "left",
                    "margin": "5px 0",
                    "padding": "12px 15px",
                    "border-radius": "10px",
                    "color": "#E2E8F0",
                },

                "nav-link-selected": {
                    "background-color": "#FFFFFF",
                    "color": "#171A53",
                    "font-weight": "700",
                },
            },
        )

        # =====================================
        # DIVIDER
        # =====================================

        st.markdown("---")

        # =====================================
        # MARKET COVERAGE HEADER
        # =====================================

        st.html("""
        <div style="
            font-size:10px;
            font-weight:700;
            color:#A5B4FC;
            letter-spacing:1.5px;
            margin:10px 8px 15px 8px;
        ">
            MARKET COVERAGE
        </div>
        """)

        # =====================================
        # MARKET COVERAGE CARDS
        # =====================================

        col1, col2 = st.columns(2)

        # Providers
        with col1:

            st.html("""
            <div style="
                background:rgba(255,255,255,0.08);
                border:1px solid rgba(255,255,255,0.15);
                border-radius:10px;
                padding:10px;
            ">
                <div style="font-size:10px;color:#CBD5E1;">
                    Providers
                </div>

                <div style="
                    font-size:23px;
                    font-weight:800;
                    color:#FFFFFF;
                ">
                    04
                </div>
            </div>
            """)

        # Offers
        with col2:

            st.html("""
            <div style="
                background:rgba(255,255,255,0.08);
                border:1px solid rgba(255,255,255,0.15);
                border-radius:10px;
                padding:10px;
            ">
                <div style="font-size:10px;color:#CBD5E1;">
                    Offers
                </div>

                <div style="
                    font-size:23px;
                    font-weight:800;
                    color:#FFFFFF;
                ">
                    306
                </div>
            </div>
            """)

    return selected