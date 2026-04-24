import requests
import pandas as pd


def extract_data(**context):
    """
    Extract posts data from JSONPlaceholder API.
    Saves raw data to /tmp/raw_data.csv
    """
    url = "https://jsonplaceholder.typicode.com/posts"
    print(f"Fetching data from {url}...")

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    data = response.json()
    df = pd.DataFrame(data)

    print(f"Extracted {len(df)} records.")
    df.to_csv('/tmp/raw_data.csv', index=False)
    print("Raw data saved to /tmp/raw_data.csv")