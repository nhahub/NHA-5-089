import os
import sys
import tempfile
import subprocess

from pathlib import Path
from datetime import datetime

from airflow.sdk import dag, task


PROJECT_DIR = Path(os.getenv("TELESCOPE_PROJECT_DIR", "/opt/airflow/telescope_project"))
AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING")
AZURE_CONTAINER_NAME = os.getenv("AZURE_CONTAINER_NAME", "telescopedata")


def get_container_client():
    from azure.storage.blob import BlobServiceClient

    if not AZURE_CONNECTION_STRING:
        raise ValueError("AZURE_CONNECTION_STRING is not configured")

    service = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
    return service.get_container_client(AZURE_CONTAINER_NAME)


def download_blob(container, blob_name, local_path):
    blob = container.get_blob_client(blob_name)

    with open(local_path, "wb") as file:
        file.write(blob.download_blob().readall())


def upload_blob(container, local_path, blob_name):
    blob = container.get_blob_client(blob_name)

    with open(local_path, "rb") as file:
        blob.upload_blob(file, overwrite=True)


def run_script(module_name, env):
    subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=PROJECT_DIR,
        env=env,
        check=True
    )


@dag(dag_id="telescope_bronze_to_silver", start_date=datetime(2026, 11, 24), schedule=None, 
    catchup=False, tags=["telescope", "bronze", "silver"])
def telescope_bronze_to_silver():

    @task
    def transform_offers():
        container = get_container_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir = Path(temp_dir)
            input_path = temp_dir / "all_offers.json"
            output_path = temp_dir / "cleaned_telecom_offers.csv"
            download_blob(container, "bronze/offers/all_offers.json", input_path)

            env = os.environ.copy()
            env.update({
                "DATA_SOURCE": "local",
                "RAW_DATA_PATH": str(input_path),
                "PROCESSED_DATA_PATH": str(output_path)
            })

            run_script("src.data_transformation.offers_transformation", env)

            if not output_path.is_file():
                raise FileNotFoundError(f"Offers output not found: {output_path}")

            upload_blob(container, output_path, "silver/cleaned_telecom_offers.csv")

    @task
    def transform_reviews():
        container = get_container_client()

        review_files = [
            "com.etisalat_ar_reviews.csv",
            "com.etisalat_en_reviews.csv",
            "com.ucare.we_ar_reviews.csv",
            "com.ucare.we_en_reviews.csv",
            "orange_reviews_ar.csv",
            "orange_reviews_en.csv",
            "vodafone_reviews_ar.csv",
            "vodafone_reviews_en.csv"
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir = Path(temp_dir)
            input_dir = temp_dir / "input"
            output_dir = temp_dir / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            for filename in review_files:
                download_blob(container, f"bronze/reviews/{filename}", input_dir / filename)

            env = os.environ.copy()
            env.update({
                "TELESCOPE_INPUT_DIR": str(input_dir),
                "TELESCOPE_OUTPUT_DIR": str(output_dir),
                "RUN_ML_ARTIFACTS": "false"
            })

            run_script("src.data_transformation.reviews_transformation", env)
            output_path = (output_dir / "cleaned" / "cleaned_reviews.csv")

            if not output_path.is_file():
                raise FileNotFoundError(f"Reviews output not found: {output_path}")

            upload_blob(container, output_path, "silver/reviews/cleaned_reviews.csv")

    @task
    def transform_survey():
        container = get_container_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir = Path(temp_dir)
            input_dir = temp_dir / "input"
            output_dir = temp_dir / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            survey_blobs = [
                blob.name
                for blob in container.list_blobs(name_starts_with="bronze/survey/") 
                if blob.name.lower().endswith(".xlsx")]

            if len(survey_blobs) != 1:
                raise ValueError(
                    "Expected exactly one Excel file in " 
                    f"bronze/survey/, found: {len(survey_blobs)}")

            input_path = input_dir / "survey.xlsx"
            download_blob(container, survey_blobs[0], input_path)
            env = os.environ.copy()
            env.update({"SURVEY_INPUT_PATH": str(input_path), "SURVEY_OUTPUT_DIR": str(output_dir)})
            run_script("src.data_transformation.survey_transformation", env)

            outputs = {
                "survey_responses.csv":
                    "silver/survey/survey_responses.csv",

                "survey_ratings.csv":
                    "silver/survey/survey_ratings.csv",

                "survey_preferences.csv":
                    "silver/survey/survey_preferences.csv"
            }

            for filename, blob_name in outputs.items():
                output_path = output_dir / filename

                if not output_path.is_file():
                    raise FileNotFoundError(f"Survey output not found: {output_path}")

                upload_blob(container, output_path, blob_name)

    transform_offers() >> transform_reviews() >> transform_survey()


telescope_bronze_to_silver()