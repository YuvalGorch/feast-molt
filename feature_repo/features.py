"""
Feast Feature Definitions for Molt Churn Prediction

This module defines the feature store components that Sarah created at Molt:
- Entity: User
- Data Sources: Payment features and User interactions (from SQLite)
- Feature Views: Payment features and User interaction features

Key concepts demonstrated:
1. Point-in-time joins using event_timestamp and created_timestamp
2. Single source of truth for features (used in both training and inference)
3. Pre-computed features (production-first approach)
"""

from datetime import timedelta
from pathlib import Path

from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32, Int32, Int64

# Get the project root directory
project_root = Path(__file__).parent.parent

# =============================================================================
# ENTITY DEFINITION (Who)
# =============================================================================

# Define the User entity - the "who" we're making predictions about
# In Sarah's case, these are Molt users who just completed an order
user = Entity(
    name="user_id",
    description="User ID for Molt customers"
)

# =============================================================================
# DATA SOURCES (Where)
# =============================================================================

# Payment Features Data Source
# This demonstrates the "late arriving data" problem!
# - event_timestamp: When the payment was approved (order completed)
# - created_timestamp: When the payment was processed by payment processor
#   (3-8 hours later in our sample data)
payment_features_source = FileSource(
    name="payment_features_source",
    path=str(project_root / "data" / "payment_features.parquet"),
    timestamp_field="event_timestamp",
    created_timestamp_column="created_timestamp",
)

# User Interaction Features Data Source
# These features are updated more quickly (minutes vs hours)
user_interaction_features_source = FileSource(
    name="user_interaction_features_source",
    path=str(project_root / "data" / "user_interactions.parquet"),
    timestamp_field="event_timestamp",
    created_timestamp_column="created_timestamp",
)

# =============================================================================
# FEATURE VIEWS (What)
# =============================================================================

# Payment Features View
# This is one of Sarah's most important feature views!
# It contains features derived from user payment history.
#
# IMPORTANT: The ttl (time-to-live) of 30 days means features older than
# 30 days won't be served from the online store. This matches Sarah's
# business logic - only recent payment behavior matters for churn prediction.
user_payment_features = FeatureView(
    name="user_payment_features",
    description="Payment-related features for churn prediction",
    entities=[user],
    schema=[
        Field(name="sum_payments", dtype=Float32,
              description="Total amount user has paid"),
        Field(name="count_payments", dtype=Int32,
              description="Number of payments user has made"),
        Field(name="avg_payment", dtype=Float32,
              description="Average payment amount"),
        Field(name="days_since_last_payment", dtype=Int32,
              description="Days since user's last payment"),
        Field(name="max_payment", dtype=Float32,
              description="Maximum single payment amount"),
    ],
    source=payment_features_source,
    ttl=timedelta(days=30),
    online=True,  # Enable serving from online store for inference
    tags={"team": "growth", "use_case": "churn_prediction"},
)

# User Interaction Features View
# Features from support tickets, app usage, etc.
#
# Note: In pandas, .count() ignores NULLs, but SQL COUNT() doesn't!
# This is the "feature translation" problem Sarah encountered.
# By defining features once in Feast, this problem is avoided.
user_interaction_features = FeatureView(
    name="user_interaction_features",
    description="User interaction and engagement features",
    entities=[user],
    schema=[
        Field(name="count_support_tickets", dtype=Int32,
              description="Number of support tickets opened"),
        Field(name="count_app_opens", dtype=Int32,
              description="Number of times user opened the app"),
        Field(name="days_since_last_interaction", dtype=Int32,
              description="Days since last app interaction"),
        Field(name="avg_session_duration_minutes", dtype=Float32,
              description="Average session duration in minutes"),
    ],
    source=user_interaction_features_source,
    ttl=timedelta(days=30),
    online=True,
    tags={"team": "growth", "use_case": "churn_prediction"},
)
