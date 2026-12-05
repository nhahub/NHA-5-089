import pandas as pd
import re
import os
from pathlib import Path


def run_transformation(input_path, output_dir):
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load raw survey Excel file
    df = pd.read_excel(input_path)

    # Rename raw Arabic column headers to clean snake_case identifiers
    df.columns = [
        "raw_timestamp", "raw_company", "raw_tenure",
        "rate_Network Quality", "rate_Internet Quality", "rate_Price",
        "rate_Customer Service", "rate_Mobile Application", "rate_Overall Satisfaction",
        "pref_Network", "pref_Price", "pref_Customer Service",
        "pref_Application", "pref_Offers",
        "raw_spending", "comment_original"
    ]

    # Generate sequential natural primary key
    df.insert(0, "survey_response_id", range(1, len(df) + 1))

    # 2. Standardize Arabic timestamps
    def parse_arabic_timestamp(ts):
        if pd.isna(ts):
            return pd.NaT
   
        # Handle datetime objects and ISO timestamps
        parsed = pd.to_datetime(
            ts,
            errors="coerce",
            format="mixed"
        )

        if not pd.isna(parsed):
            return parsed

        # Fallback for Arabic date strings
        ts = str(ts).strip()

        # Normalize Arabic digits
        arabic_digits = "٠١٢٣٤٥٦٧٨٩"
        english_digits = "0123456789"

        translation = str.maketrans(
            arabic_digits,
            english_digits
        )

        ts = ts.translate(translation)

        # Normalize Arabic AM / PM
        ts = ts.replace("ص", "AM").replace("م", "PM")

        # Try the original expected format
        return pd.to_datetime(
            ts,
            format="%I:%M:%S %p %Y/%m/%d",
            errors="coerce"
        )

    # Parse submission timestamp
    df["submitted_at"] = df["raw_timestamp"].apply(parse_arabic_timestamp)

    # Extract submission date
    df["submission_date"] = df["submitted_at"].dt.date
    
    # 3. Standardize telecom provider names
    company_map = {
        "Vodafone Egypt — فودافون مصر": "Vodafone",
        "Orange Egypt — أورنج مصر": "Orange",
        "WE — وي": "WE",
        "e& Egypt — إي آند مصر": "Etisalat"
    }

    df["company_name"] = df["raw_company"].str.strip().map(company_map)

    # 4. Standardize tenure and spending
    tenure_map = {
        "أقل من 6 أشهر": "Less than 6 months",
        "من 6 أشهر إلى سنتين": "6 months to 2 years",
        "أكثر من سنتين": "More than 2 years"
    }

    spending_map = {
        "أقل من 100 جنيه": "Less than 100 EGP",
        "من 100 إلى أقل من 250 جنيه": "100 to less than 250 EGP",
        "من 250 إلى أقل من 500 جنيه": "250 to less than 500 EGP",
        "من 500 إلى أقل من 800 جنيه": "500 to less than 800 EGP",
        "أكثر من 800 جنيه": "More than 800 EGP"
    }

    df["tenure_category"] = df["raw_tenure"].str.strip().map(tenure_map)
    df["spending_category"] = df["raw_spending"].str.strip().map(spending_map)

    # 5. Extract integer ratings and preference ranks
    rating_cols = [c for c in df.columns if c.startswith("rate_")]
    pref_cols = [c for c in df.columns if c.startswith("pref_")]

    for col in rating_cols + pref_cols:
        extracted = df[col].astype(str).str.extract(r"(\d+)")[0]
        df[col] = pd.to_numeric(extracted, errors="raise").astype(int)

    # 6. NLP eligibility
    placeholder_text = "شاركنا رأيك وتجربتك بحرية"

    def check_nlp_eligibility(text):
        if pd.isna(text):
            return False

        clean = str(text).strip()

        if placeholder_text in clean:
            return False

        letters_only = re.sub(r"[^a-zA-Z\u0600-\u06FF]", "", clean)

        if len(letters_only) < 4:
            return False

        return True

    df["comment_original"] = (df["comment_original"].fillna("").astype(str).str.strip())
    df["is_nlp_eligible"] = df["comment_original"].apply(check_nlp_eligibility)

    # 7. Construct normalized datasets
    survey_responses = df[[
        "survey_response_id", "submitted_at", "submission_date",
        "company_name", "tenure_category", "spending_category",
        "comment_original", "is_nlp_eligible"
    ]].copy()

    survey_ratings = df.melt(
        id_vars=["survey_response_id"],
        value_vars=rating_cols,
        var_name="rating_category",
        value_name="rating_score"
    )

    survey_ratings["rating_category"] = (survey_ratings["rating_category"].str.replace("rate_", "", regex=False))

    survey_preferences = df.melt(
        id_vars=["survey_response_id"],
        value_vars=pref_cols, 
        var_name="preference_factor", 
        value_name="importance_rank"
        )

    survey_preferences["preference_factor"] = (survey_preferences["preference_factor"].str.replace("pref_", "", regex=False))

    # 8. Save Silver outputs
    responses_path = output_dir / "survey_responses.csv"
    ratings_path = output_dir / "survey_ratings.csv"
    preferences_path = output_dir / "survey_preferences.csv"

    survey_responses.to_csv(responses_path, index=False, encoding="utf-8-sig")
    survey_ratings.to_csv(ratings_path, index=False, encoding="utf-8-sig")
    survey_preferences.to_csv(preferences_path, index=False, encoding="utf-8-sig")

    # 9. Data quality validation
    print("Survey Responses count:", len(survey_responses))
    print("Survey Ratings count:", len(survey_ratings))
    print("Survey Preferences count:", len(survey_preferences))
    print("NLP Eligible comments:", survey_responses["is_nlp_eligible"].sum())
    print("Null values check:\n", survey_responses.isnull().sum())

    expected_counts = {"responses": 129, "ratings": 774, "preferences": 645}
    actual_counts = {"responses": len(survey_responses), "ratings": len(survey_ratings), "preferences": len(survey_preferences)}

    if actual_counts != expected_counts:
        print("WARNING: Survey row counts differ from expected values.", actual_counts)

    return {
        "responses_path": str(responses_path),
        "ratings_path": str(ratings_path),
        "preferences_path": str(preferences_path),
        "row_counts": actual_counts
    }


if __name__ == "__main__":
    input_path = os.environ["SURVEY_INPUT_PATH"]
    output_dir = os.environ["SURVEY_OUTPUT_DIR"]

    run_transformation(input_path, output_dir)