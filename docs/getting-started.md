# Getting Started

This guide will help you set up and run the Fraud Ring Simulation system.

## Prerequisites

### 1. System Requirements
- **OS**: macOS, Linux, or Windows (WSL2)
- **RAM**: Minimum 8GB (16GB recommended)
- **Disk**: 5GB free space
- **Docker**: Version 20.10+
- **Python**: 3.11+

### 2. Install Dependencies

#### Install uv (Python Package Manager)
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or via pip
pip install uv
```

#### Install Ollama
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows (WSL2)
curl -fsSL https://ollama.com/install.sh | sh
```

#### Install Docker
- **macOS**: [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/)
- **Linux**: [Docker Engine](https://docs.docker.com/engine/install/)
- **Windows**: [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/)

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd fraud_rings
```

### 2. Install Python Dependencies
```bash
# Install all dependencies (including dev dependencies)
uv sync

# Or just runtime dependencies
uv sync --no-dev
```

### 3. Pull the LLM Model
```bash
# Pull the default model (qwen2.5:0.5b - fast, lightweight)
ollama pull qwen2.5:0.5b

# Optional: Pull larger model for better quality (slower)
ollama pull qwen2.5:3b
```

### 4. Start Infrastructure
```bash
# Start Kafka, Neo4j, and Spark
make infra-up

# Wait for services to be healthy (~30 seconds)
# Check status
make infra-status
```

Expected output:
```
NAME                SERVICE    STATUS     PORTS
fraud-kafka         kafka      running    0.0.0.0:9092->9092/tcp
fraud-neo4j         neo4j      running    0.0.0.0:7474->7474/tcp, 0.0.0.0:7687->7687/tcp
fraud-zookeeper     zookeeper  running    2181/tcp
fraud-spark-master  spark      running    0.0.0.0:8080->8080/tcp
fraud-spark-worker  spark      running    8081/tcp
```

### 5. Initialize Neo4j Schema
```bash
# Create constraints and indexes
make neo4j-init-schema
```

### 6. Create Kafka Topics
```bash
# Create the synthetic.events topic
make kafka-create-topics

# Verify topics exist
make kafka-topics
```

## Running the System

### Option 1: Using Makefile (Recommended)

#### Terminal 1: Event Generator
```bash
make run-driver
```

#### Terminal 2: Consumer
```bash
make run-client
```

#### Terminal 3: Monitor Events (Optional)
```bash
make kafka-consume
```

### Option 2: Manual Execution

#### Terminal 1: Event Generator
```bash
uv run python apps/driver/main.py \
  --num-clients 50 \
  --num-drivers 30 \
  --num-fraud-rings 3 \
  --event-rate 2.0 \
  --llm-model qwen2.5:0.5b
```

#### Terminal 2: Consumer
```bash
uv run python apps/client/main.py \
  --kafka-servers localhost:9092 \
  --kafka-topic synthetic.events \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password fraudpassword \
  --batch-size 100
```

## Verification

### 1. Check Event Generation
You should see output like:
```
🎯 FRAUD RING SIMULATION - EVENT GENERATOR
============================================================
🚀 Initializing population...
   - Total Clients: 50 (Normal: 35, Fraudsters: 15)
   - Total Drivers: 30 (Normal: 25, Fraudsters: 5)
   - Fraud Rings: 3 (5x5 each)

📡 Starting event stream...
🟢 [NORMAL] Client Alice books ride
🔴 [FRAUD] Client Bob (Ring 1) books ride - LLM selected Driver Charlie (Ring 1)
```

### 2. Check Consumer Processing
You should see:
```
✨ Starting Kafka to Neo4j consumer loop...
📝 Processing batch of 10 messages, generating 30 Cypher statements.
✅ Successfully wrote 30 statements to Neo4j.
```

### 3. Check Neo4j Graph
Open Neo4j Browser:
- URL: http://localhost:7474
- Username: `neo4j`
- Password: `fraudpassword`

Run this query:
```cypher
MATCH (n) RETURN count(n) as total_nodes
```

You should see nodes being created in real-time.

## Configuration

### Environment Variables
Create a `.env` file (optional):
```bash
# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=synthetic.events

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=fraudpassword

# Ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2.5:0.5b

# Event Generator
NUM_CLIENTS=50
NUM_DRIVERS=30
NUM_FRAUD_RINGS=3
EVENT_RATE=2.0
```

### Makefile Targets
```bash
# Infrastructure
make infra-up          # Start all services
make infra-down        # Stop all services
make infra-restart     # Restart all services
make infra-status      # Check service status
make infra-logs        # View logs

# Kafka
make kafka-topics      # List topics
make kafka-create-topics  # Create topics
make kafka-consume     # Consume events

# Neo4j
make neo4j-shell       # Open Cypher shell
make neo4j-init-schema # Initialize schema
make neo4j-clear       # Clear all data

# Applications
make run-driver        # Run event generator
make run-client        # Run consumer
make run-dashboard     # Run dashboard (TODO)

# Testing
make test              # Run all tests
make test-unit         # Run unit tests
make test-integration  # Run integration tests
make test-cov          # Run with coverage

# Development
make lint              # Run linters
make format            # Format code
make clean             # Clean artifacts
```

## Next Steps

1. **Explore the Graph**: Query Neo4j Browser at http://localhost:7474
2. **Understand the Architecture**: Read [Architecture Guide](architecture.md)
3. **Learn about Fraud Detection**: See [Fraud Detection](fraud-detection.md)
4. **Run Tests**: Check [Testing Guide](testing.md)
5. **Troubleshoot Issues**: See [Troubleshooting](troubleshooting.md)

## Common Issues

### Ollama Not Running
```bash
# Start Ollama service
ollama serve

# In another terminal, test it
ollama run qwen2.5:0.5b "Hello"
```

### Kafka Connection Failed
```bash
# Check if Kafka is running
docker ps | grep kafka

# Restart infrastructure
make infra-restart

# Check logs
make infra-logs
```

### Neo4j Connection Failed
```bash
# Check if Neo4j is running
docker ps | grep neo4j

# Check Neo4j logs
docker logs fraud-neo4j

# Verify credentials
# Default: neo4j/fraudpassword
```

### Port Already in Use
```bash
# Find and kill process using port 7474 (Neo4j)
lsof -ti:7474 | xargs kill -9

# Or change ports in docker-compose.yml
```

For more troubleshooting, see [Troubleshooting Guide](troubleshooting.md).
