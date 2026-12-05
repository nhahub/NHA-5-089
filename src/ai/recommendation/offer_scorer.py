import math

# Configuration
OFFER_WEIGHTS = {
    "price": 0.35,
    "quota": 0.40,
    "value": 0.25,
}


# Price Scoring
def calculate_price_scores(offers):
    """
    Cheapest offer gets 100.
    Other offers are scored proportionally based on their price.
    """

    prices = []

    for offer in offers:
        try:
            price = float(offer.get("price_egp"))
            if price > 0:
                prices.append(price)
        except (TypeError, ValueError):
            continue

    if not prices:
        return {}

    min_price = min(prices)
    scores = {}

    for offer in offers:
        offer_key = offer.get("offer_key")

        try:
            price = float(offer.get("price_egp"))

            if price <= 0:
                scores[offer_key] = 0
            else:
                scores[offer_key] = round((min_price / price) * 100, 2)

        except (TypeError, ValueError):
            scores[offer_key] = 0

    return scores


# Quota Scoring
def calculate_quota_scores(offers, requested_quota):
    """
    Score quota based on the user's requested quota.

    If the user specifies a quota:
        Offers meeting the requested quota receive 100.
        Smaller offers receive proportional scores.

    If no quota is specified:
        Scores are normalized against the largest available quota.
        Unlimited offers receive 100.
    """

    scores = {}
    available_quotas = []

    # Collect valid finite quotas
    for offer in offers:
        if offer.get("quota_type") == "unlimited":
            continue

        try:
            quota_gb = float(offer.get("quota_gb"))

            if math.isfinite(quota_gb) and quota_gb > 0:
                available_quotas.append(quota_gb)

        except (TypeError, ValueError):
            continue

    max_quota = max(available_quotas) if available_quotas else 0

    for offer in offers:
        offer_key = offer.get("offer_key")

        if offer.get("quota_type") == "unlimited":
            scores[offer_key] = 100
            continue

        try:
            quota_gb = float(offer.get("quota_gb"))

            if not math.isfinite(quota_gb) or quota_gb <= 0:
                scores[offer_key] = 0
                continue

            if requested_quota is None or requested_quota <= 0:
                if max_quota > 0:
                    score = (quota_gb / max_quota) * 100
                else:
                    score = 0
            else:
                score = min(quota_gb / requested_quota, 1) * 100

            scores[offer_key] = round(score, 2)

        except (TypeError, ValueError):
            scores[offer_key] = 0

    return scores



# Value Scoring
def calculate_value_scores(offers):
    """
    Value = quota in GB / price.

    Best value offer gets 100.
    Other finite offers receive proportional scores.
    Unlimited offers receive 100 as a capped value.
    """

    values = {}

    for offer in offers:
        offer_key = offer.get("offer_key")

        if offer.get("quota_type") == "unlimited":
            values[offer_key] = None
            continue

        try:
            quota_gb = float(offer.get("quota_gb"))
            price = float(offer.get("price_egp"))

            if quota_gb > 0 and price > 0:
                values[offer_key] = quota_gb / price
            else:
                values[offer_key] = 0

        except (TypeError, ValueError):
            values[offer_key] = 0

    valid_values = [value for value in values.values() if value is not None and value > 0]

    if not valid_values:
        return {offer_key: 100 if value is None else 0 for offer_key, value in values.items()}

    best_value = max(valid_values)
    scores = {}

    for offer_key, value in values.items():
        if value is None:
            scores[offer_key] = 100

        elif value <= 0:
            scores[offer_key] = 0

        else:
            scores[offer_key] = round((value / best_value) * 100, 2)

    return scores


# Final Offer Scoring
def calculate_offer_scores(offers, requested_quota=None):
    """
    Calculate final offer scores using weighted factors.
    """

    price_scores = calculate_price_scores(offers)
    quota_scores = calculate_quota_scores(offers, requested_quota)
    value_scores = calculate_value_scores(offers)
    scored_offers = []

    for offer in offers:
        offer_key = offer.get("offer_key")

        price_score = price_scores.get(offer_key, 0)
        quota_score = quota_scores.get(offer_key, 0)
        value_score = value_scores.get(offer_key, 0)

        final_score = (price_score * OFFER_WEIGHTS["price"] + quota_score * OFFER_WEIGHTS["quota"] + value_score * OFFER_WEIGHTS["value"])
        scored_offer = offer.copy()

        scored_offer["price_score"] = price_score
        scored_offer["quota_score"] = quota_score
        scored_offer["value_score"] = value_score

        scored_offer["offer_score"] = round(final_score, 2)
        scored_offers.append(scored_offer)

    scored_offers.sort(key=lambda x: x["offer_score"], reverse=True)
    return scored_offers