#!/bin/bash
# Development setup script for Core service

set -e

echo "========================================"
echo "Forge Core - Development Setup"
echo "========================================"
echo

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python $PYTHON_VERSION detected"
echo

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"
echo

# Create .env if not exists
if [ ! -f .env ]; then
    echo "📝 Creating .env from template..."
    cp .env.example .env
    echo "✓ .env created (update with your credentials)"
else
    echo "✓ .env already exists"
fi
echo

# Check Docker
if command -v docker &> /dev/null; then
    echo "🐳 Starting Docker containers (PostgreSQL + Redis)..."
    docker-compose up -d
    echo "✓ Containers started"
    echo "  - PostgreSQL: localhost:5432"
    echo "  - Redis: localhost:6379"
    echo
else
    echo "⚠️  Docker not found. You'll need to set up PostgreSQL and Redis manually."
    echo "   See README.md for instructions."
    echo
fi

echo "========================================"
echo "Setup complete! Next steps:"
echo "========================================"
echo
echo "1. Update .env with your credentials (if needed)"
echo
echo "2. Run database migrations (Alembic coming soon):"
echo "   python3 -c \"from app.db.session import db_engine; from app.db.base import Base; Base.metadata.create_all(bind=db_engine.engine)\""
echo
echo "3. Start the development server:"
echo "   python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo
echo "4. Visit the API docs:"
echo "   http://localhost:8000/docs"
echo

