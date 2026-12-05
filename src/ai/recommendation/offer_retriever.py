from src.data_loading.connections.database_connection import get_db_connection
from src.ai.recommendation.offer_classifier import ( classify_offer, normalize_quota_to_gb, get_quota_type)

def retrieve_offers(companies=None, company=None, offer_category=None, target_customer=None, min_quota=None, quota_unit=None, min_speed=None, max_price=None, sort_by="price", limit=20, quota_unit_mode=None):
    """
    Retrieve telecom offers from the Gold Data Warehouse
    based on user preferences.
    """

    query = """
        SELECT
            dc.company_name,
            fo.offer_key,
            dof.offer_title,
            fo.offer_category,
            fo.target_customer,
            fo.price_egp,
            fo.quota_amount,
            fo.quota_unit,
            fo.speed_limit,
            fo.speed_unit,
            fo.validity_days,
            fo.offer_description,
            fo.source_url

        FROM gold.fact_offers fo

        JOIN gold.dim_company dc
            ON fo.company_key = dc.company_key

        JOIN gold.dim_offer dof
            ON fo.offer_key = dof.offer_key

        WHERE 1 = 1
    """

    params = []

    # Company filter
    if companies:
        placeholders = ", ".join(["%s"] * len(companies))
        query += f" AND LOWER(dc.company_name) IN ({placeholders})"
        params.extend([c.lower() for c in companies])

    elif company:
        query += " AND LOWER(dc.company_name) = LOWER(%s)"
        params.append(company.lower())

    # Offer category filter
    if offer_category:
        query += " AND LOWER(fo.offer_category) = LOWER(%s)"
        params.append(offer_category)

    # Quota unit filtering
    if quota_unit_mode == "internet":
        query += """
            AND (
                LOWER(fo.quota_unit) IN ('gb', 'mb')
                OR LOWER(fo.quota_unit) = 'unlimited'
            )
        """
    
    # Target customer filter
    if target_customer:
        query += " AND LOWER(fo.target_customer) LIKE LOWER(%s)"
        params.append(f"%{target_customer}%")

    # Minimum quota filter
    if min_quota is not None:
        if quota_unit_mode == "internet":
            query += """
                AND ((LOWER(fo.quota_unit) = 'gb' AND fo.quota_amount >= %s)
                    OR
                    (LOWER(fo.quota_unit) = 'mb' AND fo.quota_amount >= %s)
                    OR
                    LOWER(fo.quota_unit) = 'unlimited')
            """
            params.extend([min_quota, min_quota * 1024,])

        else:
            query += " AND fo.quota_amount >= %s"
            params.append(min_quota)

    # Minimum speed filter
    if min_speed is not None:
        query += " AND fo.speed_limit >= %s"
        params.append(min_speed)

    # Maximum price filter
    if max_price is not None:
        query += " AND fo.price_egp <= %s"
        params.append(max_price)

    # Sorting
    sort_options = {
        "price": "fo.price_egp ASC NULLS LAST",
        "quota": "fo.quota_amount DESC NULLS LAST",
        "speed": "fo.speed_limit DESC NULLS LAST",
        "value": """
            (fo.quota_amount / NULLIF(fo.price_egp, 0)) DESC NULLS LAST
        """
    }

    order_by = sort_options.get(sort_by, sort_options["price"])
    query += f" ORDER BY {order_by}"
    query += " LIMIT %s"
    params.append(limit)
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            results = cursor.fetchall()
            offers = [dict(zip(columns, row)) for row in results]
            return offers

    finally:
        conn.close()


# Preference-Based Retrieval
SERVICE_TYPE_MAPPING = {
    "all": None,
    "mobile_data": "Mobile Data",
    "mobile_plans": "Mobile Plans",
    "fixed_home": "Fixed Home",
    "home_wireless": "Home Wireless",
}


def retrieve_offers_for_preferences(preferences, limit=100):
    """
    Retrieve offers based on user preferences.

    Mobile Data:
        - Exclude specialized and ambiguous offers.
        - Normalize quota to GB.
        - Support unlimited offers.
        - Relax minimum quota gradually if fewer than 3 offers exist.

    Other service types:
        - Apply existing filters.
    """

    service_type = preferences["service_type"]
    budget = preferences["budget"]
    min_quota = preferences["min_quota"]

    offer_category = SERVICE_TYPE_MAPPING.get(service_type)

    if service_type not in SERVICE_TYPE_MAPPING:
        raise ValueError(f"Unsupported service type: {service_type}")

    offers = retrieve_offers(
        companies=preferences.get("companies"),
        offer_category=offer_category,
        max_price=budget,
        quota_unit_mode="internet" if service_type == "mobile_data" else None,
        sort_by="price",
        limit=limit,
    )

    # ==================================================
    # Mobile Data
    # ==================================================

    if service_type == "mobile_data":

        general_offers = []

        for offer in offers:

            if classify_offer(offer) != "general":
                continue

            quota_type = get_quota_type(offer)

            if quota_type == "unlimited":

                offer["quota_gb"] = None
                offer["quota_type"] = "unlimited"
                offer["offer_classification"] = "general"

                general_offers.append(offer)
                continue

            quota_gb = normalize_quota_to_gb(offer)

            if quota_gb is None:
                continue

            offer["quota_gb"] = quota_gb
            offer["quota_type"] = "internet"
            offer["offer_classification"] = "general"

            general_offers.append(offer)

        # --------------------------------------------------
        # Minimum Quota Fallback
        # --------------------------------------------------

        quota_levels = [
            min_quota,
            min_quota * 0.75,
            min_quota * 0.50,
            min_quota * 0.25,
            0,
        ]

        for quota_threshold in quota_levels:

            matched_offers = [
                offer for offer in general_offers
                if offer["quota_type"] == "unlimited"
                or offer["quota_gb"] >= quota_threshold
            ]

            if len(matched_offers) >= 3:

                return matched_offers

        # If even the lowest level has fewer than 3 offers
        return general_offers
    
    # Other Service Types
    processed_offers = []

    for offer in offers:
        quota_type = get_quota_type(offer)

        if quota_type == "unlimited":
            offer["quota_gb"] = None
            offer["quota_type"] = "unlimited"

        elif quota_type == "internet":
            quota_gb = normalize_quota_to_gb(offer)

            offer["quota_gb"] = quota_gb
            offer["quota_type"] = "internet"

        else:
            offer["quota_gb"] = None
            offer["quota_type"] = quota_type

        processed_offers.append(offer)

    if min_quota > 0:
        return [
            offer for offer in processed_offers
            if offer["quota_type"] == "unlimited"
            or (
                offer["quota_gb"] is not None
                and offer["quota_gb"] >= min_quota
            )
        ]

    return processed_offers