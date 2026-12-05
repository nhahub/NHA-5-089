from typing import Any


# Configuration
AVAILABLE_FACTORS = {"network", "price", "offers", "service", "app"}
AVAILABLE_SERVICE_TYPES = {"all", "mobile_data", "mobile_plans", "fixed_home", "home_wireless"}


# Priority Processing
def calculate_priority_weights(priorities: dict[str, int],) -> dict[str, float]:
    if set(priorities.keys()) != AVAILABLE_FACTORS:
        raise ValueError("Priorities must contain exactly: "f"{AVAILABLE_FACTORS}")

    for factor, rank in priorities.items():
        if not isinstance(rank, int) or not 1 <= rank <= 5:
            raise ValueError(f"Invalid rank for {factor}: {rank}. " "Rank must be between 1 and 5.")

    raw_weights = {factor: 6 - rank for factor, rank in priorities.items()}
    total_weight = sum(raw_weights.values())
    normalized_weights = {factor: weight / total_weight for factor, weight in raw_weights.items()}
    return normalized_weights


# Preference Processing
def process_preferences(preferences: dict[str, Any],) -> dict[str, Any]:
    budget = preferences.get("budget")
    service_type = preferences.get("service_type", "all")
    min_quota = preferences.get("min_quota", 0)
    priorities = preferences.get("priorities")
    nlp_text = preferences.get("nlp_text", "")
    companies = preferences.get("companies")

    # Budget Validation
    if budget is not None:
        if not isinstance(budget, (int, float)):
            raise ValueError("Budget must be a numeric value.")

        if budget <= 0:
            raise ValueError("Budget must be greater than zero.")

    # Service Type Validation
    if service_type not in AVAILABLE_SERVICE_TYPES:
        raise ValueError(f"Unsupported service type: {service_type}")

   
    # Minimum Quota Validation
    if not isinstance(min_quota, (int, float)):
        raise ValueError("Minimum quota must be numeric.")

    if min_quota < 0:
        raise ValueError("Minimum quota cannot be negative.")

    
    # Priority Weights
    weights = calculate_priority_weights(priorities)


    # NLP Text
    if nlp_text is None:
        nlp_text = ""

    if not isinstance(nlp_text, str):
        raise ValueError("NLP preferences must be a string.")

    nlp_text = nlp_text.strip()

    if companies is not None:
        if not isinstance(companies, list):
            raise ValueError("Companies must be a list.")

        companies = [company.strip() for company in companies if isinstance(company, str) and company.strip()]

        if not companies:
            companies = None

    # Processed Preferences
    processed_preferences = {
        "budget": budget,
        "service_type": service_type,
        "min_quota": min_quota,
        "priorities": priorities,
        "weights": weights,
        "nlp_text": nlp_text,
        "companies": companies,
    }

    return processed_preferences