<div align="center">

<img src="docs/images/WhatsApp Image 2026-12-05 at 9.20.46 PM.jpeg" alt="TeleScope.ai" width="100%" />

### TeleScope.ai — See the bigger picture.
### Egyptian Telecom Market Intelligence Platform

<p>
  <img src="https://img.shields.io/badge/Python-blue?logo=python" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql" />
  <img src="https://img.shields.io/badge/Apache_Airflow-017CEE?logo=apacheairflow" />
  <img src="https://img.shields.io/badge/Azure_Blob_Storage-0089D6?logo=microsoftazure" />
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit" />
  <img src="https://img.shields.io/badge/pgvector-336791" />
</p>

<p>
  <a href="#overview">Overview</a> •
  <a href="#problem-statement--objectives">Objectives</a> •
  <a href="#data-sources--collection">Data Sources</a> •
  <a href="#architecture--data-pipeline">Architecture</a> •
  <a href="#data-warehouse-design">Data Warehouse</a> •
  <a href="#ai--analytics-components">AI & Analytics</a> •
  <a href="#streamlit-application">Dashboard</a> •
  <a href="#setup--execution">Setup</a> •
  <a href="#project-results">Results</a> •
  <a href="#team">Team</a>
</p>

</div>

---

## Overview

**TeleScope.ai** is an Egyptian telecom market intelligence platform that consolidates customer application reviews, customer survey responses, and telecom offers into a structured data environment.

The platform combines Data Engineering, Data Warehousing, Analytics, and AI-assisted decision support to help users:

- Explore customer feedback and experiences.
- Compare Egyptian telecom providers using available review and survey indicators.
- Understand and explore available telecom offers.
- Retrieve relevant customer reviews through semantic search.
- Receive offer recommendations based on their requirements.
- Ask questions through an AI assistant connected to project data tools.

The platform currently covers four major Egyptian telecommunications providers:

- WE
- Orange
- Vodafone
- Etisalat (e& Egypt)

> **Architecture status:** TeleScope.ai uses a hybrid deployment. Azure Blob Storage hosts the data lake, and Azure Database for PostgreSQL hosts the Data Warehouse. Apache Airflow currently orchestrates Bronze-to-Silver transformations only. Separate Python scripts load Silver data into PostgreSQL, while Gold SQL Views are maintained in PostgreSQL.

---

## Problem Statement & Objectives

Telecom customers often need to compare providers and offers using information scattered across application reviews, survey feedback, and offer descriptions. These sources differ in structure and content, making direct comparison difficult and time-consuming.

TeleScope.ai addresses this challenge by:

1. Consolidating reviews, survey responses, and telecom offers.
2. Applying repeatable data cleaning, validation, normalization, and transformation.
3. Integrating structured data into a PostgreSQL Data Warehouse.
4. Providing dashboard pages for exploration, sentiment summaries, and provider comparison.
5. Retrieving relevant customer reviews through Retrieval-Augmented Generation (RAG).
6. Recommending available offers using user constraints and a rule-based scoring and ranking approach.
7. Providing an AI assistant that can invoke project tools to search reviews and retrieve offer recommendations.

**Intended outcome:** An explainable decision-support experience, not a replacement for official provider information or a guarantee of network quality.

---

## Scope & Stakeholders

### In Scope

- Collection and integration of Google Play reviews, telecom offers, and customer surveys.
- Azure Blob Storage data lake with Bronze and Silver layers.
- Airflow-orchestrated Python/Pandas transformations from Bronze to Silver.
- Separate loading of Silver datasets into Azure Database for PostgreSQL.
- PostgreSQL dimensional Data Warehouse with Gold SQL Views.
- Sentiment labeling based on Google Play star ratings and supporting text preprocessing.
- RAG-based review retrieval.
- Hybrid rule-based offer recommendation.
- Tool-enabled AI assistant.
- Streamlit dashboard, testing, and documentation.

### Not Currently Implemented

