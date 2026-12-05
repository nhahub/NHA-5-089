from pathlib import Path
from typing import List, Dict
import os

import pandas as pd
import numpy as np
import re
import gc

from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.model_selection import train_test_split
from scipy.sparse import save_npz
from scipy.sparse import load_npz
import joblib


INPUT_DIR = Path(os.getenv("TELESCOPE_INPUT_DIR", r"D:\Depi\Data Engineering\Final Project\data"))
OUTPUT_DIR = Path(os.getenv("TELESCOPE_OUTPUT_DIR", r"D:\Depi\Data Engineering\Final Project\data\processed"))

def build_sources(input_dir: Path) -> List[Dict]:
    return [
        {"path": input_dir / "orange_reviews_ar.csv", "provider": "Orange", "language": "ar"},
        {"path": input_dir / "orange_reviews_en.csv", "provider": "Orange", "language": "en"},
        {"path": input_dir / "vodafone_reviews_ar.csv", "provider": "Vodafone", "language": "ar"},
        {"path": input_dir / "vodafone_reviews_en.csv", "provider": "Vodafone", "language": "en"},
        {"path": input_dir / "com.ucare.we_ar_reviews.csv", "provider": "WE", "language": "ar"},
        {"path": input_dir / "com.ucare.we_en_reviews.csv", "provider": "WE", "language": "en"},
        {"path": input_dir / "com.etisalat_ar_reviews.csv", "provider": "Etisalat", "language": "ar"},
        {"path": input_dir / "com.etisalat_en_reviews.csv", "provider": "Etisalat", "language": "en"},
    ]

def load_reviews(sources: List[Dict]) -> List[pd.DataFrame]:
    loaded_dfs = []
    required_columns = {"reviewId", "content", "score"}

    for source in sources:
        file_path = source["path"]

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        df = pd.read_csv(file_path)

        missing_columns = required_columns - set(df.columns)

        if missing_columns:
            raise ValueError(
                f"Missing columns {missing_columns} in {file_path.name}"
            )

        for column in ["provider", "language"]:
            value = source[column]

            if column not in df.columns:
                df[column] = value
            else:
                df[column] = df[column].fillna("").astype(str).str.strip()
                df[column] = df[column].replace("", value)

        loaded_dfs.append(df)

        print(f"Loaded {file_path.name}: {len(df):,} rows")

    return loaded_dfs


def combine_reviews(dfs: List[pd.DataFrame]) -> pd.DataFrame:
    if not dfs:
        raise ValueError("No DataFrames provided for combining.")

    combined_df = pd.concat(
        dfs,
        ignore_index=True,
        sort=False
    )

    print("\nReviews Combined Successfully!")
    print(f"Total reviews: {len(combined_df):,}")
    print(f"Total columns: {len(combined_df.columns)}")

    return combined_df




