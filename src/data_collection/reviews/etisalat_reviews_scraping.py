from google_play_scraper import reviews, Sort
import time
import pandas as pd


# SETTINGS
APP_ID = "com.etisalat"
LANG = "en"     #[arabic, english]
COUNTRY = "eg"
TARGET = 50000
BATCH_SIZE = 2000
OUTPUT_FILE = f"etisalat_reviews_{LANG}.csv"


# COLLECT REVIEWS
all_reviews = []
token = None
start = time.time()
print("Starting Etisalat reviews collection...\n")
while len(all_reviews) < TARGET:
    result, token = reviews(
        APP_ID,
        lang=LANG,
        country=COUNTRY,
        sort=Sort.NEWEST,
        count=BATCH_SIZE,
        continuation_token=token
    )

    if not result:
        print("No more reviews.")
        break

    all_reviews.extend(result)

    print(f"Collected: {len(all_reviews):,}")

    if token is None:
        print("No more pages.")
        break


# =========================
# REMOVE DUPLICATES
# =========================

unique_reviews = {
    review["reviewId"]: review
    for review in all_reviews
}

unique_reviews = list(unique_reviews.values())


# CREATE DATAFRAME
df = pd.DataFrame(unique_reviews)



# VALIDATION
if df.empty:
    raise ValueError("No reviews collected.")

if df["reviewId"].duplicated().any():
    raise ValueError("Duplicate review IDs found.")



# SAVE CSV LOCALLY
df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# RESULTS
elapsed = time.time() - start
print("\nCollection completed!")
print(f"Provider:       Etisalat")
print(f"Language:       {LANG}")
print(f"Raw reviews:    {len(all_reviews):,}")
print(f"Unique reviews: {len(unique_reviews):,}")
print(f"Time:           {elapsed:.2f} seconds")
print(f"Local file:     {OUTPUT_FILE}")