- Real-time streaming as a core pipeline capability.
- A native mobile application.
- Integration with telecom providers' internal operational systems.
- Guaranteed coverage of every review or every active telecom offer.
- Training a Large Language Model from scratch.
- Live measurement or prediction of network coverage and performance.
- Full end-to-end Airflow orchestration of collection, warehouse loading, and Gold refresh.
- Fully cloud-hosted deployment of all processing and application components.
- A trained supervised sentiment classifier.

### Stakeholders

| Stakeholder | Interest / Role |
|---|---|
| DEPI supervisor and evaluators | Review project design, implementation, testing, and outcomes. |
| Project team | Design, implement, integrate, test, and document the solution. |
| Telecom customers / platform users | Explore provider feedback and available offers. |
| Telecom providers | Represented indirectly through publicly available app feedback and offer information. |
| Analysts and decision-makers | Explore aggregated trends and compare providers. |

---

## Data Sources & Collection

TeleScope.ai integrates three main categories of data.

### 1. Google Play Application Reviews

Customer reviews collected from telecom provider applications using `google-play-scraper`.

Available attributes include:

- Review text and identifier.
- Star rating.
- Review timestamp.
- Application version where available.
- Available review engagement and reply metadata.

### 2. Telecom Offers

Telecom offers collected from provider-facing web sources using Python web collection tools, including BeautifulSoup and Selenium.

Available attributes include:

- Provider.
- Offer title and type.
- Price.
- Data quota.
- Speed where available.
- Validity period.
- Target customer category where available.

### 3. Customer Surveys

Survey responses supplied through an Excel workbook (`.xlsx`), capturing customer experience, satisfaction ratings, preferences, spending categories, tenure, and open-ended comments.

The survey transformation produces three structured datasets:

- `survey_responses.csv`
- `survey_ratings.csv`
- `survey_preferences.csv`

### Data Source Considerations

- Google Play reviews represent users who chose to leave application feedback.
- Survey findings depend on the sample size, survey design, and respondent coverage.
- Telecom offers may change as providers update prices, quotas, validity periods, and eligibility conditions.
- The platform does not claim complete coverage of all customers or all market offers.

---

## Architecture & Data Pipeline

### Current Hybrid Architecture

```mermaid
flowchart TD
    A[Google Play Reviews] --> D[Collection / Input Stage]
    B[Telecom Offers] --> D
    C[Customer Surveys] --> D

    D --> E[Azure Blob Storage<br/>Bronze - Raw Data]
    E --> F[Apache Airflow<br/>Docker Containers - Local]
    F --> G[Python / Pandas<br/>Transformations]
    G --> H[Azure Blob Storage<br/>Silver - Cleaned Data]
    H --> I[Separate Python Loading Scripts]
    I --> J[Azure Database for PostgreSQL]
    J --> K[Gold SQL Views]
    K --> L[Streamlit Dashboard]
    K --> M[AI & Analytics Components]
```

### Bronze Layer — Azure Blob Storage

Bronze is the raw landing layer in Azure Blob Storage. It stores collected source datasets before the current transformation workflow, preserving source information as much as possible.

**Responsibilities:**

- Store raw reviews, offers, and survey inputs.
- Provide centralized cloud object storage.
- Supply input datasets to transformation workflows.

### Silver Layer — Azure Blob Storage

Silver contains cleaned and standardized datasets produced through Python and Pandas transformations.

Processing includes:

- Data cleaning and validation.
- Provider and attribute standardization.
- Missing and inconsistent value handling.
- Review text preprocessing.
- Survey structuring into response, rating, and preference datasets.
- Offer cleaning and standardization.

### Apache Airflow Orchestration

Apache Airflow runs in local Docker containers and orchestrates the current Bronze-to-Silver workflow.

The DAG is named `telescope_bronze_to_silver` and contains three sequential tasks:

| Task | Responsibility |
|---|---|
| `transform_offers` | Transform raw telecom offers into cleaned Silver data. |
| `transform_reviews` | Clean and standardize application review datasets. |
| `transform_survey` | Transform survey input into response, rating, and preference datasets. |

