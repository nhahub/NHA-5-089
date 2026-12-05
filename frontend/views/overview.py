import streamlit as st
import pandas as pd
import plotly.express as px

from services.db_service import (
    get_offers_df,
    get_provider_profiles,
    get_sentiment_summary,
    get_importance_satisfaction,
    get_survey_respondent_profile,
    get_rating_distribution,
    get_negative_review_trend,
    get_developer_response_summary,
    COMPANY_COLORS,
)


PROVIDER_MAPPING = {
    "Vodafone": "Vodafone",
    "Orange": "Orange",
    "WE": "WE",
    "We": "WE",
    "Etisalat": "e& Egypt",
}


def normalize_provider(provider):
    return PROVIDER_MAPPING.get(provider, provider)


def render_overview():

    # =============================================
    # PAGE HEADER
    # =============================================

    st.markdown(
        '<div class="hero-badge">Market Intelligence Dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<h1 class="hero-title">Market Overview</h1>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="hero-subtitle">'
        'Comprehensive analysis of the Egyptian telecom market, '
        'including offers, pricing, customer satisfaction, and experience.'
        '</p>',
        unsafe_allow_html=True
    )

    # =============================================
    # LOAD DATA
    # =============================================

    offers = get_offers_df()
    profiles = get_provider_profiles()
    sentiment = get_sentiment_summary()

    importance_df = get_importance_satisfaction()
    respondent_df = get_survey_respondent_profile()

    rating_df = get_rating_distribution()
    trend_df = get_negative_review_trend()
    response_df = get_developer_response_summary()

    if offers.empty:
        st.warning("No offer data is currently available.")
        return

    # Normalize providers

    offers["provider"] = offers["provider"].apply(normalize_provider)

    if not sentiment.empty:
        sentiment["provider_name"] = (
            sentiment["provider_name"].apply(normalize_provider)
        )

    # =============================================
    # MAIN TABS
    # =============================================

    tab1, tab2, tab3, tab4 = st.tabs([
        "Market Snapshot",
        "Offers & Pricing",
        "Customer Satisfaction",
        "Customer Experience",
    ])

    # =====================================================
    # TAB 1: MARKET SNAPSHOT
    # =====================================================

    with tab1:

        st.markdown("## Provider Market Comparison")

        # ---------------------------------------------
        # Prepare Provider Comparison
        # ---------------------------------------------

        comparison_rows = []

        for provider, profile in profiles.items():

            comparison_rows.append({
                "Provider": provider,
                "Total Offers": profile["total_offers"],
                "Average Price per GB": profile["avg_price_gb"],
                "Overall Rating": profile["overall_rating"],
            })

        comparison = pd.DataFrame(comparison_rows)

        col1, col2 = st.columns(2)

        # Overall Rating

        with col1:

            with st.container(border=True):

                st.markdown("#### Overall Provider Rating")

                rating_comparison = comparison.dropna(
                    subset=["Overall Rating"]
                )

                if not rating_comparison.empty:

                    fig = px.bar(
                        rating_comparison,
                        x="Provider",
                        y="Overall Rating",
                        color="Provider",
                        color_discrete_map=COMPANY_COLORS,
                        text_auto=".2f",
                    )

                    fig.update_layout(
                        showlegend=False,
                        height=350,
                        yaxis=dict(range=[0, 5]),
                        xaxis_title="Provider",
                        yaxis_title="Rating",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No provider rating data available.")

        # Survey Dimensions Comparison

        with col2:

            with st.container(border=True):

                st.markdown("#### Provider Performance by Service Factor")

                score_rows = []

                score_labels = {
                    "network": "Network Quality",
                    "price": "Pricing",
                    "offers": "Internet Quality",
                    "service": "Customer Service",
                    "app": "Mobile Application",
                }

                for provider, profile in profiles.items():

                    for key, label in score_labels.items():

                        value = profile["scores"].get(key)

                        if value is not None:

                            score_rows.append({
                                "Provider": provider,
                                "Factor": label,
                                "Score": value,
                            })

                if score_rows:

                    scores_df = pd.DataFrame(score_rows)

                    fig = px.bar(
                        scores_df,
                        x="Factor",
                        y="Score",
                        color="Provider",
                        barmode="group",
                        color_discrete_map=COMPANY_COLORS,
                    )

                    fig.update_layout(
                        height=350,
                        yaxis=dict(range=[0, 100]),
                        xaxis_title="Service Factor",
                        yaxis_title="Score",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No service factor comparison data available.")

        # =============================================
        # BUSINESS INSIGHTS
        # =============================================

        st.markdown("---")
        st.markdown("## Business Insights")

        st.markdown("### Key Market Indicators")

        # Offers by Provider

        offers_by_provider = (
            offers.groupby("provider")
            .size()
            .sort_values(ascending=False)
        )

        largest_catalog_provider = offers_by_provider.index[0]
        largest_catalog_count = offers_by_provider.iloc[0]

        # Highest 5-Star Rating Share

        five_star = pd.DataFrame()

        if not rating_df.empty:

            five_star = rating_df[
                rating_df["score"].astype(str) == "5"
            ]

        best_rating_provider = None
        best_rating_percentage = None

        if not five_star.empty:

            best_rating = five_star.loc[
                five_star["percentage"].idxmax()
            ]

            best_rating_provider = best_rating["provider_name"]
            best_rating_percentage = best_rating["percentage"]

        # Highest Survey Rating

        valid_profiles = {
            provider: profile
            for provider, profile in profiles.items()
            if profile["overall_rating"] is not None
        }

        best_survey_provider = None

        if valid_profiles:

            best_survey_provider = max(
                valid_profiles.items(),
                key=lambda item: item[1]["overall_rating"]
            )

        # Highest Developer Response Rate

        best_response = None

        if not response_df.empty:

            best_response = response_df.loc[
                response_df["response_rate"].idxmax()
            ]

        # Most Common Offer Category

        most_common_offer = offers["type"].value_counts().idxmax()

        # =============================================
        # INSIGHT CARDS
        # =============================================

        col1, col2, col3, col4 = st.columns(4)

        with col1:

            st.metric(
                "Largest Offer Catalog",
                largest_catalog_provider,
                f"{largest_catalog_count} offers"
            )

        with col2:

            if best_rating_provider:

                st.metric(
                    "Highest 5-Star Rating Share",
                    normalize_provider(best_rating_provider),
                    f"{best_rating_percentage:.2f}%"
                )

            else:
                st.metric("Highest 5-Star Rating Share", "N/A")

        with col3:

            if best_survey_provider:

                st.metric(
                    "Highest Survey Rating",
                    best_survey_provider[0],
                    f"{best_survey_provider[1]['overall_rating']:.2f} / 5"
                )

            else:
                st.metric("Highest Survey Rating", "N/A")

        with col4:

            if best_response is not None:

                st.metric(
                    "Highest Developer Response Rate",
                    normalize_provider(best_response["provider_name"]),
                    f"{best_response['response_rate']:.2f}%"
                )

            else:
                st.metric("Highest Developer Response Rate", "N/A")

        # =============================================
        # KEY FINDINGS
        # =============================================

        st.markdown("### Key Findings")

        insight_col1, insight_col2 = st.columns(2)

        with insight_col1:

            with st.container(border=True):

                st.markdown("#### Customer Improvement Opportunities")

                if not importance_df.empty:

                    lowest_factor = importance_df.loc[
                        importance_df["satisfaction_score"].idxmin()
                    ]

                    gap = (
                        lowest_factor["importance_score"]
                        - lowest_factor["satisfaction_score"]
                    )

                    st.markdown(
                        f"""
                        - **Lowest Satisfaction:** {lowest_factor['factor']}
                          ({lowest_factor['satisfaction_score']:.2f} / 5).

                        - **Customer Importance:** 
                          {lowest_factor['importance_score']:.2f} / 5.

                        - **Satisfaction Gap:** {gap:.2f} points.
                        """
                    )

                else:
                    st.info("No customer satisfaction data available.")

        with insight_col2:

            with st.container(border=True):

                st.markdown("#### Market Offer Landscape")

                st.markdown(
                    f"""
                    - **Most Common Offer Category:** {most_common_offer}.

                    - **Largest Offer Catalog:** {largest_catalog_provider}.

                    - **Total Offers:** {len(offers):,}.
                    """
                )

        st.caption(
            "These insights reflect the collected Google Play reviews, "
            "telecom offers, and survey responses. Offer counts do not "
            "represent actual market share."
        )

    # =====================================================
    # TAB 2: OFFERS & PRICING
    # =====================================================

    with tab2:

        st.markdown("## Market Offers Analysis")

        # ---------------------------------------------
        # Offers Distribution
        # ---------------------------------------------

        col1, col2 = st.columns(2)

        with col1:

            with st.container(border=True):

                st.markdown("#### Offer Distribution by Provider and Type")

                offers_by_type = (
                    offers.groupby(["provider", "type"])
                    .size()
                    .reset_index(name="Offer Count")
                )

                fig = px.bar(
                    offers_by_type,
                    x="provider",
                    y="Offer Count",
                    color="type",
                    barmode="stack",
                    color_discrete_sequence=px.colors.qualitative.Set2,
                )

                fig.update_layout(
                    height=400,
                    xaxis_title="Provider",
                    yaxis_title="Number of Offers",
                    legend_title="Offer Type",
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        with col2:

            with st.container(border=True):

                st.markdown("#### Market Service Distribution")

                offer_types = (
                    offers.groupby("type")
                    .size()
                    .reset_index(name="Offer Count")
                    .sort_values("Offer Count", ascending=False)
                )

                fig = px.pie(
                    offer_types,
                    names="type",
                    values="Offer Count",
                    hole=0.5,
                )

                fig.update_layout(height=400)

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        # ---------------------------------------------
        # Pricing Analysis
        # ---------------------------------------------

        st.markdown("---")
        st.markdown("## Pricing Analysis")

        col1, col2 = st.columns(2)

        with col1:

            with st.container(border=True):

                st.markdown("#### Average Price per GB")

                data_per_gb = offers[
                    (offers["validity"] >= 28)
                    & (offers["quota_gb"] > 0)
                    & (offers["price_per_gb"] > 0)
                ].copy()

                if not data_per_gb.empty:

                    price_data = (
                        data_per_gb.groupby("provider")["price_per_gb"]
                        .mean()
                        .reset_index()
                    )

                    fig = px.bar(
                        price_data,
                        x="provider",
                        y="price_per_gb",
                        color="provider",
                        color_discrete_map=COMPANY_COLORS,
                        text_auto=".2f",
                    )

                    fig.update_layout(
                        showlegend=False,
                        height=350,
                        xaxis_title="Provider",
                        yaxis_title="Average Price per GB (EGP)",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("Insufficient data for price per GB comparison.")

        with col2:

            with st.container(border=True):

                st.markdown("#### Offer Price Distribution by Service Type")

                price_data = offers.dropna(
                    subset=["price"]
                ).copy()

                if not price_data.empty:

                    fig = px.box(
                        price_data,
                        x="type",
                        y="price",
                        points="outliers",
                    )

                    fig.update_layout(
                        height=350,
                        xaxis_title="Service Type",
                        yaxis_title="Price (EGP)",
                        xaxis_tickangle=-35,
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No pricing data available.")

    # =====================================================
    # TAB 3: CUSTOMER SATISFACTION
    # =====================================================

    with tab3:

        st.markdown("## Customer Satisfaction Analysis")

        if not importance_df.empty:

            # -----------------------------------------
            # Calculate Insights
            # -----------------------------------------

            lowest_satisfaction = importance_df.loc[
                importance_df["satisfaction_score"].idxmin()
            ]

            importance_df["gap"] = (
                importance_df["importance_score"]
                - importance_df["satisfaction_score"]
            )

            largest_gap = importance_df.loc[
                importance_df["gap"].idxmax()
            ]

            total_respondents = (
                respondent_df["respondent_count"].sum()
                if not respondent_df.empty
                else 0
            )

            # -----------------------------------------
            # KPI Cards
            # -----------------------------------------

            st.markdown("### Customer Satisfaction Indicators")

            kpi1, kpi2, kpi3 = st.columns(3)

            with kpi1:

                st.metric(
                    "Total Respondents",
                    f"{total_respondents:,}"
                )

            with kpi2:

                st.metric(
                    "Lowest Satisfaction",
                    f"{lowest_satisfaction['satisfaction_score']:.2f} / 5",
                    lowest_satisfaction["factor"]
                )

            with kpi3:

                st.metric(
                    "Largest Importance-Satisfaction Gap",
                    f"{largest_gap['gap']:.2f}",
                    largest_gap["factor"]
                )

            # -----------------------------------------
            # Importance vs Satisfaction
            # -----------------------------------------

            col1, col2 = st.columns(2)

            with col1:

                with st.container(border=True):

                    st.markdown("#### Importance vs. Satisfaction")

                    comparison_df = importance_df.melt(
                        id_vars=["factor"],
                        value_vars=[
                            "importance_score",
                            "satisfaction_score"
                        ],
                        var_name="metric",
                        value_name="score"
                    )

                    comparison_df["metric"] = comparison_df[
                        "metric"
                    ].map({
                        "importance_score": "Importance",
                        "satisfaction_score": "Satisfaction"
                    })

                    fig = px.bar(
                        comparison_df,
                        x="factor",
                        y="score",
                        color="metric",
                        barmode="group",
                        text_auto=".2f",
                        color_discrete_map={
                            "Importance": "#2563EB",
                            "Satisfaction": "#10B981"
                        }
                    )

                    fig.update_layout(
                        height=400,
                        xaxis_title="Service Factor",
                        yaxis_title="Score",
                        yaxis=dict(range=[0, 5]),
                        legend_title="Metric"
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

            with col2:

                with st.container(border=True):

                    st.markdown("#### Customer Monthly Spending Distribution")

                    if not respondent_df.empty:

                        spending_df = (
                            respondent_df.groupby("spending_category")[
                                "respondent_count"
                            ]
                            .sum()
                            .reset_index()
                            .sort_values(
                                "respondent_count",
                                ascending=False
                            )
                        )

                        fig = px.pie(
                            spending_df,
                            names="spending_category",
                            values="respondent_count",
                            hole=0.5,
                        )

                        fig.update_layout(
                            height=400,
                            legend_title="Monthly Spending",
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )

                    else:
                        st.info("No respondent profile data available.")

            # -----------------------------------------
            # Tenure Distribution
            # -----------------------------------------

            with st.container(border=True):

                st.markdown("#### Customer Tenure Distribution")

                if not respondent_df.empty:

                    tenure_df = (
                        respondent_df.groupby("tenure_category")[
                            "respondent_count"
                        ]
                        .sum()
                        .reset_index()
                    )

                    fig = px.bar(
                        tenure_df,
                        x="tenure_category",
                        y="respondent_count",
                        text="respondent_count",
                    )

                    fig.update_layout(
                        height=320,
                        xaxis_title="Subscription Tenure",
                        yaxis_title="Number of Respondents",
                        showlegend=False,
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No tenure data available.")

        else:
            st.info("No customer satisfaction data is currently available.")

    # =====================================================
    # TAB 4: CUSTOMER EXPERIENCE
    # =====================================================

    with tab4:

        st.markdown("## Customer Experience Analysis")

        # ---------------------------------------------
        # Rating & Sentiment Distribution
        # ---------------------------------------------

        col1, col2 = st.columns(2)

        # Google Play Ratings

        with col1:

            with st.container(border=True):

                st.markdown("#### Google Play Rating Distribution")

                if not rating_df.empty:

                    rating_display = rating_df.copy()
                    rating_display["score"] = (
                        rating_display["score"].astype(str)
                    )

                    fig = px.bar(
                        rating_display,
                        x="provider_name",
                        y="percentage",
                        color="score",
                        barmode="stack",
                        text_auto=".1f",
                        color_discrete_sequence=px.colors.sequential.Blues,
                    )

                    fig.update_layout(
                        height=400,
                        xaxis_title="Provider",
                        yaxis_title="Percentage",
                        yaxis=dict(range=[0, 100]),
                        legend_title="Star Rating",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No rating distribution data available.")

        # Sentiment Distribution

        with col2:

            with st.container(border=True):

                st.markdown("#### Customer Sentiment Distribution")

                if not sentiment.empty:

                    sentiment_labels = {
                        "positive": "Positive",
                        "neutral": "Neutral",
                        "negative": "Negative",
                    }

                    sentiment_display = sentiment.copy()

                    sentiment_display["sentiment_label"] = (
                        sentiment_display["sentiment"].map(
                            sentiment_labels
                        )
                    )

                    fig = px.bar(
                        sentiment_display,
                        x="provider_name",
                        y="percentage",
                        color="sentiment_label",
                        barmode="stack",
                        text_auto=".1f",
                        color_discrete_map={
                            "Positive": "#10B981",
                            "Neutral": "#94A3B8",
                            "Negative": "#EF4444",
                        },
                    )

                    fig.update_layout(
                        height=400,
                        xaxis_title="Provider",
                        yaxis_title="Percentage",
                        yaxis=dict(range=[0, 100]),
                        legend_title="Sentiment",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                else:
                    st.info("No sentiment data available.")

        # ---------------------------------------------
        # Negative Review Trend
        # ---------------------------------------------

        st.markdown("---")

        with st.container(border=True):

            st.markdown("#### Annual Negative Review Trend")

            if not trend_df.empty:

                trend_display = trend_df[
                    trend_df["review_year"] >= 2021
                ].copy()

                if not trend_display.empty:

                    fig = px.line(
                        trend_display,
                        x="review_year",
                        y="negative_percentage",
                        color="provider_name",
                        markers=True,
                        color_discrete_map=COMPANY_COLORS,
                    )

                    fig.update_layout(
                        height=400,
                        xaxis_title="Year",
                        yaxis_title="Negative Reviews (%)",
                        legend_title="Provider",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                    st.caption(
                        "Negative reviews represent ratings of one or two stars. "
                        "2026 data is partial based on the latest available "
                        "database records."
                    )

                else:
                    st.info("No negative review trend data available for this period.")

            else:
                st.info("No negative review trend data available.")

        # ---------------------------------------------
        # Developer Response Rate
        # ---------------------------------------------

        with st.container(border=True):

            st.markdown("#### Developer Response Rate")

            if not response_df.empty:

                response_display = response_df.copy()

                response_display["provider_name"] = (
                    response_display["provider_name"].apply(
                        normalize_provider
                    )
                )

                fig = px.bar(
                    response_display,
                    x="provider_name",
                    y="response_rate",
                    color="provider_name",
                    color_discrete_map=COMPANY_COLORS,
                    text_auto=".1f",
                )

                fig.update_layout(
                    height=350,
                    showlegend=False,
                    xaxis_title="Provider",
                    yaxis_title="Response Rate (%)",
                    yaxis=dict(range=[0, 100]),
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.caption(
                    "Response rate is calculated from reviews with recorded "
                    "developer replies. The absence of recorded replies for WE "
                    "does not necessarily mean that the company never responds."
                )

            else:
                st.info("No developer response data available.")