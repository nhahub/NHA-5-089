import pandas as pd
import streamlit as st

from src.data_loading.connections.database_connection import get_db_connection


# ألوان الشركات الثابتة في كل الموقع
COMPANY_COLORS = {
    "Vodafone": "#E60000",
    "Orange": "#FF7900",
    "WE": "#5C2D91",
    "e& Egypt": "#00843D",
}


@st.cache_data(ttl=300)
def get_offers_df():
    query = """
        SELECT
            ROW_NUMBER() OVER (
                ORDER BY provider_name, offer_title, offer_type
            ) AS id,
            provider_name,
            offer_title,
            offer_type,
            price_egp,
            quota_amount,
            quota_unit,
            speed_limit,
            speed_unit,
            validity_days,
            target_customer
        FROM silver.silver_offers
        ORDER BY provider_name, offer_title, offer_type;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    df = pd.DataFrame(rows, columns=columns)

    # Convert data quota to GB
    def convert_to_gb(row):
        amount = row["quota_amount"]
        unit = row["quota_unit"]

        if pd.isna(amount) or pd.isna(unit):
            return None

        if unit == "GB":
            return float(amount)
        elif unit == "MB":
            return float(amount) / 1024
        elif unit == "TB":
            return float(amount) * 1024

        return None

    df["quota_gb"] = df.apply(convert_to_gb, axis=1)

    # Keep speed only when measured in Mbps
    df["speed_mbps"] = df.apply(
        lambda row: (
            float(row["speed_limit"])
            if pd.notna(row["speed_limit"])
            and row["speed_unit"] == "Mbps"
            else None
        ),
        axis=1
    )

    df["price_per_gb"] = df.apply(
        lambda row: (
            round(float(row["price_egp"]) /  float(row["quota_gb"]), 2)
            if pd.notna(row["quota_gb"]) and row["quota_gb"] > 0
            and pd.notna(row["price_egp"])
            else None
        ),
        axis=1
    )

    df = df.rename(columns={
        "provider_name": "provider",
        "offer_title": "title",
        "offer_type": "type",
        "price_egp": "price",
        "validity_days": "validity",
        "target_customer": "target"
    })

    return df[["id", "provider", "title", "type", "price", "quota_gb", "speed_mbps", "validity", "target", "price_per_gb"]]


@st.cache_data(ttl=300)
def get_provider_profiles():
    """Build provider profiles using real survey, offers, and reviews data."""

    profiles = {
        "Vodafone": {
            "overall_rating": None,
            "survey_responses": 0,
            "total_offers": 0,
            "avg_price_gb": None,
            "positive_sentiment": None,
            "scores": {
                "network": None,
                "price": None,
                "offers": None,
                "service": None,
                "app": None,
            },
        },
        "Orange": {
            "overall_rating": None,
            "survey_responses": 0,
            "total_offers": 0,
            "avg_price_gb": None,
            "positive_sentiment": None,
            "scores": {
                "network": None,
                "price": None,
                "offers": None,
                "service": None,
                "app": None,
            },
        },
        "WE": {
            "overall_rating": None,
            "survey_responses": 0,
            "total_offers": 0,
            "avg_price_gb": None,
            "positive_sentiment": None,
            "scores": {
                "network": None,
                "price": None,
                "offers": None,
                "service": None,
                "app": None,
            },
        },
        "e& Egypt": {
            "overall_rating": None,
            "survey_responses": 0,
            "total_offers": 0,
            "avg_price_gb": None,
            "positive_sentiment": None,
            "scores": {
                "network": None,
                "price": None,
                "offers": None,
                "service": None,
                "app": None,
            },
        },
    }

    provider_mapping = {
    "Vodafone": "Vodafone",
    "Orange": "Orange",
    "We": "WE",
    "WE": "WE",
    "Etisalat": "e& Egypt",
    }

    with get_db_connection() as conn:
        with conn.cursor() as cursor:

            # 1. Survey ratings
            cursor.execute("""
                SELECT
                    company_name,
                    rating_category,
                    AVG(rating_score) AS avg_rating,
                    COUNT(*) AS rating_count
                FROM silver.silver_survey_responses r
                JOIN silver.silver_survey_ratings sr
                    ON r.response_id = sr.response_id
                GROUP BY company_name, rating_category;
            """)

            for company, category, avg_rating, count in cursor.fetchall():
                provider = provider_mapping.get(company)

                if provider is None:
                    continue

                score = round(float(avg_rating) * 20, 2)

                if category == "Overall Satisfaction":
                    profiles[provider]["overall_rating"] = round(float(avg_rating), 2)
                elif category == "Network Quality":
                    profiles[provider]["scores"]["network"] = score
                elif category == "Price":
                    profiles[provider]["scores"]["price"] = score
                elif category == "Customer Service":
                    profiles[provider]["scores"]["service"] = score
                elif category == "Mobile Application":
                    profiles[provider]["scores"]["app"] = score
                elif category == "Internet Quality":
                    profiles[provider]["scores"]["offers"] = score

            cursor.execute("""
            SELECT
                company_name,
                COUNT(DISTINCT response_id) AS survey_responses
            FROM silver.silver_survey_responses
            GROUP BY company_name;
            """)

            for company, count in cursor.fetchall():
                provider = provider_mapping.get(company)
                if provider:
                    profiles[provider]["survey_responses"] = count
                   
            # 2. Offers count and average price per GB
            cursor.execute("""
                SELECT
                    provider_name,
                    COUNT(*) AS total_offers,
                    ROUND(
                        AVG(
                            price_egp /
                            NULLIF(
                                CASE
                                    WHEN quota_unit = 'GB'
                                        THEN quota_amount
                                    WHEN quota_unit = 'MB'
                                        THEN quota_amount / 1024.0
                                    WHEN quota_unit = 'TB'
                                        THEN quota_amount * 1024.0
                                    ELSE NULL
                                END,
                                0
                            )
                        )::numeric,
                        2
                    ) AS avg_price_gb
                FROM silver.silver_offers
                GROUP BY provider_name;
            """)

            for provider_name, total_offers, avg_price_gb in cursor.fetchall():
                provider = provider_mapping.get(provider_name)

                if provider is None:
                    continue

                profiles[provider]["total_offers"] = total_offers
                profiles[provider]["avg_price_gb"] = (
                    float(avg_price_gb)
                    if avg_price_gb is not None
                    else None
                )

            # 3. Positive sentiment percentage
            cursor.execute("""
                SELECT
                    provider_name,
                    ROUND(
                        COUNT(*) FILTER (
                            WHERE sentiment = 'positive'
                        ) * 100.0 /
                        NULLIF(COUNT(*), 0),
                        2
                    ) AS positive_percentage
                FROM silver.silver_reviewsdata
                WHERE sentiment IS NOT NULL
                GROUP BY provider_name;
            """)

            for provider_name, positive_percentage in cursor.fetchall():
                provider = provider_mapping.get(provider_name)

                if provider is None:
                    continue

                profiles[provider]["positive_sentiment"] = float(
                    positive_percentage
                )

    return profiles

# SENTIMENT ANALYSIS - REAL DATABASE DATA
@st.cache_data(ttl=300)
def get_sentiment_summary():
    """
    Get sentiment counts and percentages for each telecom provider.
    Source: silver.silver_reviewsdata
    """

    query = """
        SELECT
            provider_name,
            sentiment,
            COUNT(*) AS review_count,
            ROUND(
                COUNT(*) * 100.0 /
                SUM(COUNT(*)) OVER (PARTITION BY provider_name),
                2
            ) AS percentage
        FROM silver.silver_reviewsdata
        WHERE sentiment IS NOT NULL
        GROUP BY provider_name, sentiment
        ORDER BY provider_name, sentiment;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)


