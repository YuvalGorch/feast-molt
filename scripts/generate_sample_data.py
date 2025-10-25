"""
Generate sample data for the Feast Molt demo.

This script creates SQLite databases with realistic sample data for:
1. Payment features (simulating late-arriving data from payment processor)
2. User interaction features (support tickets, app usage, etc.)
3. Churn labels (training labels)
"""

import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from pathlib import Path


def create_payment_features_data():
    """
    Create payment features table simulating late-arriving data.

    The key insight: event_timestamp != created_timestamp
    This simulates the problem where payments are approved immediately
    but only processed (and recorded in DB) hours later.

    IMPORTANT: Features are CUMULATIVE - they represent running totals up to each point in time.
    """
    np.random.seed(42)

    # Generate data for 1000 users over 6 months
    num_users = 1000
    start_date = datetime(2024, 6, 1)

    all_user_data = []

    for user_id in range(1, num_users + 1):
        # Each user has 1-10 orders
        num_orders = np.random.randint(1, 11)

        # First, generate all events with timestamps (not sorted yet!)
        user_events = []
        for order_num in range(num_orders):
            # Event timestamp: when the order actually happened
            days_offset = np.random.randint(0, 180)
            hours_offset = np.random.randint(0, 24)
            event_timestamp = start_date + timedelta(days=days_offset, hours=hours_offset)

            # Created timestamp: when payment was processed (3-8 hours later)
            processing_delay_hours = np.random.randint(3, 9)
            created_timestamp = event_timestamp + timedelta(hours=processing_delay_hours)

            # This order's payment amount
            payment_amount = np.random.uniform(10, 200)

            user_events.append({
                'event_timestamp': event_timestamp,
                'created_timestamp': created_timestamp,
                'payment_amount': payment_amount
            })

        # NOW sort by event_timestamp
        user_events.sort(key=lambda x: x['event_timestamp'])

        # NOW calculate cumulative features in the correct order
        running_sum = 0
        running_max = 0
        last_event_timestamp = None

        for i, event in enumerate(user_events):
            payment_amount = event['payment_amount']

            # Update cumulative values
            running_sum += payment_amount
            running_max = max(running_max, payment_amount)

            # Days since last payment
            if last_event_timestamp:
                days_since_last = (event['event_timestamp'] - last_event_timestamp).days
            else:
                days_since_last = 0

            all_user_data.append({
                'user_id': user_id,
                'event_timestamp': event['event_timestamp'],
                'created_timestamp': event['created_timestamp'],
                'payment_amount': round(payment_amount, 2),
                'sum_payments': round(running_sum, 2),
                'count_payments': i + 1,
                'avg_payment': round(running_sum / (i + 1), 2),
                'days_since_last_payment': days_since_last,
                'max_payment': round(running_max, 2)
            })

            last_event_timestamp = event['event_timestamp']

    df = pd.DataFrame(all_user_data)

    # Sort by created_timestamp to simulate how data arrives in the database
    df = df.sort_values('created_timestamp').reset_index(drop=True)

    return df


def create_user_interaction_features_data():
    """
    Create user interaction features (support tickets, app usage, etc.)

    IMPORTANT: Features are CUMULATIVE - they represent running totals up to each point in time.
    """
    np.random.seed(43)

    num_users = 1000
    start_date = datetime(2024, 6, 1)

    all_user_data = []

    for user_id in range(1, num_users + 1):
        # Each user has 1-5 interaction events over time
        num_interactions = np.random.randint(1, 6)

        # First, generate all events with timestamps (not sorted yet!)
        user_events = []
        for interaction_num in range(num_interactions):
            days_offset = np.random.randint(0, 180)
            hours_offset = np.random.randint(0, 24)
            event_timestamp = start_date + timedelta(days=days_offset, hours=hours_offset)

            # For interactions, created_timestamp is usually close to event_timestamp
            processing_delay_minutes = np.random.randint(5, 60)
            created_timestamp = event_timestamp + timedelta(minutes=processing_delay_minutes)

            # Generate this event's specific values
            has_ticket = np.random.random() < 0.3  # 30% chance of support ticket
            new_app_opens = np.random.randint(5, 20)
            session_duration = np.random.uniform(2, 30)

            user_events.append({
                'event_timestamp': event_timestamp,
                'created_timestamp': created_timestamp,
                'has_ticket': has_ticket,
                'new_app_opens': new_app_opens,
                'session_duration': session_duration
            })

        # NOW sort by event_timestamp
        user_events.sort(key=lambda x: x['event_timestamp'])

        # NOW calculate cumulative features in the correct order
        running_tickets = 0
        running_app_opens = 0
        total_session_duration = 0
        last_event_timestamp = None

        for i, event in enumerate(user_events):
            # Update cumulative values
            if event['has_ticket']:
                running_tickets += 1

            running_app_opens += event['new_app_opens']
            total_session_duration += event['session_duration']

            # Days since last interaction
            if last_event_timestamp:
                days_since_last = (event['event_timestamp'] - last_event_timestamp).days
            else:
                days_since_last = 0

            all_user_data.append({
                'user_id': user_id,
                'event_timestamp': event['event_timestamp'],
                'created_timestamp': event['created_timestamp'],
                'count_support_tickets': running_tickets,
                'count_app_opens': running_app_opens,
                'days_since_last_interaction': days_since_last,
                'avg_session_duration_minutes': round(total_session_duration / (i + 1), 2)
            })

            last_event_timestamp = event['event_timestamp']

    df = pd.DataFrame(all_user_data)
    df = df.sort_values('created_timestamp').reset_index(drop=True)

    return df


