from src.ai.recommendation.recommendation_engine import (recommend_offers as run_recommendation_engine)
from src.ai.assistant.preference_extractor import extract_preferences


SERVICE_TYPE_MAPPING = {
    "الكل": "all",
    "فليكس / كنترول": "mobile_plans",
    "إنترنت موبايل": "mobile_data",
    "إنترنت منزلي DSL": "fixed_home",
}


def recommend_offers(
    max_budget: int,
    service_type: str,
    min_gb: int,
    ranks: dict,
    user_text: str = "",
    selected_companies: list = None
):
    # 1. تجهيز التفضيلات الأساسية من UI
    user_preferences = {
        "budget": max_budget,
        "service_type": SERVICE_TYPE_MAPPING[service_type],
        "min_quota": min_gb,
        "priorities": ranks,
        "nlp_text": user_text,
        "companies": selected_companies or None,
    }

    # 2. استخراج التفضيلات من النص باستخدام نفس LLM الموجود في Assistant
    if user_text and user_text.strip():
        extracted_preferences = extract_preferences(user_text)

        if extracted_preferences.get("budget") is not None:
            user_preferences["budget"] = extracted_preferences["budget"]

        extracted_service = extracted_preferences.get("service_type")

        if extracted_service and extracted_service != "all":
            user_preferences["service_type"] = extracted_service

        extracted_quota = extracted_preferences.get("min_quota")

        if extracted_quota is not None and extracted_quota > 0:
            user_preferences["min_quota"] = extracted_quota

    # 3. تشغيل Recommendation Engine
    engine_result = run_recommendation_engine(user_preferences)

    recommendations = engine_result.get("recommendations", [])

    if not recommendations:
        return [], False

    # 4. تجهيز النتائج لتناسب Streamlit UI
    results = []

    for item in recommendations:
        provider = item.get("company_name")

        price = item.get("price_egp")
        quota_gb = item.get("quota_gb")
        final_score = item.get("final_score", 0)

        try:
            price = float(price) if price is not None else None
            quota_gb = float(quota_gb) if quota_gb is not None else None

            price_per_gb = (
                round(price / quota_gb, 2)
                if price is not None and quota_gb and quota_gb > 0
                else None
            )
        except (TypeError, ValueError):
            price_per_gb = None

        # 5. بناء أسباب الترشيح من نتائج Scoring الفعلية
        reasons = [
            f"التقييم النهائي للباقة {round(final_score, 2)}%."
        ]

        provider_score = item.get("provider_score")
        offer_score = item.get("offer_score")

        if provider_score is not None:
            reasons.append(
                f"تقييم الشركة بناءً على أولوياتك {round(provider_score, 2)}%."
            )

        if offer_score is not None:
            reasons.append(
                f"تقييم العرض نفسه {round(offer_score, 2)}%."
            )

        results.append({
            "provider": provider,
            "title": item.get("offer_title"),
            "type": item.get("offer_category", ""),
            "price": price,
            "quota_gb": round(quota_gb, 2) if quota_gb is not None else None,
            "price_per_gb": price_per_gb,
            "validity": item.get("validity_days"),
            "match_pct": round(final_score),
            "reasons": reasons[:3],
        })

    return results, False