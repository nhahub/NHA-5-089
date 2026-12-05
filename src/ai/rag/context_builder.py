class ContextBuilder:

    @staticmethod
    def build_reviews_context(reviews):

        if not reviews:
            return "No relevant customer reviews were found."

        context_parts = []

        for index, review in enumerate(reviews, start=1):
            (review_id, provider_name, review_text, sentiment, review_date, similarity) = review
            
            review_context = f"""
Review {index}:
Provider: {provider_name}
Sentiment: {sentiment}
Similarity: {similarity:.4f}
Review: {review_text}
"""

            context_parts.append(review_context.strip())

        return "\n\n".join(context_parts)