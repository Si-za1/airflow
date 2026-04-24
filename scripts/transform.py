import pandas as pd


def transform_data(**context):
    """
    Transform raw posts data:
    - Keep only userId, id, title columns
    - Uppercase the title
    - Add a word_count column
    Saves clean data to /tmp/clean_data.csv
    """
    print("Reading raw data from /tmp/raw_data.csv...")
    df = pd.read_csv('/tmp/raw_data.csv')
    print(f"Loaded {len(df)} records for transformation.")

    # Select and clean columns
    df = df[['userId', 'id', 'title']]
    df['title'] = df['title'].str.upper()
    df['word_count'] = df['title'].str.split().str.len()

    print(f"Transformation complete. Sample:\n{df.head(3)}")
    df.to_csv('/tmp/clean_data.csv', index=False)
    print("Clean data saved to /tmp/clean_data.csv")