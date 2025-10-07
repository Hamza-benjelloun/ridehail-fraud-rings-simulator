# Quick Start Guide

Get the fraud ring detection system up and running in 5 minutes.

## Prerequisites

### Required Software
- **Docker**: Version 20.10+ ([Install Docker](https://docs.docker.com/get-docker/))
- **Python**: 3.11+ (managed by uv)
- **uv**: Python package manager
- **Ollama**: Local LLM server

### Install uv
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or via pip
pip install uv
```

### Install Ollama
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows (WSL2)
curl -fsSL https://ollama.com/install.sh | sh
```

## Quick Setup (5 Minutes)

### Step 1: Clone and Setup (1 min)
```bash
# Clone repository
git clone <repository-url>
cd fraud_rings

# Install dependencies
uv sync

# Pull LLM model
ollama pull qwen2.5:0.5b
```

### Step 2: Start Infrastructure (1 min)
```bash
# Start Kafka, Neo4j, Spark
make infra-up

# Wait ~30 seconds, then verify
make infra-status
```

Expected output:
```
NAME                 STATUS
fraud-kafka          Up (healthy)
fraud-neo4j          Up (healthy)
fraud-zookeeper      Up
fraud-spark-master   Up
fraud-spark-worker   Up
```

### Step 3: Initialize Neo4j (30 sec)
```bash
# Create constraints and indexes
make neo4j-init-schema
```

### Step 4: Run the System (3 terminals)

#### Terminal 1: Event Generator
```bash
uv run python apps/driver/main.py \
  --clients 20 \
  --drivers 15 \
  --rings 2 \
  --model qwen2.5:0.5b
```

#### Terminal 2: Consumer
```bash
uv run python apps/client/main.py
```

#### Terminal 3: Dashboard
```bash
make run-dashboard
```

### Step 5: Explore (2 min)

**Dashboard**: http://localhost:8501 (opens automatically)
- Watch metrics increase
- See fraud rings form
- Explore network graph

**Neo4j Browser**: http://localhost:7474
- Username: `neo4j`
- Password: `fraudpassword`
- Run: `MATCH (n) RETURN n LIMIT 100`

## Verify It's Working

### Check Event Generation
Terminal 1 should show:
```
📝 [1/100] Ride request: ride_abc123
🧠 Fraud brain selected: dr_xyz
✅ [2/100] Driver accepted
⭐ Fraud rating: 5 stars
```

### Check Consumer Processing
Terminal 2 should show:
```
📝 Batch ready: 10 events
✅ Wrote 10 events to Neo4j (30 queries)
📊 Stats: 20 processed, 0 failed
```

### Check Dashboard
Browser should show:
- Increasing metrics (clients, drivers, rides)
- Fraud rings appearing in table
- Network graph growing

## Quick Test

Run the automated end-to-end test:
```bash
uv run python test_e2e_manual.py
```

Expected output:
```
✅ END-TO-END TEST PASSED!
Pipeline components verified:
  ✅ Event Generator → Kafka
  ✅ Event Transformation
  ✅ Neo4j Writer
```

## Common Issues

### Ollama Not Running
```bash
# Start Ollama
ollama serve

# Test it
ollama run qwen2.5:0.5b "Hello"
```

### Port Already in Use
```bash
# Kill process on port 7474 (Neo4j)
lsof -ti:7474 | xargs kill -9

# Restart infrastructure
make infra-restart
```

### No Data in Dashboard
```bash
# Check if services are running
ps aux | grep "apps/driver"
ps aux | grep "apps/client"

# Check Kafka has messages
make kafka-consume
```

## Next Steps

### Explore the System
1. **Dashboard Tabs**: Check all 4 tabs (Overview, Network, Analytics, Activity)
2. **Neo4j Queries**: Run fraud detection queries
3. **Fraud Detection**: Use detection algorithms

### Learn More
- [Architecture](architecture.md) - System design
- [Event Generator](event-generator.md) - LLM fraud brain
- [Dashboard](dashboard.md) - Visualization guide
- [Fraud Detection](fraud-detection.md) - Detection algorithms

### Customize
```bash
# More clients/drivers
uv run python apps/driver/main.py --clients 50 --drivers 30 --rings 3

# Faster event rate
uv run python apps/driver/main.py --rate 5.0

# Different LLM model
uv run python apps/driver/main.py --model qwen2.5:3b
```

## Stop the System

```bash
# Stop applications (Ctrl+C in each terminal)

# Stop infrastructure
make infra-down

# Or keep running for next session
```

## Clean Up

```bash
# Clear Neo4j data
make neo4j-clear

# Remove all data and containers
make infra-down
docker system prune -a
```

## Quick Reference

### Essential Commands
```bash
make infra-up              # Start infrastructure
make infra-status          # Check status
make neo4j-init-schema     # Initialize Neo4j
make run-driver            # Event generator (shortcut)
make run-client            # Consumer (shortcut)
make run-dashboard         # Dashboard (shortcut)
make test                  # Run tests
make docs-serve            # View documentation
```

### Access Points
- **Dashboard**: http://localhost:8501
- **Neo4j Browser**: http://localhost:7474 (neo4j/fraudpassword)
- **Documentation**: http://localhost:8000 (after `make docs-serve`)

## Success!

You now have a complete fraud ring detection system running with:
- ✅ LLM-powered fraud generation
- ✅ Real-time event streaming
- ✅ Graph database persistence
- ✅ Live visualization dashboard

**Happy fraud hunting! 🕵️‍♂️**
