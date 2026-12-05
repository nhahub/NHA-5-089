from src.ai.rag.retrieval import ReviewRetriever
from src.ai.rag.context_builder import ContextBuilder
from src.ai.rag.llm import LLMService
from src.ai.rag.prompt import SYSTEM_PROMPT, build_user_prompt
from src.ai.rag.query_analyzer import QueryAnalyzer


class RAGPipeline:

    def __init__(self, top_k=5):
        self.retriever = ReviewRetriever()
        self.context_builder = ContextBuilder()
        self.llm = LLMService()
        self.query_analyzer = QueryAnalyzer()
        self.top_k = top_k

    def ask(self, question):
        query_analysis = self.query_analyzer.analyze(question)

        providers = query_analysis["providers"]
        sentiment = query_analysis["sentiment"]
        
        # Retrieve reviews based on detected providers
        reviews = self.retriever.search(query=question, top_k=self.top_k,  providers=providers if providers else None, sentiment=sentiment)
        # Build context
        context = self.context_builder.build_reviews_context(reviews)
        # Build prompt
        user_prompt = build_user_prompt(question=question, context=context)
        # Generate answer
        answer = self.llm.generate_response(prompt=user_prompt, system_prompt=SYSTEM_PROMPT)

        return {
            "question": question,
            "query_analysis": query_analysis,
            "answer": answer,
            "retrieved_reviews": reviews,
            "context": context,
        }