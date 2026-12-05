from pgvector.psycopg import register_vector

from src.ai.rag.embeddings import EmbeddingService
from src.data_loading.connections.database_connection import get_db_connection


class ReviewRetriever:

    def __init__(self):
        self.embedding_service = EmbeddingService()

    def search(self, query, top_k=5, provider=None, providers=None, sentiment=None):
        """
        Retrieve semantically similar reviews.

        Args:
            query: User question or search text.
            top_k: Number of results per provider when multiple providers are specified.
            provider: Optional single telecom provider.
            providers: Optional list of telecom providers.
            sentiment: Optional sentiment filter.

        Returns:
            Retrieved reviews ranked by similarity.
        """

        # Generate query embedding once
        query_embedding = self.embedding_service.embed_query(query)

        # Support both single and multiple providers
        if providers:
            selected_providers = providers
        elif provider:
            selected_providers = [provider]
        else:
            selected_providers = None

        sql = """
        SELECT
            review_id,
            provider_name,
            review_text,
            sentiment,
            review_date,
            1 - (embedding <=> %s::vector) AS similarity
        FROM review_embeddings
        WHERE (%s::text IS NULL OR LOWER(provider_name) = LOWER(%s))
        AND (%s::text IS NULL OR sentiment = %s)
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
        """

        results = []
        with get_db_connection() as conn:
            register_vector(conn)
            with conn.cursor() as cursor:

                # General search without provider filtering
                if not selected_providers:
                    cursor.execute(sql, (query_embedding, None, None, sentiment, sentiment, query_embedding, top_k))
                    results = cursor.fetchall()

                # Search separately for each provider
                else:

                    for selected_provider in selected_providers:
                        cursor.execute(sql, (query_embedding, selected_provider, selected_provider, sentiment, sentiment, query_embedding, top_k))
                        provider_results = cursor.fetchall()
                        results.extend(provider_results)

        # Rank all retrieved reviews by similarity
        results.sort(
            key=lambda review: review[5],
            reverse=True
        )

        return results