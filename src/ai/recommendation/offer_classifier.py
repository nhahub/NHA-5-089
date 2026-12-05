import re


# Specialized Offer Keywords
SPECIALIZED_KEYWORDS = [
    "tiktok",
    "youtube",
    "play",
    "gaming",
    "games",
    "music",
    "social",
    "entertainment",
    "mifi",
    "فيسبوك",
    "facebook",
    "واتساب",
    "whatsapp",
    "تيك توك",
    "يوتيوب",
    "العاب",
    "ألعاب",
    "موسيقى",
    "سوشيال", 
    "سوشيال ميديا"
]

AMBIGUOUS_KEYWORDS = ["video", "فيديو"]



# Offer Classification=
def classify_offer(offer):
    """
    Classify an offer into:

    general:
        General internet quota.

    specialized:
        Quota dedicated to specific apps or services.

    ambiguous:
        Cannot confidently determine quota usage.
    """

    title = str(offer.get("offer_title") or "").lower()
    description = str(offer.get("offer_description") or "").lower()

    text = f"{title} {description}"

    # Explicit specialized offers
    for keyword in SPECIALIZED_KEYWORDS:

        if keyword in text:
            return "specialized"

    # Ambiguous offers
    for keyword in AMBIGUOUS_KEYWORDS:

        if keyword in title:
            return "ambiguous"

    # Ambiguous quota units
    quota_unit = str(offer.get("quota_unit") or "").lower()

    if quota_unit in ["units or mbs", "units", "وحدات"]:
        return "ambiguous"

    # General internet
    if quota_unit in ["gb", "mb", "unlimited"]:
        return "general"

    return "ambiguous"


# Quota Normalization
def normalize_quota_to_gb(offer):
    """
    Convert general internet quota into GB.

    Returns:
        float: quota in GB
        None: unlimited or unsupported unit
    """

    quota_amount = offer.get("quota_amount")
    quota_unit = str(offer.get("quota_unit") or "").lower()

    if quota_unit == "unlimited":
        return None

    if quota_amount is None:
        return None

    quota_amount = float(quota_amount)

    if quota_unit == "gb":
        return quota_amount

    if quota_unit == "mb":
        return quota_amount / 1024

    return None


# Quota Type
def get_quota_type(offer):
    """
    Identify quota type.
    """

    quota_unit = str(offer.get("quota_unit") or "").lower()

    if quota_unit == "unlimited":
        return "unlimited"

    if quota_unit in ["gb", "mb"]:
        return "internet"

    if "minute" in quota_unit:
        return "minutes"

    if quota_unit in ["units or mbs", "units"]:
        return "units"

    return "unknown"