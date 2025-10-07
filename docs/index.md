# Fraud Ring Simulation

A real-time fraud detection system for ride-hailing platforms using LLM-powered fraud actors, event streaming, and graph analytics.

## 🎯 Overview

This project simulates sophisticated fraud rings in a ride-hailing context, where fraudulent clients and drivers coordinate to game the rating system. The system uses:

- **LLM-powered fraud brain** (Ollama) for intelligent, memory-aware fraud coordination
- **Event streaming** (Apache Kafka) for real-time data flow
- **Graph database** (Neo4j) for relationship modeling
- **Multiple detection algorithms** for identifying fraud patterns

## 🏗️ Architecture

```
┌─────────────────┐      ┌─────────────┐      ┌──────────────┐
│ Event Generator │─────▶│    Kafka    │─────▶│   Consumer   │
│  (apps/driver)  │      │ synthetic.  │      │ (apps/client)│
│                 │      │   events    │      │              │
│ • Faker data    │      └─────────────┘      │ • Transform  │
│ • LLM fraud     │                           │ • Neo4j write│
│   brain         │                           └──────┬───────┘
└─────────────────┘                                  │
                                                     ▼
                                            ┌─────────────────┐
                                            │     Neo4j       │
                                            │  Graph Store    │
                                            │                 │
                                            │ • Clients       │
                                            │ • Drivers       │
                                            │ • Rides         │
                                            │ • Relationships │
                                            └─────────────────┘
```

## ✨ Key Features

### 1. Intelligent Fraud Simulation
- **Memory-aware fraud brain**: LLM tracks past interactions to vary partners
- **Strategic behavior**: Fraudsters avoid detection by not repeating patterns
- **Ring coordination**: 5x5 fraud rings (5 clients × 5 drivers)
- **High ratings**: Fraudsters always rate ring members highly

### 2. Real-Time Event Streaming
- Kafka-based event pipeline
- Configurable event generation rate
- Support for NORMAL and FRAUD_RING scenarios
- JSON event envelopes with Pydantic validation

### 3. Graph-Based Persistence
- Neo4j for relationship modeling
- Cypher-based transformations
- Batch writes for performance
- Constraints and indexes for data integrity

### 4. Multi-Algorithm Fraud Detection
- **Bipartite Density Analysis**: Detects dense subgraphs
- **Rating Anomaly Detection**: Identifies suspicious rating patterns
- **Temporal Clustering**: Finds coordinated timing patterns
- **Composite Scoring**: Combines multiple signals with confidence levels

### 5. Comprehensive Testing
- 50+ unit tests across all modules
- Integration tests for Neo4j
- TDD-driven development
- 90%+ code coverage

## 🚀 Quick Start

### Prerequisites
```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Ollama
# macOS: brew install ollama
# Linux: curl -fsSL https://ollama.com/install.sh | sh

# Pull the LLM model
ollama pull qwen2.5:0.5b
```

### Start the System

```bash
# 1. Start infrastructure (Kafka, Neo4j, Spark)
make infra-up

# 2. Initialize Neo4j schema
make neo4j-init-schema

# 3. Install dependencies
uv sync

# 4. Start event generator (Terminal 1)
make run-driver

# 5. Start consumer (Terminal 2)
make run-client

# 6. Start dashboard (Terminal 3)
make run-dashboard
```

### Access Points
- **Dashboard**: http://localhost:8501 (opens automatically)
- **Neo4j Browser**: http://localhost:7474 (neo4j/fraudpassword)
- **Documentation**: http://localhost:8000 (run `make docs-serve`)

## 📊 Example Queries

### Find Fraud Rings
```cypher
MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
WHERE c.ring_id IS NOT NULL AND d.ring_id IS NOT NULL
RETURN c, ride, d
LIMIT 100
```

### Detect High-Density Subgraphs
```cypher
MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
WITH c, d, COUNT(ride) as ride_count
WHERE ride_count > 3
RETURN c.name, d.name, ride_count
ORDER BY ride_count DESC
```

### Find Suspicious Rating Patterns
```cypher
MATCH (c:Client)-[r:RATED]->(d:Driver)
WHERE r.is_fraud_rating = true
RETURN c.name, d.name, r.score, c.ring_id, d.ring_id
```

## 📚 Documentation Structure

### Quick Start
- **[Quick Start](quickstart.md)** ⚡ - Get running in 5 minutes
- **[Getting Started](getting-started.md)** - Detailed installation and setup
- **[Complete Guide](complete-guide.md)** - Comprehensive system reference

### Understanding Fraud Rings
- **[Fraud Rings Explained](fraud-rings-explained.md)** 🎓 - Simple guide with visual diagrams
- **[Fraud Patterns](fraud_patterns.md)** - Detection signals and patterns

### Components
- **[Event Generator](event-generator.md)** - LLM-powered fraud simulation
- **[Consumer Pipeline](consumer-pipeline.md)** - Kafka to Neo4j flow
- **[Fraud Detection](fraud-detection.md)** - Detection algorithms
- **[Dashboard](dashboard.md)** 📊 - Real-time visualization

### Reference
- **[Architecture](architecture.md)** - System design and components
- **[Testing](testing.md)** - Test strategy and coverage
- **[API Reference](api-reference.md)** - Code documentation
- **[Troubleshooting](troubleshooting.md)** - Common issues and solutions

## 🎯 Use Cases

1. **Fraud Research**: Study fraud ring behavior patterns
2. **Algorithm Testing**: Validate fraud detection algorithms
3. **System Design**: Prototype real-time fraud detection systems
4. **Education**: Learn about event streaming and graph databases
5. **Benchmarking**: Performance testing of fraud detection approaches

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Event Generation | Ollama (qwen2.5:0.5b) + Faker | Synthetic data with LLM fraud brain |
| Streaming | Apache Kafka | Real-time event pipeline |
| Processing | Python + Pydantic | Event transformation |
| Graph Store | Neo4j | Relationship modeling |
| Orchestration | Docker Compose | Infrastructure management |
| Testing | pytest | Unit and integration tests |
| Package Management | uv | Fast Python dependency management |

## 📈 Project Status

✅ **Core Pipeline**: Complete and functional  
✅ **Fraud Detection**: Multiple algorithms implemented  
✅ **Testing**: 90%+ coverage  
✅ **Dashboard**: Real-time Streamlit dashboard with 4 tabs  
⏳ **Monitoring**: Planned (Prometheus/Grafana)  

## 🤝 Contributing

This project follows Test-Driven Development (TDD) principles:
1. Write tests first (Red)
2. Implement minimal code to pass (Green)
3. Refactor for quality (Refactor)

See [Testing Guide](testing.md) for details.

## 📝 License

MIT License - See LICENSE file for details.

## 🙏 Acknowledgments

Built with:
- [Ollama](https://ollama.com/) - Local LLM serving
- [Apache Kafka](https://kafka.apache.org/) - Event streaming
- [Neo4j](https://neo4j.com/) - Graph database
- [Faker](https://faker.readthedocs.io/) - Synthetic data generation
- [Pydantic](https://pydantic.dev/) - Data validation
