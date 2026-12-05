from src.data_loading.connections.database_connection import get_db_connection


# Configuration
PRIOR_STRENGTH = 20
SURVEY_FACTOR_MAPPING = {
    "network": [
        "Network Quality",
        "Internet Quality",
    ],
    "price": [
        "Price",
    ],
    "service": [
        "Customer Service",
    ],
    "app": [
        "Mobile Application",
    ],
}


# Retrieve Survey Data
def retrieve_survey_scores():
    """
    Retrieve average survey ratings per company
    and rating type from the Gold Data Warehouse.
    """

    query = """
        SELECT
            dc.company_name,
            drt.rating_type_name,
            COUNT(fsr.rating_key) AS rating_count,
            AVG(fsr.rating_score) AS avg_rating

        FROM gold.fact_survey_rating fsr

        JOIN gold.fact_survey_response fsresp
            ON fsr.response_key = fsresp.response_key

        JOIN gold.dim_company dc
            ON fsresp.company_key = dc.company_key

        JOIN gold.dim_rating_type drt
            ON fsr.rating_type_key = drt.rating_type_key

        GROUP BY
            dc.company_name,
            drt.rating_type_name

        ORDER BY
            dc.company_name,
            drt.rating_type_name;
    """

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            results = [dict(zip(columns, row)) for row in rows]
            return results

    finally:
        conn.close()


# Aggregate Survey Factors
def aggregate_company_factors(survey_data):
    """
    Aggregate rating types into recommendation factors.

    Network = Average(Network Quality, Internet Quality)

    Other factors:
        Price
        Service
        App
    """

    companies = {}
    for row in survey_data:
        company = row["company_name"]
        rating_type = row["rating_type_name"]
        avg_rating = float(row["avg_rating"])
        rating_count = int(row["rating_count"])

        if company not in companies:
            companies[company] = {}

        companies[company][rating_type] = {"avg_rating": avg_rating, "rating_count": rating_count}

    aggregated = {}
    for company, ratings in companies.items():
        company_factors = {}
        for factor, rating_types in SURVEY_FACTOR_MAPPING.items():
            factor_values = []
            factor_count = 0

            for rating_type in rating_types:
                if rating_type not in ratings:
                    continue

                factor_values.append(ratings[rating_type]["avg_rating"])
                factor_count = max(factor_count, ratings[rating_type]["rating_count"])

            if factor_values:
                company_factors[factor] = {"avg_rating": sum(factor_values) / len(factor_values), "rating_count": factor_count}

        aggregated[company] = company_factors
    return aggregated


# Calculate Global Averages
def calculate_global_averages(company_factors):
    """
    Calculate global average for each factor.

    Each company is weighted equally to avoid larger
    survey groups dominating the global prior.
    """

    global_averages = {}
    factors = SURVEY_FACTOR_MAPPING.keys()

    for factor in factors:
        scores = []
        for company, company_data in company_factors.items():
            if factor in company_data:
                scores.append(company_data[factor]["avg_rating"])

        if scores:
            global_averages[factor] = (sum(scores) / len(scores))

    return global_averages


# Bayesian Smoothing
def apply_bayesian_smoothing(company_factors, global_averages, prior_strength=PRIOR_STRENGTH):
    """
    Apply Bayesian smoothing to company factor ratings.

    Formula:

        Adjusted =
        (n * Company Average + m * Global Average)
        / (n + m)
    """

    adjusted_scores = {}
    for company, factors in company_factors.items():
        adjusted_scores[company] = {}

        for factor, data in factors.items():
            company_average = data["avg_rating"]
            sample_size = data["rating_count"]
            global_average = global_averages.get(factor, company_average)
            adjusted_average = ((sample_size * company_average + prior_strength * global_average) / (sample_size + prior_strength))

            # Convert 1-5 scale to 0-100
            normalized_score = (adjusted_average / 5) * 100
            adjusted_scores[company][factor] = round(normalized_score, 2)

    return adjusted_scores


# Main Function
def get_provider_scores():
    """
    Retrieve, aggregate, and smooth survey scores.

    Returns:
        Dictionary containing provider scores
        for network, price, service, and app.
    """

    survey_data = retrieve_survey_scores()
    company_factors = aggregate_company_factors(survey_data)
    global_averages = calculate_global_averages(company_factors)
    provider_scores = apply_bayesian_smoothing(company_factors, global_averages)
    return provider_scores