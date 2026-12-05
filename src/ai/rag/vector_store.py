from pgvector.psycopg import register_vector

from src.data_loading.connections.database_connection import get_db_connection


def insert_embeddings(reviews, embeddings):
    """
    Insert a batch of review embeddings into PostgreSQL.
    Existing review_ids are skipped.
    """

    query = """
        INSERT INTO review_embeddings (
            review_id,
            provider_name,
            review_text,
            sentiment,
            review_date,
            embedding
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (review_id) DO NOTHING;
    """

    inserted_count = 0

    with get_db_connection() as conn:
        register_vector(conn)

        with conn.cursor() as cursor:
            for review, embedding in zip(
                reviews.itertuples(index=False),
                embeddings
            ):
                cursor.execute(
                    query,
                    (
                        review.review_id,
                        review.provider_name,
                        review.review_text,
                        review.sentiment,
                        review.review_date,
                        embedding
                    )
                )

                inserted_count += cursor.rowcount

    return inserted_count


def get_embeddings_count():
    """Return the total number of stored embeddings."""

    query = "SELECT COUNT(*) FROM review_embeddings;"

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return cursor.fetchone()[0]


def get_existing_review_ids():
    """Return review IDs that already have embeddings stored."""

    query = """
        SELECT review_id
        FROM review_embeddings;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()

    return {row[0] for row in rows}