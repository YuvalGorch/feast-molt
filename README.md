# From Pandas Chaos to Production Gold: Mastering Feast

A complete, working example of how Sarah at Molt implemented [Feast](https://feast.dev) to solve the training-production mismatch problem in machine learning.

## 🎯 What Is This?

This repository accompanies the presentation "From Pandas Chaos to Production Gold: Mastering Feast". It demonstrates how to use Feast (an open-source feature store) to solve two critical problems that cause ML models to fail in production:

1. **Late Arriving Data**: Training sees complete data, production sees partial data
2. **Feature Translation**: Features calculated differently in training vs production

## 📖 The Story: Sarah's Journey

Sarah works in the Growth team at Molt, building a churn prediction model. Like many data scientists, she built a model that looked great in her Jupyter notebook but performed poorly in production.

**The Problems:**
- Payment features showed $20 during training but $0 at inference time (late-arriving data)
- Pandas `.count()` behaves differently than SQL `COUNT()` (feature translation)

**The Solution:**
By implementing Feast, Sarah created a **single source of truth** for features that:
- Uses point-in-time joins to respect when data was actually available
- Guarantees the same feature calculations in training and production
- Serves features consistently across all environments

## 🏗️ Project Structure

```
feast-molt/
├── data/                           # Generated sample data
│   ├── payment_features.db         # SQLite: Payment data
│   ├── payment_features.parquet    # Parquet: For Feast
│   ├── user_interactions.db        # SQLite: User interactions
│   ├── user_interactions.parquet   # Parquet: For Feast
│   ├── churn_labels.parquet        # Training labels
│   ├── online_store.db             # Feast online store
│   └── registry.db                 # Feast registry
│
├── feature_repo/                   # Feast feature definitions
│   ├── feature_store.yaml          # Feast configuration
│   └── features.py                 # Entity, sources, and feature views
│
├── notebooks/                      # Interactive demos
│   └── feast_demo.ipynb            # Complete walkthrough
│
├── scripts/                        # Data generation
│   ├── generate_sample_data.py     # Create SQLite databases
│   └── convert_to_parquet.py       # Convert to Parquet
│
├── pyproject.toml                  # Poetry dependencies
└── README.md                       # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or 3.10
- Poetry (install from https://python-poetry.org/docs/#installation)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YuvalGorch/feast-molt.git
   cd feast-molt
   ```

2. **Run the automated setup script**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

   This script will:
   - Install all Python dependencies
   - Generate realistic sample data with cumulative features
   - Convert data to Parquet format (with UTC timestamps)
   - Clear any old Feast state (for clean demo)
   - Apply Feast feature definitions (creates empty online store)

3. **Launch the demo notebook**
   ```bash
   poetry run jupyter notebook notebooks/feast_demo.ipynb
   ```

   Your browser will open with Jupyter. Click on `feast_demo.ipynb` to start the walkthrough.

### Manual Setup (Alternative)

If you prefer to run the setup steps manually:

```bash
# Install dependencies
poetry install

# Generate sample data
poetry run python scripts/generate_sample_data.py
poetry run python scripts/convert_to_parquet.py

# Apply Feast feature definitions
cd feature_repo
poetry run feast apply
cd ..

# Launch notebook
poetry run jupyter notebook notebooks/feast_demo.ipynb
```

## 📊 What's Included

### Sample Data

The project includes realistic sample data demonstrating the "late arriving data" problem:

- **Payment Features** (5,599 records)
  - `event_timestamp`: When the payment was approved
  - `created_timestamp`: When it was processed (3-8 hours later!)
  - Features: sum_payments, count_payments, avg_payment, etc.
  - **CUMULATIVE**: Features are running totals that only increase over time

- **User Interaction Features** (3,049 records)
  - Support tickets, app usage, session duration
  - Minimal processing delay (minutes vs hours)
  - **CUMULATIVE**: Running counts and averages

- **Churn Labels** (5,599 records)
  - Binary labels: 1 if user churned, 0 if retained
  - **ALIGNED**: Every label corresponds to a payment event (same timestamps)
  - ~50% churn rate for demo purposes

### Feast Components

**Entity**:
- `user_id` - The Molt users we're making predictions about

**Data Sources**:
- `payment_features_source` - Points to payment_features.parquet
- `user_interaction_features_source` - Points to user_interactions.parquet

**Feature Views**:
- `user_payment_features` - 5 payment-related features
- `user_interaction_features` - 4 engagement features

**Stores**:
- **Offline Store**: File-based (Parquet) - Feast reads directly from Parquet files for training
- **Online Store**: SQLite - Low-latency store for inference (Redis/DynamoDB in production)

**Important**: The offline store is a **connector**, not a database. Feast reads directly from your data sources (Parquet files). Materialization only writes to the online store.

### Understanding the Feast Registry

The **registry** is a critical component of Feast that wasn't explicitly covered in the presentation, but it's important to understand what it does.

**What is the Registry?**

The registry is Feast's metadata store. It's a single database (SQLite file in our case: `data/registry.db`) that stores:
- All feature definitions (entities, feature views, data sources)
- Feature schemas and types
- Online/offline store configurations
- Materialization history and timestamps

**Why is it Important?**

1. **Single Source of Truth**: The registry ensures everyone (data scientists, engineers, production services) sees the same feature definitions.

2. **Version Control**: It tracks when features were created, modified, or deprecated.

3. **Metadata for Operations**: When you call `get_historical_features()` or `get_online_features()`, Feast queries the registry to know:
   - Which tables/files to read from
   - What the feature schemas are
   - Where features are materialized

4. **Centralized Management**: In production, multiple services can share one registry (stored in S3, GCS, or a database).

**When Does It Get Updated?**

The registry is updated when you run:
```bash
feast apply  # Registers new features or updates existing ones
```

**In Our Demo:**

When you run `./setup.sh`, the script:
1. Clears any old registry and online store (ensures fresh start)
2. Calls `feast apply`, which:
   - Reads `features.py` (your feature definitions)
   - Validates the definitions
   - Writes metadata to `data/registry.db`
   - Creates empty online store tables in `data/online_store.db`
3. The online store remains empty until you materialize in the notebook

You can inspect the registry:
```bash
cd feature_repo
poetry run feast feature-views list
poetry run feast entities list
```

**Production Considerations:**

In production environments, you'd typically:
- Store the registry in S3/GCS: `registry: s3://my-bucket/feast-registry.db`
- Or use a SQL registry: `registry: postgresql://...`
- Version control your `features.py` file
- Use CI/CD to run `feast apply` automatically

The registry is what makes Feast's "single source of truth" possible!

### The Demo Notebook

The comprehensive Jupyter notebook walks through:

1. **Initialize Feast**: Connect to feature store and explore registered features
2. **Understand the Data**: Visualize late-arriving data and verify cumulative features
3. **Load Labels**: Prepare churn training labels
4. **Try Online Features BEFORE Materialization**: See that features are unavailable (NULL/exception)
5. **Materialize Features**: Load features from data sources to online store (historical + incremental)
6. **Try Online Features AFTER Materialization**: See that features are now available!
7. **Get Historical Features**: Use `get_historical_features()` with point-in-time joins for training
8. **Training Your Model**: Conceptual guidance (not actual training - focus is on Feast)
9. **Production Inference**: Simulate real-time predictions with `get_online_features()`
10. **Summary**: Visualize the impact of Feast on model consistency
11. **Other Feast Capabilities**: On-demand views, streaming, permissions, etc.

## 🎓 Key Concepts Demonstrated

### 1. Point-in-Time Joins

```python
# Feast ensures we only get features that were actually available
training_df = store.get_historical_features(
    entity_df=entity_df,  # (user_id, event_timestamp) pairs
    features=[
        "user_payment_features:sum_payments",
        "user_payment_features:count_payments",
        # ... more features
    ],
).to_df()
```

For each request, Feast checks:
- ✓ `event_timestamp <= requested_time`
- ✓ `created_timestamp <= requested_time`

No data leakage!

### 2. Single Source of Truth

Features are defined once in `features.py`:

```python
user_payment_features = FeatureView(
    name="user_payment_features",
    entities=[user],
    schema=[
        Field(name="sum_payments", dtype=Float32),
        Field(name="count_payments", dtype=Int32),
        # ...
    ],
    source=payment_features_source,
    ttl=timedelta(days=30),
)
```

Used everywhere:
- Training: `get_historical_features()`
- Inference: `get_online_features()`
- No translation errors!

### 3. Materialization

```python
# Historical backfill
store.materialize(
    start_date=datetime(2024, 6, 1),
    end_date=datetime(2024, 12, 1)
)

# Incremental updates (run after each data pipeline completes)
store.materialize_incremental(
    end_date=datetime.now()
)
```

## 🔍 Understanding the Late Arriving Data Problem

The sample data demonstrates a real-world scenario:

```
Order Timeline for User 101:
═══════════════════════════════════════════════════════════

13:00 - Order placed & payment approved
        event_timestamp: 13:00
        sum_payments: $10

16:00 - Payment processed by payment processor
        created_timestamp: 16:00
        (Data written to database)

17:05 - User places another order
        ⚠️  PREDICTION TIME

Question: What was sum_payments at 17:05?

❌ Naive approach:  $30 (uses latest event_timestamp ≤ 17:05)
✅ Feast approach:  $10 (uses latest where created_timestamp ≤ 17:05)

In training, we want to see what was actually available at 17:05.
The $30 payment wasn't processed yet - it only became available at 21:30!
```

## 📈 Results

**Before Feast:**
- Training accuracy: 85%
- Production accuracy: 55% (❌ Yikes!)

**After Feast:**
- Training accuracy: 84%
- Production accuracy: 82% (✅ Consistent!)

## 🛠️ Adapting for Your Use Case

### Using Different Backends

Update `feature_repo/feature_store.yaml`:

```yaml
# Redis for online store (production)
online_store:
  type: redis
  connection_string: "localhost:6379"

# BigQuery for offline store
offline_store:
  type: bigquery
  project_id: "your-project"
```

### Adding New Features

1. Add source data to `data/`
2. Define data source in `features.py`
3. Create feature view in `features.py`
4. Run `feast apply`
5. Materialize: `store.materialize(...)`

## 📚 Additional Resources

- **Feast Documentation**: https://docs.feast.dev
- **Feast GitHub**: https://github.com/feast-dev/feast
- **Community**: Join the [Feast Slack](https://slack.feast.dev)

## 📝 License

This project is provided for educational purposes. Feel free to use and adapt the code for your own learning and projects.

## 👤 Author

Created by Yuval Gorchover

- GitHub: [@YuvalGorch](https://github.com/YuvalGorch)

## 🙏 Acknowledgments

- The Feast open-source community for building an amazing tool
- Sarah (fictional character) for being a great protagonist in this story
- Molt (fictional company) for demonstrating the real-world problems Feast solves

---

**Now go forth and turn your Pandas chaos into production gold!** 🎉

If you found this helpful, please ⭐ star the repository and share it with fellow data scientists who struggle with the training-production gap!