@st.cache_data(ttl=300)
def get_sentiment_reviews(provider=None, sentiment=None, limit=100):
    """
    Get actual customer reviews with sentiment labels.
    Supports filtering by provider and sentiment.
    """

    query = """
        SELECT
            review_id,
            provider_name,
            content,
            score,
            sentiment,
            review_date
        FROM silver.silver_reviewsdata
        WHERE sentiment IS NOT NULL
    """

    params = []

    if provider and provider != "All":
        query += " AND provider_name = %s"
        params.append(provider)

    if sentiment and sentiment != "All":
        query += " AND sentiment = %s"
        params.append(sentiment)

    query += """
        ORDER BY review_date DESC
        LIMIT %s;
    """

    params.append(limit)

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)


@st.cache_data(ttl=300)
def get_importance_satisfaction():
    """Compare customer importance and satisfaction across matching factors."""

    query = """
        WITH importance AS (
            SELECT
            preference_factor,
            AVG(6 - importance_rank) AS importance_score,
            COUNT(*) AS response_count
            FROM silver.silver_survey_preferences
            GROUP BY preference_factor
        ),
        satisfaction AS (
            SELECT
            rating_category,
            AVG(rating_score) AS satisfaction_score
            FROM silver.silver_survey_ratings
            GROUP BY rating_category
        )
        SELECT
            i.preference_factor AS factor,
            ROUND(i.importance_score::numeric, 2) AS importance_score,
            ROUND(s.satisfaction_score::numeric, 2) AS satisfaction_score,
            i.response_count
        FROM importance i
        INNER JOIN satisfaction s
            ON s.rating_category = CASE i.preference_factor
                WHEN 'Network' THEN 'Network Quality'
                WHEN 'Application' THEN 'Mobile Application'
                ELSE i.preference_factor
            END
        ORDER BY importance_score DESC;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)    

@st.cache_data(ttl=300)
def get_survey_respondent_profile():
    """Get survey respondents distribution by spending and tenure."""

    query = """
        SELECT
            spending_category,
            tenure_category,
            COUNT(*) AS respondent_count
        FROM silver.silver_survey_responses
        GROUP BY spending_category, tenure_category
        ORDER BY respondent_count DESC;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)

