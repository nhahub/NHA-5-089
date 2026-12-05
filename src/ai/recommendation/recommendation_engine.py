from src.ai.recommendation.preference_processor import process_preferences
from src.ai.recommendation.offer_retriever import retrieve_offers_for_preferences
from src.ai.recommendation.offer_scorer import calculate_offer_scores
from src.ai.recommendation.provider_scorer import get_provider_scores


# Configuration
PROVIDER_WEIGHT = 0.40
OFFER_WEIGHT = 0.60
OFFERS_FACTOR_BEST_WEIGHT = 0.70
OFFERS_FACTOR_AVERAGE_WEIGHT = 0.30
TOP_N_RECOMMENDATIONS = 3


# Offers Factor
def calculate_offers_factor(scored_offers):
    """
    Calculate dynamic offers factor for each company.

    Offers Factor =
        70% Best Offer Score
        30% Average Offer Score

    The score is calculated from offers matching
    the user's preferences.
    """

    company_offers = {}

    for offer in scored_offers:
        company = offer.get("company_name")
        if company is None:
            continue

        company_offers.setdefault(company, []).append(offer["offer_score"])

    offers_factors = {}

    for company, scores in company_offers.items():
        best_score = max(scores)
        average_score = sum(scores) / len(scores)
        factor_score = (best_score * OFFERS_FACTOR_BEST_WEIGHT + average_score * OFFERS_FACTOR_AVERAGE_WEIGHT)
        offers_factors[company] = round(factor_score, 2)

    return offers_factors


# Provider Score
def calculate_weighted_provider_scores(provider_scores, offers_factors, priority_weights):
    """
    Calculate final provider score based on
    user priorities.

    Includes:
        Network
        Price
        Offers
        Service
        App
    """

    final_provider_scores = {}

    for company, factors in provider_scores.items():
        company_factors = factors.copy()

        # Add dynamic Offers Factor
        company_factors["offers"] = offers_factors.get(company, 0)

        weighted_score = 0
        total_weight = 0

        for factor, weight in priority_weights.items():
            if factor not in company_factors:
                continue

            score = company_factors[factor]
            weighted_score += score * weight
            total_weight += weight

        if total_weight > 0:
            weighted_score /= total_weight

        final_provider_scores[company] = round(weighted_score, 2)

    return final_provider_scores



# Final Recommendation Score
def calculate_final_scores(scored_offers, provider_scores):
    """
    Combine provider score and individual offer score.

    Final Score =
        40% Provider Score
        60% Offer Score
    """

    recommendations = []

    for offer in scored_offers:
        company = offer.get("company_name")
        provider_score = provider_scores.get(company, 0)
        offer_score = offer.get("offer_score", 0)
        final_score = (provider_score * PROVIDER_WEIGHT + offer_score * OFFER_WEIGHT)
        recommendation = offer.copy()
        recommendation["provider_score"] = provider_score
        recommendation["final_score"] = round(final_score, 2)
        recommendations.append(recommendation)

    recommendations.sort(key=lambda x: x["final_score"], reverse=True)

    return recommendations


# Recommendation Engine
def recommend_offers(user_preferences):
    # 1. Process User Preferences
    processed_preferences = process_preferences(user_preferences)

    # 2. Retrieve Matching Offers
    offers = retrieve_offers_for_preferences(processed_preferences)
    if not offers:
        return {"preferences": processed_preferences, "recommendations": [], "message": "No matching offers found."}

    # 3. Score Individual Offers
    scored_offers = calculate_offer_scores(offers, requested_quota=processed_preferences["min_quota"])

    # 4. Retrieve Provider Survey Scores
    provider_scores = get_provider_scores()

    # 5. Calculate Dynamic Offers Factor
    offers_factors = calculate_offers_factor(scored_offers)

    # 6. Calculate Weighted Provider Scores
    weighted_provider_scores = (calculate_weighted_provider_scores(provider_scores, offers_factors, processed_preferences["weights"]))

    # 7. Calculate Final Recommendation Scores
    final_recommendations = calculate_final_scores(scored_offers, weighted_provider_scores)

    # 8. Return Top 3
    top_recommendations = final_recommendations[:TOP_N_RECOMMENDATIONS]

    return {
        "preferences": processed_preferences,
        "offers_retrieved": len(offers),
        "recommendations": top_recommendations,
        "provider_scores": weighted_provider_scores,
        "offers_factors": offers_factors
    }