"""
Convert SQLite databases to Parquet format for Feast.

Feast's FileSource works with Parquet files, so we need to convert our
SQLite databases to Parquet format.
"""

import sqlite3
import pandas as pd
from pathlib import Path


def main():
    data_dir = Path(__file__).parent.parent / 'data'

    print("Converting SQLite databases to Parquet format...")
    print()

    # Convert payment features
    print("1. Converting payment_features.db...")
    conn = sqlite3.connect(data_dir / 'payment_features.db')
    df = pd.read_sql_query("SELECT * FROM payment_features", conn)
    # Convert timestamp columns to datetime with UTC timezone
    df['event_timestamp'] = pd.to_datetime(df['event_timestamp'], utc=True)
    df['created_timestamp'] = pd.to_datetime(df['created_timestamp'], utc=True)
    df.to_parquet(data_dir / 'payment_features.parquet', index=False)
    conn.close()
    print(f"   ✓ Created payment_features.parquet ({len(df)} records)")

    # Convert user interactions
    print("2. Converting user_interactions.db...")
    conn = sqlite3.connect(data_dir / 'user_interactions.db')
    df = pd.read_sql_query("SELECT * FROM user_interaction_features", conn)
    df['event_timestamp'] = pd.to_datetime(df['event_timestamp'], utc=True)
    df['created_timestamp'] = pd.to_datetime(df['created_timestamp'], utc=True)
    df.to_parquet(data_dir / 'user_interactions.parquet', index=False)
    conn.close()
    print(f"   ✓ Created user_interactions.parquet ({len(df)} records)")

    # Convert churn labels
    print("3. Converting labels.db...")
    conn = sqlite3.connect(data_dir / 'labels.db')
    df = pd.read_sql_query("SELECT * FROM churn_labels", conn)
    df['event_timestamp'] = pd.to_datetime(df['event_timestamp'], utc=True)
    df.to_parquet(data_dir / 'churn_labels.parquet', index=False)
    conn.close()
    print(f"   ✓ Created churn_labels.parquet ({len(df)} records)")

    print()
    print("=" * 60)
    print("All databases converted to Parquet successfully!")
    print("=" * 60)


if __name__ == '__main__':
    main()