The tasks run sequentially: each task starts after the previous task succeeds.

**Current orchestration boundary:**

- Data collection is separate from the current Airflow DAG.
- Airflow orchestrates Bronze-to-Silver transformations.
- Separate Python scripts load Silver datasets into PostgreSQL.
- Gold SQL Views are maintained in PostgreSQL.

### Silver-to-Warehouse Loading

Separate Python loading scripts read the Silver datasets from Azure Blob Storage and load them into Azure Database for PostgreSQL. This is a distinct process from the current Airflow DAG.

---

## Data Warehouse Design

The Data Warehouse is hosted on **Azure Database for PostgreSQL** and follows a dimensional model with **10 dimensions and 5 fact tables**. The Gold layer is implemented through PostgreSQL SQL Views.

### Silver Tables

| Silver Table | Description |
|---|---|
| `silver_reviewsdata` | Cleaned and standardized application review records. |
| `silver_offers` | Cleaned telecom offer records. |
| `silver_survey_responses` | Survey response records. |
| `silver_survey_ratings` | Survey rating records. |
| `silver_survey_preferences` | Survey preference records. |

### Dimension Tables (10)

| Dimension | Purpose |
|---|---|
| `dim_company` | Telecom provider reference. |
| `dim_date` | Date attributes for time-based analysis. |
| `dim_app_version` | Application version reference. |
| `dim_rating_type` | Rating classification reference. |
| `dim_preference_factor` | Survey preference factor reference. |
| `dim_spending` | Customer spending category reference. |
| `dim_tenure` | Customer tenure category reference. |
| `dim_offer_type` | Telecom offer type reference. |
| `dim_target_customer` | Target customer category reference. |
| `dim_offer` | Offer reference and descriptive attributes. |

### Fact Tables (5)

| Fact Table | Purpose |
|---|---|
| `fact_reviews` | Review-level analytical facts and dimensional relationships. |
| `fact_offers` | Offer-level facts; offer category is included in this fact. |
| `fact_survey_response` | Survey response facts. |
| `fact_survey_rating` | Survey rating facts. |
| `fact_survey_preference` | Survey preference facts. |

### Gold Layer

The Gold layer currently contains **15 PostgreSQL SQL Views** built on top of the warehouse model. These views provide query-ready structures for dashboard analytics and provider comparisons.

The Gold layer is not a separate physical data lake layer in the current implementation.

---

## Data Quality & Transformation

The transformation workflows apply data quality and standardization steps to prepare source data for analysis.

Confirmed activities include:

- Missing-value handling for required and relevant fields.
- Duplicate record removal.
- Data type conversion and validation.
- Text cleaning and normalization.
- Schema validation.
- Provider-name standardization across source datasets.
- Review score validation and timestamp parsing.
- Language-specific normalization for Arabic and English review content.

### Review Text Preprocessing

The review preprocessing workflow combines source files, validates required fields, removes duplicate review identifiers, filters invalid or incomplete records, normalizes text, validates scores, and derives useful metadata such as word count, character count, date parts, and reply presence.

**Arabic normalization includes:**

- Removing diacritics and tatweel.
- Normalizing Arabic letter variants.
- Reducing repeated characters.
- Removing URLs and email addresses.

**English normalization includes:**

- Lowercasing.
- URL and email removal.
- Apostrophe normalization.
- Repeated-character reduction.
- Keeping relevant English characters.

These steps improve consistency for analysis and retrieval. They do not, by themselves, establish the accuracy of a predictive sentiment model.

---

## AI & Analytics Components

### 1. Sentiment Analysis — Current Methodology

The current dashboard sentiment labels are derived directly from Google Play star ratings:

| Google Play Score | Sentiment Label | Encoded Label |
|---|---|---:|
| 1–2 stars | Negative | 0 |
| 3 stars | Neutral | 1 |
| 4–5 stars | Positive | 2 |

The preprocessing workflow also prepares text features, including:

