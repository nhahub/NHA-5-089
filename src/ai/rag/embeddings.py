from sentence_transformers import SentenceTransformer


MODEL_NAME = "intfloat/multilingual-e5-small"


class EmbeddingService:

    def __init__(self):
        self.model = SentenceTransformer(MODEL_NAME, local_files_only=True)

    def embed_documents(self, texts):
        texts = [
            f"passage: {text}"
            for text in texts
        ]

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        return embeddings

    def embed_query(self, query):
        query = f"query: {query}"

        embedding = self.model.encode(
            query,
            normalize_embeddings=True
        )

        return embedding