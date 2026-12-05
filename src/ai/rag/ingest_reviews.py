import time
import pandas as pd

from src.ai.rag.prepare_reviews import prepare_reviews
from src.ai.rag.embeddings import EmbeddingService
from src.ai.rag.vector_store import (
    insert_embeddings,
    get_embeddings_count,
    get_existing_review_ids
)


def ingest_reviews(
    sample_size=5000,
    batch_size=32
):
    """Generate and store embeddings with resume support."""

    start_time = time.time()

    # ==========================================
    # 1. Prepare source data
    # ==========================================

    reviews = prepare_reviews()

    print(f"Total prepared reviews: {len(reviews):,}")

    # ==========================================
    # 2. Balanced sampling across providers
    # ==========================================

    providers = sorted(reviews["provider_name"].unique())

    provider_sample_size = sample_size // len(providers)

    samples = []

    for provider in providers:

        provider_reviews = reviews[
            reviews["provider_name"] == provider
        ]

        provider_sample = provider_reviews.sample(
            n=provider_sample_size,
            random_state=42
        )

        samples.append(provider_sample)

    reviews = pd.concat(
        samples,
        ignore_index=True
    )

    # Shuffle final sample
    reviews = reviews.sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    print(f"\nTarget sample size: {sample_size:,}")
    print(f"Reviews selected: {len(reviews):,}")

    # ==========================================
    # 3. Display sample statistics
    # ==========================================

    print("\nProvider distribution:")
    print(reviews["provider_name"].value_counts())

    print("\nSentiment distribution:")
    print(reviews["sentiment"].value_counts())

    # ==========================================
    # 4. Resume support
    # ==========================================

    existing_ids = get_existing_review_ids()

    print(f"\nExisting embeddings: {len(existing_ids):,}")

    reviews = reviews[
        ~reviews["review_id"].isin(existing_ids)
    ].copy()

    print(f"New reviews to process: {len(reviews):,}")

    if reviews.empty:

        print("\nAll selected reviews already have embeddings.")
        print("Nothing to process.")

        return

    # ==========================================
    # 5. Initialize embedding model
    # ==========================================

    embedding_service = EmbeddingService()

    total_inserted = 0

    total_batches = (
        len(reviews) + batch_size - 1
    ) // batch_size

    # ==========================================
    # 6. Process batches
    # ==========================================

    for batch_number, start_index in enumerate(
        range(0, len(reviews), batch_size),
        start=1
    ):

        batch = reviews.iloc[
            start_index:start_index + batch_size
        ]

        texts = batch["review_text"].tolist()

        # Generate embeddings
        embeddings = embedding_service.embed_documents(
            texts
        )

        # Insert into PostgreSQL
        inserted = insert_embeddings(
            batch,
            embeddings
        )

        total_inserted += inserted

        print(
            f"Batch {batch_number}/{total_batches} | "
            f"Processed: {len(batch)} | "
            f"Inserted: {inserted} | "
            f"Total inserted: {total_inserted}"
        )

    # ==========================================
    # 7. Final statistics
    # ==========================================

    elapsed_time = time.time() - start_time

    total_stored = get_embeddings_count()

    print("\n" + "=" * 50)
    print("INGESTION COMPLETED")
    print("=" * 50)

    print(f"Target sample size: {sample_size:,}")
    print(f"New reviews processed: {len(reviews):,}")
    print(f"New embeddings inserted: {total_inserted:,}")
    print(f"Total embeddings in DB: {total_stored:,}")
    print(f"Execution time: {elapsed_time:.2f} seconds")

    if elapsed_time > 0:

        print(
            f"Reviews per second: "
            f"{total_inserted / elapsed_time:.2f}"
        )

    print("=" * 50)


# ==========================================
# Main
# ==========================================

if __name__ == "__main__":

    ingest_reviews(
        sample_size=5000,
        batch_size=32
    )