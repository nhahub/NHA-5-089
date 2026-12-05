import re

class QueryAnalyzer:

    PROVIDERS = {
        "vodafone": ["vodafone", "فودافون"],
        "orange": ["orange", "اورنج", "أورنج"],
        "etisalat": ["etisalat", "اتصالات", "إتصالات"],
        "we": ["we", "وي", "المصرية للاتصالات"],
    }

    COMPARISON_KEYWORDS = [
        "قارن",
        "مقارنة",
        "مقارنه",
        "مين افضل",
        "مين أحسن",
        "مين احسن",
        "افضل من",
        "أحسن من",
        "الفرق بين",
    ]

    NEGATIVE_KEYWORDS = [
        "مشاكل",
        "شكوى",
        "شكاوى",
        "بتشتكي",
        "سيء",
        "وحش",
        "اسوء",
        "أسوأ",
        "ضعيف",
        "بطئ",
        "بطيء",
        "مش شغال",
        "مش شغالة",
        "معاناة",
    ]

    POSITIVE_KEYWORDS = [
        "مميزات",
        "مميز",
        "كويس",
        "جيد",
        "ممتاز",
        "أفضل",
        "افضل",
        "راضي",
        "حلو",
    ]

    def analyze(self, query):
        query_lower = query.lower()
        providers = self._detect_providers(query_lower)
        sentiment = self._detect_sentiment(query_lower)
        intent = self._detect_intent(query_lower, providers)
        return {"original_query": query, "providers": providers, "sentiment": sentiment, "intent": intent}

    def _detect_providers(self, query):
        detected_providers = []
        normalized_query = re.sub(r"[^\w\s]", " ", query.lower())
        words = normalized_query.split()
        for provider, keywords in self.PROVIDERS.items():
            for keyword in keywords:
                keyword = keyword.lower()
                if keyword in words:
                    detected_providers.append(provider)
                    break

                # Handle attached Arabic conjunctions
                for word in words:
                    if word.startswith("و") and word[1:] == keyword:
                        detected_providers.append(provider)
                        break

                if provider in detected_providers:
                    break

        return detected_providers
    
    def _detect_sentiment(self, query):
        if any(keyword in query for keyword in self.NEGATIVE_KEYWORDS):
            return "negative"

        if any(keyword in query for keyword in self.POSITIVE_KEYWORDS):
            return "positive"

        return None

    def _detect_intent(self, query, providers):
        if any(keyword in query for keyword in self.COMPARISON_KEYWORDS):
            return "comparison"

        if self._detect_sentiment(query) == "negative":
            return "complaints"

        if self._detect_sentiment(query) == "positive":
            return "positive_feedback"

        if providers:
            return "provider_analysis"

        return "general"