- Tokenization.
- Stopword removal.
- `HashingVectorizer` with `2^18` (262,144) features.
- TF-IDF transformation.
- An 80/20 train/test split.

**Important distinction:** No supervised sentiment classifier training or inference is currently implemented in the reviewed pipeline. TF-IDF is a text feature transformation, not a sentiment classifier. Therefore, no classifier Accuracy, Precision, Recall, or F1-score is reported. Dashboard sentiment reflects rating-derived labels, not model-predicted sentiment.

### 2. Retrieval-Augmented Generation (RAG)

The RAG component supports natural-language questions grounded in retrieved customer reviews.

| Component | Technology / Method |
|---|---|
| Embedding model | `intfloat/multilingual-e5-small` |
| Embedding dimensions | 384 |
| Vector storage | PostgreSQL with `pgvector` |
| Retrieval | Semantic search over review embeddings |
| Generation | LLM accessed through the Groq API using retrieved review context |

RAG retrieves relevant review evidence to support contextual answers and summaries. Its output depends on the coverage and relevance of indexed records and should not be interpreted as a statistically representative survey of all telecom customers.

### 3. Hybrid Recommendation System

The recommendation system combines **rule-based filtering with scoring and ranking**. It does not currently use a trained ML recommendation model.

The workflow:

1. Filters offers using user constraints such as budget, minimum internet quota, service type, and offer eligibility.
2. Scores eligible offers and providers using factors that include price, quota, offer value, provider evaluation, and user priorities.
3. Returns a shortlist of up to three recommendations with explanatory reasons.

### 4. AI Assistant

The AI assistant integrates an LLM with project tools through function/tool calling.

Confirmed tools include:

- `recommend_offers` — retrieves offer recommendations from the recommendation system.
- `search_reviews` — searches review data to provide relevant customer review context.

The assistant is designed to invoke project functionality rather than rely only on static responses. Offer details and recommendations should be grounded in the actual tool outputs.

---

## Streamlit Application

The Streamlit dashboard is the primary user-facing interface and currently runs locally. It exposes six main sections:

| Section | Description |
|---|---|
| **Overview** | High-level view of telecom market data and key indicators. |
| **Explorer** | Explore and filter available project data. |
| **Sentiment Analysis** | View review sentiment summaries based on rating-derived labels. |
| **Provider Comparison** | Compare providers using available review and survey indicators. |
| **Recommendation System** | Enter user constraints and view ranked telecom offers. |
| **AI Assistant** | Ask natural-language questions using review-search and offer-recommendation tools. |

The dashboard depends on the underlying PostgreSQL data, retrieval components, and recommendation services.

---

## Deployment Architecture

TeleScope.ai currently uses a **hybrid deployment model**, not a fully cloud-hosted architecture.

| Component | Current Hosting |
|---|---|
| Azure Blob Storage (Bronze / Silver) | Azure Cloud |
| Azure Database for PostgreSQL | Azure Cloud |
| Apache Airflow | Local Docker containers |
| Airflow-managed transformations | Dockerized local execution |
| Separate Python loading scripts | Local project execution environment |
| AI and analytics components | Local project environment, connected to cloud data services and an external LLM API |
| Streamlit dashboard | Local execution environment |

This separation is intentional in the current implementation: the data lake and warehouse are cloud services, while orchestration and the user-facing application run locally.

---

## Testing & Validation

The project has been tested across its principal data, warehouse, AI, and application components.

| Test Area | Validation |
|---|---|
| Bronze-to-Silver pipeline | Verified transformation workflow and cleaned output generation. |
| Silver-to-PostgreSQL loading | Verified Silver datasets load into PostgreSQL and populate warehouse tables. |
| Gold layer | Checked dimensional model and SQL View outputs: 10 dimensions, 5 facts, and 15 views. |
| RAG | Tested review retrieval against user questions. |
| Recommendation system | Tested recommendations against user-provided constraints. |
| AI Assistant | Tested tool invocation and returned results. |
| Streamlit dashboard | Tested all six dashboard sections and their displayed data and functions. |

