from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from datetime import datetime, timedelta
import requests
import psycopg2
import logging
import boto3
import json

def get_db_connection():
    # Connect to AWS RDS database (Data Warehouse)
    return psycopg2.connect(
        host="apple-data-warehouse.cifwkw6qwln5.us-east-1.rds.amazonaws.com",
        database="postgres",
        user="postgres",
        password="AppleData2024!"
    )

def setup_database(conn):
    cursor = conn.cursor()
    # Create the table if it does not exist
    create_table_query = """
    CREATE TABLE IF NOT EXISTS real_apple_pull_requests (
        pr_id BIGINT PRIMARY KEY,
        repo_name VARCHAR(100),
        pr_number INT,
        pr_state VARCHAR(20),
        pr_title TEXT,
        author_username VARCHAR(100),
        created_at TIMESTAMP,
        closed_at TIMESTAMP NULL,
        extract_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    cursor.execute(create_table_query)
    conn.commit()
    cursor.close()

def extract_and_load():
    url = "https://api.github.com/repos/apple/swift/pulls"
    params = {"state": "all", "per_page": 100}
    logging.info("Hitting the GitHub API for apple/swift...")
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        logging.error(f"Failed to fetch data: {response.status_code}")
        return
    
    data = response.json()
    logging.info(f"Successfully retrieved {len(data)} actual Pull Requests from Apple!")

    # Upload raw data to AWS S3 Data Lake
    s3 = boto3.client('s3')
    bucket_name = 'apple-sdlc-datalake-nikita-2026-03'
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_name = f"raw_github_prs_{timestamp}.json"
    
    s3.put_object(
        Bucket=bucket_name,
        Key=file_name,
        Body=json.dumps(data)
    )
    logging.info(f"Successfully uploaded raw data to S3: s3://{bucket_name}/{file_name}")

    # Connect and Setup the Database Table inside Airflow Context
    conn = get_db_connection()
    setup_database(conn)
    cursor = conn.cursor()
    
    insert_query = """
        INSERT INTO real_apple_pull_requests 
        (pr_id, repo_name, pr_number, pr_state, pr_title, author_username, created_at, closed_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (pr_id) DO NOTHING;
    """

    for pr in data:
        pr_id = pr.get("id")
        repo_name = "apple/swift"
        pr_number = pr.get("number")
        state = pr.get("state")
        title = pr.get("title")
        author = pr.get("user", {}).get("login", "unknown") if pr.get("user") else "unknown"
        
        created_at_dt = pr.get("created_at")
        created_at = datetime.strptime(created_at_dt, "%Y-%m-%dT%H:%M:%SZ") if created_at_dt else datetime.now()
            
        closed_at_str = pr.get("closed_at")
        closed_at = datetime.strptime(closed_at_str, "%Y-%m-%dT%H:%M:%SZ") if closed_at_str else None

        cursor.execute(insert_query, (pr_id, repo_name, pr_number, state, title, author, created_at, closed_at))

    conn.commit()
    cursor.close()
    conn.close()
    logging.info("Airflow successfully loaded data into Postgres!")


default_args = {
    'owner': 'apple_candidate',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'apple_github_pipeline_v1',
    default_args=default_args,
    description='A daily pipeline to extract Apple GitHub PRs',
    schedule_interval=timedelta(days=1),
    catchup=False
)

run_etl_task = PythonOperator(
    task_id='extract_and_load_apple_data',
    python_callable=extract_and_load,
    dag=dag,
)

run_etl_task
