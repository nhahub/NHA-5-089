import pandas as pd

from src.data_loading.connections.database_connection import get_db_connection


def load_reviews():
    """Load cleaned reviews from Silver layer."""

    query = """
        SELECT
            review_id,
            provider_name,
            clean_text,
            sentiment,
            review_date
        FROM silver.silver_reviewsdata
        WHERE clean_text IS NOT NULL
          AND TRIM(clean_text) <> ''
    """

    with get_db_connection() as conn:
        df = pd.read_sql(query, conn)

    return df


def prepare_reviews():
    """Clean and deduplicate reviews for embedding."""

    df = load_reviews()

    # Remove duplicates within the same provider
    df = df.drop_duplicates(
        subset=["provider_name", "clean_text"]
    )

    # Rename clean_text to review_text
    df = df.rename(
        columns={"clean_text": "review_text"}
    )

    # Reset index
    df = df.reset_index(drop=True)

    return df


if __name__ == "__main__":
    reviews = prepare_reviews()

    print(f"Prepared reviews: {len(reviews):,}")
    print(reviews.head())
    print(reviews["provider_name"].value_counts())