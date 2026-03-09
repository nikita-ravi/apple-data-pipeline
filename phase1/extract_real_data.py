import requests
import psycopg2
from datetime import datetime
import getpass

def get_db_connection():
    # Connects to your local Postgres database created by Postgres.app
    try:
        # Try connecting to the default 'postgres' database
        user = getpass.getuser()
        return psycopg2.connect(
            host="localhost",
            database="postgres",
            user=user,
            password="" 
        )
    except psycopg2.OperationalError as e:
        print(f"Failed to connect to 'postgres' database. Attempting to connect to '{user}' database.")
        # Sometimes Postgres.app defaults to a database with the same name as the user
        return psycopg2.connect(
            host="localhost",
            database=user,
            user=user,
            password=""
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
    print("Database table 'real_apple_pull_requests' ensured.")

def extract_apple_swift_prs():
    url = "https://api.github.com/repos/apple/swift/pulls"
    params = {
        "state": "all",
        "per_page": 100
    }
    print("Hitting the GitHub API for apple/swift...")
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        print(f"Failed to fetch data: {response.status_code}")
        print(response.text)
        return []

    data = response.json()
    print(f"Successfully retrieved {len(data)} actual Pull Requests from Apple!")
    return data

def load_data_to_postgres(pr_data, conn):
    cursor = conn.cursor()
    insert_query = """
        INSERT INTO real_apple_pull_requests 
        (pr_id, repo_name, pr_number, pr_state, pr_title, author_username, created_at, closed_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (pr_id) DO NOTHING;
    """

    inserted_count = 0
    for pr in pr_data:
        pr_id = pr.get("id")
        repo_name = "apple/swift"
        pr_number = pr.get("number")
        state = pr.get("state")
        title = pr.get("title")
        author = pr.get("user", {}).get("login", "unknown") if pr.get("user") else "unknown"
        
        created_at_dt = pr.get("created_at")
        if created_at_dt:
            created_at = datetime.strptime(created_at_dt, "%Y-%m-%dT%H:%M:%SZ")
        else:
            created_at = datetime.now()
            
        closed_at_str = pr.get("closed_at")
        if closed_at_str:
            closed_at = datetime.strptime(closed_at_str, "%Y-%m-%dT%H:%M:%SZ")
        else:
            closed_at = None

        cursor.execute(insert_query, (pr_id, repo_name, pr_number, state, title, author, created_at, closed_at))
        # rowcount represents number of rows inserted/updated, 0 if ON CONFLICT ignored it
        inserted_count += cursor.rowcount

    conn.commit()
    cursor.close()
    print(f"Successfully inserted {inserted_count} new records into PostgreSQL!")

if __name__ == "__main__":
    try:
        conn = get_db_connection()
        setup_database(conn)
        real_data = extract_apple_swift_prs()
        if real_data:
            load_data_to_postgres(real_data, conn)
        conn.close()
    except Exception as e:
        print(f"An error occurred: {e}")