@st.cache_data(ttl=300)
def get_rating_distribution():
    """Get Google Play rating distribution by telecom provider."""

    query = """
        SELECT
            provider_name,
            score,
            COUNT(*) AS review_count,
            ROUND(
                COUNT(*) * 100.0 /
                SUM(COUNT(*)) OVER (PARTITION BY provider_name),
                2
            ) AS percentage
        FROM silver.silver_reviewsdata
        WHERE score BETWEEN 1 AND 5
        GROUP BY provider_name, score
        ORDER BY provider_name, score;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)    


@st.cache_data(ttl=300)
def get_negative_review_trend():
    """Get yearly negative rating percentage by telecom provider."""

    query = """
        SELECT
            provider_name,
            EXTRACT(YEAR FROM review_date)::integer AS review_year,
            COUNT(*) FILTER (WHERE score <= 2) AS negative_reviews,
            COUNT(*) AS total_reviews,
            ROUND(
                COUNT(*) FILTER (WHERE score <= 2) * 100.0 /
                NULLIF(COUNT(*), 0),
                2
            ) AS negative_percentage
        FROM silver.silver_reviewsdata
        WHERE review_date IS NOT NULL
          AND score BETWEEN 1 AND 5
        GROUP BY
            provider_name,
            EXTRACT(YEAR FROM review_date)
        ORDER BY
            review_year,
            provider_name;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)


@st.cache_data(ttl=300)
def get_developer_response_summary():
    """Get developer response statistics by telecom provider."""

    query = """
        SELECT
            provider_name,
            COUNT(*) AS total_reviews,
            COUNT(*) FILTER (WHERE has_reply = TRUE) AS replied_reviews,
            COUNT(*) FILTER (WHERE has_reply = FALSE) AS unreplied_reviews,
            ROUND(
                COUNT(*) FILTER (WHERE has_reply = TRUE) * 100.0 /
                NULLIF(COUNT(*), 0),
                2
            ) AS response_rate
        FROM silver.silver_reviewsdata
        GROUP BY provider_name
        ORDER BY response_rate DESC;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [desc.name for desc in cursor.description]

    return pd.DataFrame(rows, columns=columns)