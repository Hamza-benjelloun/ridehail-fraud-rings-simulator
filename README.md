# Fraud Ring Detection System

A real-time fraud detection system for ride-hailing platforms using LLM-powered fraud actors, event streaming, and graph analytics.

## 🚀 Quick Start

### Prerequisites
```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Ollama
brew install ollama  # macOS
# or: curl -fsSL https://ollama.com/install.sh | sh  # Linux

# Pull LLM model
ollama pull qwen2.5:0.5b
```

### Start the System

```bash
# 1. Clone and setup
cd fraud_rings
uv sync

# 2. Start infrastructure (Kafka, Neo4j, Spark)
make infra-up
make neo4j-init-schema

# 3. Start event generator (Terminal 1)
uv run python apps/driver/main.py --clients 20 --drivers 15 --rings 2

# 4. Start consumer (Terminal 2)
uv run python apps/client/main.py

# 5. Start dashboard (Terminal 3)
make run-dashboard
```

### Access Points
- **Dashboard**: http://localhost:8501 (opens automatically)
- **Neo4j Browser**: http://localhost:7474 (neo4j/fraudpassword)
- **Documentation**: http://localhost:8000 (run `make docs-serve`)

## 📚 Documentation

**Full documentation available at**: http://localhost:8000

```bash
# View documentation
make docs-serve
```

### Key Pages
- **Quick Start** - Get running in 5 minutes
- **Architecture** - System design and components
- **Dashboard** - Real-time visualization guide
- **Complete Guide** - Comprehensive reference
- **Troubleshooting** - Common issues and solutions

## ✨ Features

- 🧠 **LLM-Powered Fraud Simulation** - Intelligent fraud coordination with memory
- 📊 **Real-Time Dashboard** - Live visualization with 4 interactive tabs
- 🕸️ **Graph Analytics** - Neo4j for relationship modeling
- 🔍 **Multi-Algorithm Detection** - Bipartite density, rating anomaly, temporal clustering
- ⚡ **Event Streaming** - Apache Kafka real-time pipeline
- ✅ **Comprehensive Testing** - 90%+ code coverage

## 🏗️ Architecture

```mermaid
flowchart LR
    EG[Event Generator<br/>LLM] -->|Stream| K[Kafka]
    K -->|Transform| C[Consumer]
    C -->|Store| N[Neo4j<br/>Graph]
    N -->|Visualize| D[Dashboard]
    
    style EG fill:#e3f2fd
    style K fill:#fff3e0
    style C fill:#f3e5f5
    style N fill:#e8f5e9
    style D fill:#fce4ec
```

## 🛠️ Common Commands

```bash
# Infrastructure
make infra-up              # Start all services
make infra-down            # Stop all services
make infra-status          # Check service health

# Applications
make run-driver            # Start event generator
make run-client            # Start consumer
make run-dashboard         # Start dashboard

# Testing
make test                  # Run all tests
make test-cov              # Run with coverage
uv run python test_e2e_manual.py  # End-to-end test

# Utilities
make kafka-consume         # Monitor Kafka events
make neo4j-shell          # Open Neo4j shell
make neo4j-clear          # Clear Neo4j data
make docs-serve           # View documentation
```

## 📊 System Status

✅ **Core Pipeline** - Complete and functional  
✅ **Fraud Detection** - Multiple algorithms implemented  
✅ **Real-Time Dashboard** - 4 interactive tabs  
✅ **Testing** - 90%+ coverage  
✅ **Documentation** - Comprehensive MkDocs site  

## 🎯 Use Cases

1. **Fraud Research** - Study fraud ring behavior patterns
2. **Algorithm Testing** - Validate detection algorithms
3. **System Design** - Prototype real-time fraud detection
4. **Education** - Learn event streaming and graph databases
5. **Demonstrations** - Professional visualization for stakeholders

## 🔧 Technology Stack

| Component | Technology |
|-----------|-----------|
| Event Generation | Ollama (qwen2.5:0.5b) + Faker |
| Streaming | Apache Kafka |
| Processing | Python + Pydantic |
| Graph Store | Neo4j |
| Dashboard | Streamlit + Plotly |
| Orchestration | Docker Compose |
| Testing | pytest |
| Package Management | uv |

## 📝 Project Structure

```
fraud_rings/
├── apps/
│   ├── driver/          # Event generator (LLM-powered)
│   ├── client/          # Consumer (Kafka → Neo4j)
│   └── dashboard/       # Real-time visualization
├── libs/
│   ├── contracts/       # Pydantic schemas
│   └── utils/           # Shared utilities
├── infra/
│   ├── docker-compose.yml
│   └── neo4j/schema.cypher
├── tests/
│   ├── unit/
│   └── integration/
└── docs/                # MkDocs documentation
```

## 🤝 Contributing

This project follows Test-Driven Development (TDD):
1. Write tests first (Red)
2. Implement minimal code to pass (Green)
3. Refactor for quality (Refactor)

See [Testing Guide](docs/testing.md) for details.

## 📄 License

MIT License - See LICENSE file for details.

## 🙏 Acknowledgments

Built with:
- [Ollama](https://ollama.com/) - Local LLM serving
- [Apache Kafka](https://kafka.apache.org/) - Event streaming
- [Neo4j](https://neo4j.com/) - Graph database
- [Streamlit](https://streamlit.io/) - Dashboard framework
- [Faker](https://faker.readthedocs.io/) - Synthetic data

---

**For detailed documentation, run `make docs-serve` and visit http://localhost:8000**