Sentiment classifier evaluation metrics are not reported because a supervised classifier is not currently trained or used.

---

## Project Results

The following figures represent the latest recorded project dataset and warehouse structure documented by the team.

| Measure | Current Recorded Result |
|---|---:|
| Google Play reviews | Approximately 540,000–617,642 |
| Telecom offers | 306 |
| Survey responses | 129 |
| Survey ratings | 774 |
| Survey preferences | 645 |
| Warehouse dimensions | 10 |
| Warehouse facts | 5 |
| Gold SQL Views | 15 |
| Telecom providers | 4 |

The review count is intentionally represented as a range because the dataset may change as additional records are collected or refreshed. The upper value is the latest recorded count available at the time of documentation.

### Latest Bronze-to-Silver Survey Run

The Airflow survey transformation completed successfully with:

| Output | Rows |
|---|---:|
| Survey responses | 129 |
| Survey ratings | 774 |
| Survey preferences | 645 |
| NLP-eligible comments | 115 |

All three transformed survey files were successfully uploaded to Azure Blob Storage.

These figures describe the recorded project dataset and should not be interpreted as complete coverage of the Egyptian telecom market.

---

## Limitations & Responsible Interpretation

- Review sentiment is inferred from star ratings through a fixed mapping; it is not the output of a trained sentiment classifier.
- No supervised sentiment classifier evaluation metrics are currently available.
- Google Play reviews reflect app users who chose to leave feedback and may not represent all subscribers.
- Survey conclusions depend on sample size, survey design, and respondent coverage.
- Offer data can become outdated as providers change prices, quotas, validity periods, or eligibility conditions.
- RAG answers depend on the quality, coverage, and relevance of indexed review records.
- AI-generated explanations should be treated as decision support and checked against source records where precision matters.
- The platform does not measure actual radio/network coverage, speed, or service availability in real time.

---

## Future Enhancements

The following are proposed improvements and are **not part of the current implemented architecture**.

### 1. Unified End-to-End Airflow Orchestration

- Extend Airflow to orchestrate source ingestion into Bronze.
- Coordinate data preparation across the data lake and warehouse.
- Orchestrate Silver-to-PostgreSQL loading.
- Build and refresh the Gold layer through scheduled, dependency-managed tasks.
- Centralize scheduling, dependency management, monitoring, retries, and operational visibility.

### 2. Cloud Deployment

Move locally hosted Airflow, processing workloads, and the Streamlit dashboard to an appropriate cloud environment.

### 3. Sentiment Analysis Improvement

Train and evaluate a supervised sentiment classifier using prepared review text features and rating-derived labels. This should include explicit model selection, a leakage-aware train/test strategy, and appropriate evaluation metrics.

### 4. Additional Operational Improvements

- Introduce automated freshness checks and monitoring for changing telecom offers.
- Expand data quality checks and track rejected or quarantined records.
- Track source provenance and processing timestamps consistently.
- Improve RAG coverage and retrieval evaluation as the indexed dataset grows.
- Add repeatable integration and regression tests for data, AI, and dashboard components.

---

## Project Timeline

The project planning window recorded in the proposal is **September 26 – December 4, 2026**.

| Phase | Planned Window / Milestone |
|---|---|
| Planning and analysis | October 2 – October 16, 2026 |
| Implementation | October 16 – November 30, 2026 |
| Final testing and presentation | December 4, 2026 |
| Initial version milestone | v1.0 – October 27, 2026 (proposal milestone) |

These are planning milestones from the project materials, not a detailed task-level execution log.

---

## Technology Stack

