#  Apple Swift Telemetry - Data Engineering Pipeline

![Project Status](https://img.shields.io/badge/Status-Active-success)
![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Airflow](https://img.shields.io/badge/Airflow-2.8.1-red.svg)
![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20RDS-orange.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red.svg)

## 📌 Project Overview
This project is an end-to-end Data Engineering pipeline designed to extract, transform, and load (ETL) live open-source contributor data from **Apple's Swift Repository** on GitHub. It orchestrates local Python scripts via a containerized **Apache Airflow** environment, pushes raw unstructured telemetry to an **AWS S3 Data Lake**, and loads highly structured analytical data into an **AWS RDS PostgreSQL Data Warehouse**. 

The final output is a dynamic, recruiter-ready **Streamlit Command Center Dashboard** that visualizes developer velocity, PR lifecycle metrics, and active data pipeline integrity.

## 🏗️ Architecture Diagram

```mermaid
flowchart LR
    A[GitHub API (apple/swift)] -->|Extract JSON| B(Airflow Docker Cluster)
    B -->|Upload Raw| C[AWS S3<br>Data Lake]
    B -->|Transform & Load| D[(AWS RDS PostgreSQL<br>Data Warehouse)]
    D -->|Real-Time Query| E[Streamlit Dashboard<br>Web UI]
    
    style A fill:#2D3748,color:#fff,stroke:#A0AEC0,stroke-width:2px
    style B fill:#3182CE,color:#fff,stroke:#63B3ED,stroke-width:2px
    style C fill:#DD6B20,color:#fff,stroke:#F6AD55,stroke-width:2px
    style D fill:#38A169,color:#fff,stroke:#68D391,stroke-width:2px
    style E fill:#E53E3E,color:#fff,stroke:#FC8181,stroke-width:2px
```

## ⚙️ Core Technologies
*   **Data Extraction**: Python, `requests`, GitHub REST API
*   **Orchestration**: Apache Airflow (Dockerized with `docker-compose`)
*   **Cloud Infrastructure (AWS)**:
    *   **Amazon S3**: Data Lake for immutable, raw JSON storage.
    *   **Amazon RDS (PostgreSQL)**: Cloud Data Warehouse for structured queries.
*   **Business Intelligence / UI**: Streamlit, Plotly, Pandas
*   **Version Control**: Git & GitHub

## 🔄 Pipeline Methodologies
### 1. Extraction Strategy (Idempotency)
The pipeline is designed to be **idempotent**, meaning it can be run multiple times over the same timeframe without creating duplicate data or failing. It safely queries the GitHub API, handling pagination to extract up to the latest 100 Pull Requests.

### 2. Dual-Target Architecture (ELT)
Instead of throwing away raw data, the Airflow DAG implements an initial **Data Lake** load:
*   **Raw Storage**: The original JSON payloads from GitHub are preserved and uploaded directly to an AWS S3 bucket. This ensures a historical audit trail and allows data scientists to re-parse the raw data if schema requirements change.
*   **Structured Warehouse**: After S3 upload, the data is cleaned, validated (Null checks, timestamp conversions), and pushed into the structured AWS RDS Postgres tables.

### 3. Data Integrity & SLA Monitoring
The Streamlit dashboard acts as a true Data Engineering Command Center. It does not just show visualizations of Apple's PRs; it actively queries the database `extract_timestamp` column to ensure the Airflow DAG is meeting its daily execution SLA (< 24 hours), flagging a Red warning if the pipeline crashes or stalls.

## 🚧 Challenges Faced & Overcome
1.  **Rate Limiting & Authentication**: The GitHub API has strict rate limits for unauthenticated requests. **Solution**: Handled API authorization via secure GitHub Personal Access Tokens loaded through `.env` files.
2.  **AWS Security Groups & VPCs**: Initial connection attempts to the AWS RDS instance from the local Airflow Docker containers failed. **Solution**: Reconfigured AWS Security Group Inbound Rules to explicitly allow PostgreSQL (Port 5432) traffic.
3.  **Environment Variable Injection in Docker**: Passing AWS Credentials securely into the Airflow Worker containers without hardcoding. **Solution**: Utilized Docker Compose `env_file` mounting and `x-airflow-common` overrides.

## 🚀 How to Run Locally

### 1. Start the Airflow Pipeline
```bash
cd airflow-docker
# Initialize the Airflow Database
docker compose up airflow-init
# Spin up the Airflow Cluster
docker compose up -d
```
Navigate to `http://localhost:8080` (admin/admin), unpause the `apple_real_data_pipeline` DAG, and trigger it.

### 2. Launch the Streamlit Dashboard
```bash
# Ensure you have your virtual environment activated
pip install streamlit pandas psycopg2-binary sqlalchemy plotly
streamlit run dashboard.py
```
View the dashboard at `http://localhost:8501`.

---
*Developed as a comprehensive data orchestration and cloud integration portfolio project.*
