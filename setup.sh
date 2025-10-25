#!/bin/bash

# Setup script for Feast Molt Demo
# This script sets up the complete environment and generates sample data

set -e  # Exit on error

echo "========================================="
echo "  Feast Molt Demo - Setup Script"
echo "========================================="
echo ""

# Check if poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry is not installed. Please install it first:"
    echo "   curl -sSL https://install.python-poetry.org | python3 -"
    exit 1
fi

echo "✓ Poetry found"

# Install dependencies
echo ""
echo "📦 Installing dependencies with Poetry..."
poetry install

# Generate sample data
echo ""
echo "🔧 Generating sample data..."
poetry run python scripts/generate_sample_data.py

# Convert to Parquet
echo ""
echo "🔄 Converting to Parquet format..."
poetry run python scripts/convert_to_parquet.py

# Remove old Feast state before applying (ensures fresh tables)
echo ""
echo "🧹 Clearing old Feast state..."
rm -f feature_repo/data/online_store.db
rm -f feature_repo/data/registry.db
echo "✓ Old state cleared"

# Apply Feast feature definitions (creates fresh tables and registry)
echo ""
echo "🍽️  Applying Feast feature definitions..."
cd feature_repo
poetry run feast apply
cd ..

echo ""
echo "========================================="
echo "  ✅ Setup Complete!"
echo "========================================="
echo ""
echo "What's ready:"
echo "  ✓ Sample data generated (5,599 payment events, 3,049 interactions)"
echo "  ✓ Feast feature definitions registered"
echo "  ✓ Online store is EMPTY (you'll materialize in the notebook)"
echo ""
echo "Next steps:"
echo "  1. Run the demo notebook:"
echo "     poetry run jupyter notebook notebooks/feast_demo.ipynb"
echo ""
echo "     The notebook will show you:"
echo "     - How to query features BEFORE materialization (returns NULL)"
echo "     - How to materialize features to the online store"
echo "     - How to query features AFTER materialization (returns values!)"
echo ""
echo "  2. Or explore the Feast CLI:"
echo "     cd feature_repo"
echo "     poetry run feast --help"
echo ""
echo "Happy Feasting! 🍽️"