def create_churn_labels_data(payment_df):
    """
    Create churn labels for training the model based on payment events.

    Uses the SAME event timestamps as payment features to ensure alignment.

    Label Definition:
    - churned = 1: User did NOT make another order in the next 30 days after this order
    - churned = 0: User DID make another order within the next 30 days

    Important: A user can churn at one point and return later. For example:
    - Order 1 at day 0 → Order 2 at day 50 → Order 1 is labeled "churned" (1)
    - Order 2 at day 50 → Order 3 at day 60 → Order 2 is labeled "not churned" (0)
    """
    all_labels = []

    # Group by user to get their payment events
    for user_id in payment_df['user_id'].unique():
        user_payments = payment_df[payment_df['user_id'] == user_id].sort_values('event_timestamp')
        user_orders = user_payments['event_timestamp'].tolist()

        # For each order, check if there's another order within 30 days
        for i, order_timestamp in enumerate(user_orders):
            # Check if there's a next order within 30 days
            has_order_within_30_days = False

            for next_order_timestamp in user_orders[i+1:]:
                days_diff = (next_order_timestamp - order_timestamp).days
                if days_diff <= 30:
                    has_order_within_30_days = True
                    break

            # churned = 1 if NO order in next 30 days, 0 if there IS an order
            churned = 0 if has_order_within_30_days else 1

            all_labels.append({
                'user_id': user_id,
                'event_timestamp': order_timestamp,
                'churned': churned
            })

    df = pd.DataFrame(all_labels)
    df = df.sort_values('event_timestamp')

    return df


def main():
    """Generate all sample databases."""
    data_dir = Path(__file__).parent.parent / 'data'
    data_dir.mkdir(exist_ok=True)

    print("Generating payment features data...")
    payment_df = create_payment_features_data()
    payment_db_path = data_dir / 'payment_features.db'
    conn = sqlite3.connect(payment_db_path)
    payment_df.to_sql('payment_features', conn, if_exists='replace', index=False)
    conn.close()
    print(f"✓ Created {payment_db_path} with {len(payment_df)} records")
    print(f"  Sample data:")
    print(payment_df.head())
    print()

    print("Generating user interaction features data...")
    interaction_df = create_user_interaction_features_data()
    interaction_db_path = data_dir / 'user_interactions.db'
    conn = sqlite3.connect(interaction_db_path)
    interaction_df.to_sql('user_interaction_features', conn, if_exists='replace', index=False)
    conn.close()
    print(f"✓ Created {interaction_db_path} with {len(interaction_df)} records")
    print(f"  Sample data:")
    print(interaction_df.head())
    print()

    print("Generating churn labels data...")
    labels_df = create_churn_labels_data(payment_df)
    labels_db_path = data_dir / 'labels.db'
    conn = sqlite3.connect(labels_db_path)
    labels_df.to_sql('churn_labels', conn, if_exists='replace', index=False)
    conn.close()
    print(f"✓ Created {labels_db_path} with {len(labels_df)} records")
    print(f"  Sample data:")
    print(labels_df.head())
    print()

    print("=" * 60)
    print("All sample data generated successfully!")
    print("=" * 60)
    print(f"\nData statistics:")
    print(f"  Payment features: {len(payment_df)} records for {payment_df['user_id'].nunique()} users")
    print(f"  User interactions: {len(interaction_df)} records for {interaction_df['user_id'].nunique()} users")
    print(f"  Churn labels: {len(labels_df)} records for {labels_df['user_id'].nunique()} users")
    print(f"\nDate range: {payment_df['event_timestamp'].min()} to {payment_df['event_timestamp'].max()}")


if __name__ == '__main__':
    main()