| Area | Technologies / Tools |
|---|---|
| Programming and processing | Python, Pandas |
| Web data collection | `google-play-scraper`, BeautifulSoup, Selenium |
| Data lake | Azure Blob Storage |
| Orchestration and containers | Apache Airflow, Docker |
| Data Warehouse | Azure Database for PostgreSQL, PostgreSQL SQL |
| Vector retrieval | `pgvector` |
| Text representation | `intfloat/multilingual-e5-small`, HashingVectorizer, TF-IDF preprocessing |
| LLM integration | Groq API |
| Application and visualization | Streamlit |
| Data exchange | CSV, Excel/XLSX |
| Version control | Git, GitHub |

Technology versions and deployment resource sizes should be added only after checking the final repository and runtime configuration.

---

## Setup & Execution

### Prerequisites

- Git
- Python (use the version supported by the project's `requirements.txt` and runtime configuration)
- Docker Desktop with Docker Compose
- Access to the project's Azure Blob Storage account and Azure Database for PostgreSQL
- Required external API credentials for the AI assistant

### 1. Clone the Repository

```bash
git clone https://github.com/mostafaabdelkader1045/TeleScope.git
cd TeleScope
```

### 2. Configure Environment Variables

Create a local `.env` file from the provided example:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
cp .env.example .env
```

Fill in the required values using credentials provided securely by the project administrator. Do not commit `.env` or expose connection strings, API keys, passwords, or tokens.

The runtime configuration includes credentials and settings for the services used by the project, such as Azure Blob Storage, PostgreSQL, Airflow, and the LLM provider.

### 3. Install Python Dependencies

```bash
python -m venv .venv
```

Activate the environment:

**Windows**

```powershell
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

Install project dependencies:

```bash
pip install -r requirements.txt
```

### 4. Start the Airflow Environment

From the repository root, use the Airflow Compose file:

```bash
docker compose --env-file .env -f Docker/airflow/docker-compose.yml up -d
```

Check service status:

```bash
docker compose --env-file .env -f Docker/airflow/docker-compose.yml ps
```

Open the Airflow interface:

```text
http://localhost:8080
```

Enable and trigger the `telescope_bronze_to_silver` DAG from the Airflow UI.

The current DAG processes the three datasets sequentially:

1. Offers
2. Reviews
3. Survey

Stop the Airflow environment when it is no longer needed:

```bash
docker compose --env-file .env -f Docker/airflow/docker-compose.yml down
```

> **Note:** Airflow orchestrates Bronze-to-Silver transformations only. Silver-to-PostgreSQL loading and Gold View creation are separate operations in the current architecture.

### 5. Database Access

The Data Warehouse is hosted on Azure Database for PostgreSQL. Use the database connection settings supplied by the project administrator and the project's database connection configuration.

Do not publish database passwords, connection strings, or private network details in this repository.

### 6. Streamlit Dashboard

The Streamlit application runs locally and connects to the project's data and service components. Use the application entry point and run instructions maintained in the repository. The dashboard requires valid database and AI service configuration.

---

## Repository Structure

The repository structure may evolve during development. The main project areas include:

```text
TeleScope.ai/
│
├── Docker/
│   └── airflow/
│       └── docker-compose.yml
│
├── docs/
│   ├── data_catalog.md
│   └── images/
│
├── src/
│   ├── data_collection/
│   ├── data_loading/
│   │   ├── bronze/
│   │   ├── silver/
│   │   └── connections/
│   ├── data_transformation/
│   ├── data_warehouse/
│   │   ├── bronze_layer/
│   │   ├── silver_layer/
│   │   └── gold_layer/
│   ├── pipelines/
│   │   └── airflow/
│   │       └── dags/
│   └── ai/
│       ├── rag/
│       └── recommendation/
│
├── frontend/
│   ├── components/
│   ├── services/
│   └── views/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Documentation

Additional project documentation is maintained in the `docs/` directory.

- **Data Catalog:** `docs/data_catalog.md`
- **Project Documentation:** Architecture, data warehouse design, transformation, AI components, testing, limitations, and future enhancements.

---

## Team

TeleScope.ai is developed as a graduation project by a six-member team specializing in Data Engineering, Data Science, and Machine Learning as part of the DEPI program.

---

## License

This project was developed for educational and graduation project purposes.