def clean_basic_data(df: pd.DataFrame, min_chars: int = 3) -> pd.DataFrame:
    df = df.copy()

    initial_count = len(df)

    # 1. Remove duplicate review IDs
    df = df.drop_duplicates(subset=["reviewId"], keep="first")

    # 2. Remove rows with missing required values
    df = df.dropna(subset=["reviewId", "content", "score"])

    # 3. Normalize content whitespace
    df["content"] = (
        df["content"]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    # 4. Convert score to integer
    score_str = df["score"].astype("string").str.strip()
    valid_score = score_str.str.fullmatch(r"\d+")

    df["score"] = pd.to_numeric(
        score_str.where(valid_score),
        errors="coerce"
    )

    # 5. Convert thumbsUpCount to integer
    if "thumbsUpCount" in df.columns:
        likes_str = df["thumbsUpCount"].astype("string").str.strip()
        valid_likes = likes_str.str.fullmatch(r"\d+")

        df["thumbsUpCount"] = pd.to_numeric(
            likes_str.where(valid_likes),
            errors="coerce"
        ).fillna(0).astype("int64")
    else:
        df["thumbsUpCount"] = 0

    # 6. Filter valid scores and likes
    df = df[
        df["score"].between(1, 5)
        & (df["thumbsUpCount"] >= 0)
        & (df["content"].str.len() >= min_chars)
    ].copy()

    df["score"] = df["score"].astype("int64")

    # 7. Parse review timestamp and extract review date
    if "at" in df.columns:
        df["at"] = pd.to_datetime(df["at"], errors="coerce")
        df["review_date"] = df["at"].dt.date
    else:
        df["at"] = pd.NaT
        df["review_date"] = pd.NaT

    print("\nBasic Cleaning Completed!")
    print(f"Initial reviews: {initial_count:,}")
    print(f"Reviews after cleaning: {len(df):,}")
    print(f"Removed reviews: {initial_count - len(df):,}")

    return df



def filter_by_language(
    df: pd.DataFrame,
    min_latin_ratio: float = 0.8,
    min_arabic_ratio: float = 0.8
) -> pd.DataFrame:

    df = df.copy()

    initial_count = len(df)

    # Count Latin and Arabic characters
    latin_count = df["content"].str.count(r"[A-Za-z]")

    arabic_count = df["content"].str.count(r"[\u0600-\u06FF]")

    # Calculate total alphabetic characters
    total_chars = latin_count + arabic_count

    # Calculate language ratios
    latin_ratio = latin_count.div(total_chars.replace(0, np.nan))
    arabic_ratio = arabic_count.div(total_chars.replace(0, np.nan))

    # Normalize language values
    language = df["language"].astype("string").str.strip().str.lower()

    # Keep reviews matching their expected language
    english_mask = (
        (language == "en")
        & (latin_ratio >= min_latin_ratio)
    )

    arabic_mask = (
        (language == "ar")
        & (arabic_ratio >= min_arabic_ratio)
    )

    df = df[english_mask | arabic_mask].copy()

    print("\nLanguage Filtering Completed!")
    print(f"Initial reviews: {initial_count:,}")
    print(f"Reviews after filtering: {len(df):,}")
    print(f"Removed reviews: {initial_count - len(df):,}")

    print("\nLanguage Distribution After Filtering:")
    print(df["language"].value_counts())

    return df



import re

def normalize_text(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    def normalize_english(text):
        text = str(text).lower()

        # Normalize apostrophes
        text = text.replace("’", "'").replace("`", "'")

        # Remove URLs and emails
        text = re.sub(r"https?://\S+|www\.\S+", " ", text)
        text = re.sub(r"\S+@\S+", " ", text)

        # Keep English letters and apostrophes
        text = re.sub(r"[^a-z']", " ", text)

        # Limit repeated characters to two
        text = re.sub(r"(.)\1{2,}", r"\1\1", text)

        # Remove standalone apostrophes
        text = re.sub(r"(?<![a-z])'|'(?![a-z])", " ", text)

        return re.sub(r"\s+", " ", text).strip()

    def normalize_arabic(text):
        text = str(text)

        # Remove URLs and emails
        text = re.sub(r"https?://\S+|www\.\S+", " ", text)
        text = re.sub(r"\S+@\S+", " ", text)

        # Remove Arabic diacritics and Tatweel
        text = re.sub(r"[\u064B-\u065F\u0640]", "", text)

        # Normalize Alef variants
        text = re.sub(r"[أإآ]", "ا", text)

        # Normalize Taa Marbuta and Alef Maqsura
        text = text.replace("ة", "ه").replace("ى", "ي")

        # Collapse repeated characters
        text = re.sub(r"(.)\1{2,}", r"\1", text)

        # Keep Arabic letters and spaces
        text = re.sub(r"[^\u0621-\u064A\s]", " ", text)

        return re.sub(r"\s+", " ", text).strip()

    # Apply normalization based on language
    english_mask = df["language"].eq("en")
    arabic_mask = df["language"].eq("ar")

    df.loc[english_mask, "clean_text"] = (
        df.loc[english_mask, "content"].apply(normalize_english)
    )

    df.loc[arabic_mask, "clean_text"] = (
        df.loc[arabic_mask, "content"].apply(normalize_arabic)
    )

    # Count empty normalized texts before filtering
    empty_count = (df["clean_text"].str.len() == 0).sum()

    # Remove empty normalized texts
    df = df[df["clean_text"].str.len() > 0].copy()

    print("\nText Normalization Completed!")
    print(f"Reviews after normalization: {len(df):,}")
    print(f"Empty normalized texts removed: {empty_count:,}")

    return df




def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 1. Text-based features
    df["word_count"] = df["clean_text"].str.split().str.len()
    df["char_count"] = df["clean_text"].str.len()
    df["exclam_count"] = df["content"].str.count("!")

    # 2. Date-based features
    review_datetime = pd.to_datetime(
        df["review_date"],
        errors="coerce"
    )

    df["year"] = review_datetime.dt.year.astype("Int64")
    df["month"] = review_datetime.dt.month.astype("Int64")

    # 3. Reply feature
    df["has_reply"] = (
        df["replyContent"]
        .fillna("")
        .astype(str)
        .str.strip()
        .ne("")
        .astype("int64")
    )

    # 4. Sentiment classification
    df["sentiment"] = np.select(
        [
            df["score"].isin([1, 2]),
            df["score"].eq(3),
            df["score"].isin([4, 5])
        ],
        [
            "negative",
            "neutral",
            "positive"
        ],
        default=None
    )

    # 5. Numeric sentiment labels
    sentiment_mapping = {
        "negative": 0,
        "neutral": 1,
        "positive": 2
    }

    df["label"] = df["sentiment"].map(sentiment_mapping)

    # 6. Drop unnecessary personal information
    df = df.drop(
        columns=["userName", "userImage"],
        errors="ignore"
    )

    print("\nFeature Engineering Completed!")
    print(f"Total reviews: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    return df



def tokenize_reviews(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Split clean text into tokens
    df["words"] = df["clean_text"].str.split()

    print("\nTokenization Completed!")
    print(f"Total reviews: {len(df):,}")
    print(f"Total tokens: {df['words'].str.len().sum():,}")

    return df



NEGATION_WORDS = {
    "no", "not", "nor", "neither", "never", "none",
    "nobody", "nothing", "nowhere", "hardly",
    "scarcely", "barely"
}

# English stopwords, preserving negation words
# Load English stopwords from Apache Spark 4.0.5
STOPWORDS_PATH = (
    Path(__file__).resolve().parent
    / "stopwords"
    / "english.txt"
)

SPARK_ENGLISH_STOPWORDS = {
    word.strip().lower()
    for word in STOPWORDS_PATH.read_text(encoding="utf-8-sig").splitlines()
    if word.strip()
}

# Preserve negation words and contractions
ENGLISH_STOPWORDS = {
    word for word in SPARK_ENGLISH_STOPWORDS
    if word not in NEGATION_WORDS and "n't" not in word
}

# Arabic stopwords from the original Spark pipeline
ARABIC_STOPWORDS = {
    "في", "من", "الي", "علي", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
    "اللي", "ده", "دي", "دول", "كده", "بس", "او", "و", "ف", "ب", "ل", "ك",
    "هو", "هي", "هم", "انا", "انت", "انتم", "نحن", "احنا", "كان", "كانت",
    "يكون", "تكون", "جدا", "اوي", "يعني", "عشان", "علشان", "برضو", "كمان",
    "كل", "بعض", "اي", "فيه", "فيها", "منه", "منها", "عليه", "عليها", "ليه"
}



def remove_stopwords(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    def filter_english(tokens):
        return [
            token for token in tokens
            if token not in ENGLISH_STOPWORDS
        ]

    def filter_arabic(tokens):
        return [
            token for token in tokens
            if token not in ARABIC_STOPWORDS
        ]

    # Apply language-specific stopword removal
    english_mask = df["language"].eq("en")
    arabic_mask = df["language"].eq("ar")

    df.loc[english_mask, "filtered"] = (
        df.loc[english_mask, "words"].apply(filter_english)
    )

    df.loc[arabic_mask, "filtered"] = (
        df.loc[arabic_mask, "words"].apply(filter_arabic)
    )

    # Remove reviews with no tokens remaining
    empty_count = df["filtered"].apply(len).eq(0).sum()

    df = df[df["filtered"].apply(len) > 0].copy()

    print("\nStopwords Removal Completed!")
    print(f"Reviews after stopwords removal: {len(df):,}")
    print(f"Reviews with empty tokens removed: {empty_count:,}")

    return df



def audit_and_deduplicate(
    df: pd.DataFrame,
    dedup_remove: bool = True
) -> pd.DataFrame:

    df = df.copy()

    print("\n========== DATA AUDIT ==========")

    # 1. Basic statistics
    print(f"\nTotal reviews: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    # 2. Missing values
    print("\nMissing Values:")
    print(df.isna().sum()[df.isna().sum() > 0])

    # 3. Score distribution
    print("\nScore Distribution:")
    print(df["score"].value_counts().sort_index())

    # 4. Duplicate review IDs
    duplicate_ids = df["reviewId"].duplicated().sum()

    print(f"\nDuplicate Review IDs: {duplicate_ids:,}")

    # 5. Duplicate reviews based on deduplication keys
    dedup_keys = ["provider", "clean_text", "score", "review_date"]

    duplicate_rows = df.duplicated(
        subset=dedup_keys,
        keep=False
    )

    duplicate_count = duplicate_rows.sum()

    print(f"\nDuplicate Rows by Content: {duplicate_count:,}")

    if duplicate_count > 0:
        print("\nDuplicate Examples:")
        print(
            df.loc[
                duplicate_rows,
                dedup_keys + ["provider", "reviewId"]
            ].head(10).to_string(index=False)
        )

    # 6. Empty clean text
    empty_text_count = df["clean_text"].fillna("").str.strip().eq("").sum()

    print(f"\nEmpty Clean Text: {empty_text_count:,}")

    # 7. Deduplication
    if dedup_remove:
        initial_count = len(df)

        df = df.sort_values(
            by=["thumbsUpCount", "at", "reviewId"],
            ascending=[False, False, True],
            na_position="last",
            kind="mergesort"
        )

        df = df.drop_duplicates(
            subset=dedup_keys,
            keep="first"
        ).copy()

        removed_count = initial_count - len(df)

        print("\n========== DEDUPLICATION ==========")
        print(f"Reviews before deduplication: {initial_count:,}")
        print(f"Reviews after deduplication: {len(df):,}")
        print(f"Duplicate reviews removed: {removed_count:,}")

    return df


def save_processed_data(
    df: pd.DataFrame,
    output_dir: str | Path
) -> Path:

    output_dir = Path(output_dir)
    cleaned_dir = output_dir / "cleaned"

    # Exclude intermediate NLP columns
    save_df = df.drop(
        columns=["words", "filtered"],
        errors="ignore"
    ).copy()

    cleaned_dir.mkdir(parents=True, exist_ok=True)

    output_path = cleaned_dir / "cleaned_reviews.csv"

    save_df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nProcessed Data Saved Successfully!")
    print(f"Output path: {output_path}")
    print(f"Saved rows: {len(save_df):,}")
    print(f"Saved columns: {len(save_df.columns)}")
    print(f"File size: {output_path.stat().st_size / (1024 ** 2):.2f} MB")

    return output_path


def create_train_test_split(
    df: pd.DataFrame,
    test_size: float = 0.2,
    seed: int = 42
):

    train_df, test_df = train_test_split(
        df,
        test_size=test_size,
        random_state=seed,
        shuffle=True
    )

    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    print("\nTrain/Test Split Completed!")
    print(f"Total reviews: {len(df):,}")
    print(f"Training reviews: {len(train_df):,}")
    print(f"Testing reviews: {len(test_df):,}")

    print(
        f"Training percentage: "
        f"{len(train_df) / len(df) * 100:.2f}%"
    )

    print(
        f"Testing percentage: "
        f"{len(test_df) / len(df) * 100:.2f}%"
    )

    return train_df, test_df



def apply_tfidf(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    output_dir: str | Path,
    num_features: int = 2**18
):

    output_dir = Path(output_dir)

    print("\n========== TF-IDF PROCESSING ==========")

    # 1. Initialize HashingTF equivalent
    vectorizer = HashingVectorizer(
        n_features=num_features,
        alternate_sign=False,
        norm=None,
        lowercase=False,
        token_pattern=r"(?u)\b\w+\b",
        ngram_range=(1, 1),
        dtype=np.float64
    )

    # Convert pre-tokenized lists into text documents
    train_docs = (
        " ".join(tokens) for tokens in train_df["filtered"]
    )

    test_docs = (
        " ".join(tokens) for tokens in test_df["filtered"]
    )

    # 2. Apply HashingTF
    print("\nApplying HashingTF to training data...")

    train_hash = vectorizer.transform(train_docs)

    print("Training HashingTF shape:", train_hash.shape)

    print("\nApplying HashingTF to testing data...")

    test_hash = vectorizer.transform(test_docs)

    print("Testing HashingTF shape:", test_hash.shape)

    # 3. Fit IDF on training data only
    print("\nFitting IDF on training data...")

    idf_transformer = TfidfTransformer(
        norm=None,
        use_idf=True,
        smooth_idf=True
    )

    idf_transformer.fit(train_hash)

    # Match Spark IDF formula:
    # log((N + 1) / (DF + 1))
    # sklearn adds +1 to this formula, so subtract it.
    idf_transformer.idf_ = idf_transformer.idf_ - 1.0

    # 4. Transform training and testing data
    train_features = idf_transformer.transform(train_hash)
    test_features = idf_transformer.transform(test_hash)

    print("\nTF-IDF Transformation Completed!")
    print("Training TF-IDF shape:", train_features.shape)
    print("Testing TF-IDF shape:", test_features.shape)

    # 5. Save training outputs
    train_dir = output_dir / "train"
    test_dir = output_dir / "test"
    model_dir = output_dir / "tfidf_pipeline"

    train_dir.mkdir(parents=True, exist_ok=True)
    test_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)


    # Save raw HashingTF sparse matrices
    save_npz(
        train_dir / "hashing_features.npz",
        train_hash
    )

    save_npz(
        test_dir / "hashing_features.npz",
        test_hash
    )

    # Remove intermediate NLP columns from metadata
    excluded_columns = ["words", "filtered"]

    train_metadata = train_df.drop(
        columns=excluded_columns,
        errors="ignore"
    )

    test_metadata = test_df.drop(
        columns=excluded_columns,
        errors="ignore"
    )

    assert len(train_metadata) == train_features.shape[0]
    assert len(test_metadata) == test_features.shape[0]

    assert train_metadata["reviewId"].is_unique
    assert test_metadata["reviewId"].is_unique

    train_metadata.to_csv(
        train_dir / "metadata.csv",
        index=False,
        encoding="utf-8-sig"
    )

    test_metadata.to_csv(
        test_dir / "metadata.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Save sparse TF-IDF matrices
    save_npz(
        train_dir / "tfidf_features.npz",
        train_features
    )

    save_npz(
        test_dir / "tfidf_features.npz",
        test_features
    )

    # 6. Save the fitted TF-IDF components
    joblib.dump(
        {
            "vectorizer": vectorizer,
            "idf_transformer": idf_transformer,
            "num_features": num_features
        },
        model_dir / "tfidf_model.joblib"
    )

    print("\nTF-IDF Outputs Saved Successfully!")

    print(f"Training rows: {train_features.shape[0]:,}")
    print(f"Testing rows: {test_features.shape[0]:,}")
    print(f"Number of features: {train_features.shape[1]:,}")

    print(
        f"Training non-zero values: "
        f"{train_features.nnz:,}"
    )

    print(
        f"Testing non-zero values: "
        f"{test_features.nnz:,}"
    )

    return train_features, test_features





def run_preprocessing_pipeline(
    save_cleaned: bool = True,
    input_dir: str | Path = None,
    output_dir: str | Path = None,
    run_ml_artifacts: bool = True
):
    print("\n========== REVIEWS PREPROCESSING PIPELINE ==========")

    input_dir = Path(
        input_dir or os.getenv("TELESCOPE_INPUT_DIR", INPUT_DIR)
    )
    output_dir = Path(
        output_dir or os.getenv("TELESCOPE_OUTPUT_DIR", OUTPUT_DIR)
    )

    sources = build_sources(input_dir)

    # 1. Load and combine reviews
    loaded_dfs = load_reviews(sources)
    combined_df = combine_reviews(loaded_dfs)

    del loaded_dfs
    gc.collect()

    # 2. Basic cleaning
    cleaned_df = clean_basic_data(combined_df)

    del combined_df
    gc.collect()

    # 3. Language filtering
    language_filtered_df = filter_by_language(cleaned_df)

    del cleaned_df
    gc.collect()

    # 4. Text normalization
    normalized_df = normalize_text(language_filtered_df)

    del language_filtered_df
    gc.collect()

    # 5. Feature engineering
    featured_df = engineer_features(normalized_df)

    del normalized_df
    gc.collect()

    # 6. Audit and deduplication
    if run_ml_artifacts:

        # Tokenization is only needed for ML preparation
        tokenized_df = tokenize_reviews(featured_df)

        del featured_df
        gc.collect()

        # Stopwords removal
        stopwords_df = remove_stopwords(tokenized_df)

        del tokenized_df
        gc.collect()

        deduplicated_df = audit_and_deduplicate(
            stopwords_df,
            dedup_remove=True
        )

        del stopwords_df
        gc.collect()

    else:
        # Silver transformation does not need token lists
        deduplicated_df = audit_and_deduplicate(
            featured_df,
            dedup_remove=True
        )

        del featured_df
        gc.collect()

    # 7. Save cleaned Silver dataset
    cleaned_path = None

    if save_cleaned:
        cleaned_path = save_processed_data(
            deduplicated_df,
            output_dir
        )

    total_rows = len(deduplicated_df)

    if not run_ml_artifacts:
        print("\nSilver Reviews Transformation Completed!")

        del deduplicated_df
        gc.collect()

        return {
            "cleaned_path": cleaned_path,
            "total_rows": total_rows
        }

    # 8. Train/Test split
    train_df, test_df = create_train_test_split(
        deduplicated_df,
        test_size=0.2,
        seed=42
    )

    del deduplicated_df
    gc.collect()

    # 9. HashingTF and TF-IDF
    train_features, test_features = apply_tfidf(
        train_df,
        test_df,
        output_dir,
        num_features=2**18
    )

    print("\n========== PIPELINE COMPLETED ==========")

    return {
        "cleaned_path": cleaned_path,
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "train_features_shape": train_features.shape,
        "test_features_shape": test_features.shape
    }


if __name__ == "__main__":
    run_preprocessing_pipeline(save_cleaned=True, run_ml_artifacts=os.getenv("RUN_ML_ARTIFACTS", "true").lower() == "true")