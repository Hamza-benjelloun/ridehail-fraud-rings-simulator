# Complete System Guide

Comprehensive reference for the fraud ring detection system.

## System Overview

The fraud ring detection system is a complete, production-ready platform for simulating, detecting, and visualizing fraud rings in ride-hailing contexts.

### Architecture

```
Event Generator → Kafka → Consumer → Neo4j → Dashboard
     (LLM)      (Stream) (Transform) (Graph)  (Visualize)
```

### Components

1. **Event Generator** (`apps/driver/`)
   - LLM-powered fraud brain
   - Faker-based synthetic data
   - Configurable fraud rings
   - Kafka event publishing

2. **Consumer** (`apps/client/`)
   - Kafka event consumption
   - Event-to-Cypher transformation
   - Batch Neo4j writes
   - Error handling

3. **Neo4j Database**
   - Graph data model
   - Cypher queries
   - Constraints and indexes
   - Real-time updates

4. **Dashboard** (`apps/dashboard/`)
   - Real-time visualization
   - Interactive network graph
   - Statistical analytics
   - Activity monitoring

5. **Fraud Detection** (`libs/utils/fraud_detection.py`)
   - Bipartite density analysis
   - Rating anomaly detection
   - Temporal clustering
   - Composite scoring

## Complete Startup

### Prerequisites Check
```bash
# Docker
docker --version
docker ps

# Ollama
ollama list | grep qwen2.5:0.5b

# uv
uv --version

# Python
python --version  # Should be 3.11+
```

### Infrastructure Setup
```bash
# Start all services
make infra-up

# Verify health
make infra-status

# Initialize Neo4j
make neo4j-init-schema

# Create Kafka topics
make kafka-create-topics
```

### Application Startup

#### Terminal 1: Event Generator
```bash
cd /path/to/fraud_rings

# Recommended settings for demo
uv run python apps/driver/main.py \
  --clients 20 \
  --drivers 15 \
  --rings 2 \
  --events 100 \
  --rate 2.0 \
  --model qwen2.5:0.5b
```

**Options**:
- `--clients N`: Total clients (default: 100)
- `--drivers N`: Total drivers (default: 50)
- `--rings N`: Number of 5x5 fraud rings (default: 3)
- `--events N`: Total events to generate (default: 100)
- `--rate N`: Events per second (default: 2.0)
- `--model NAME`: Ollama model (default: qwen2.5:0.5b)
- `--no-llm`: Disable LLM, use rule-based

#### Terminal 2: Consumer
```bash
cd /path/to/fraud_rings

uv run python apps/client/main.py \
  --batch-size 10 \
  --batch-timeout 5.0
```

**Options**:
- `--batch-size N`: Events per batch (default: 10)
- `--batch-timeout N`: Batch timeout seconds (default: 5.0)
- `--max-events N`: Max events to process (default: infinite)

#### Terminal 3: Dashboard
```bash
cd /path/to/fraud_rings

make run-dashboard
```

Opens automatically at http://localhost:8501

## Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| Dashboard | http://localhost:8501 | None |
| Neo4j Browser | http://localhost:7474 | neo4j/fraudpassword |
| Kafka UI | N/A | Use CLI tools |
| Spark UI | http://localhost:8080 | None |
| Documentation | http://localhost:8000 | None (run `make docs-serve`) |

## Configuration

### Environment Variables
Create `.env` file:
```bash
# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=synthetic.events

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=fraudpassword

# Ollama
OLLAMA_MODEL=qwen2.5:0.5b

# Event Generator
NUM_CLIENTS=50
NUM_DRIVERS=30
NUM_FRAUD_RINGS=3
EVENT_RATE=2.0
```

### Docker Compose
Edit `infra/docker-compose.yml` for:
- Port mappings
- Resource limits
- Environment variables
- Volume mounts

### Neo4j Schema
Edit `infra/neo4j/schema.cypher` for:
- Additional constraints
- New indexes
- Custom labels

## Monitoring

### System Health
```bash
# Infrastructure status
make infra-status

# Service logs
make infra-logs

# Kafka topics
make kafka-topics

# Neo4j shell
make neo4j-shell
```

### Application Metrics
```bash
# Kafka consumer lag
docker exec fraud-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --describe

# Neo4j node count
make neo4j-shell
> MATCH (n) RETURN count(n);

# Dashboard metrics
# Check sidebar in dashboard UI
```

### Performance Metrics

| Metric | Target | Command |
|--------|--------|---------|
| Event Generation Rate | 2-10 events/sec | Watch Terminal 1 |
| Consumer Throughput | 100+ events/sec | Watch Terminal 2 |
| Neo4j Query Time | <100ms | Check Neo4j logs |
| Dashboard Refresh | 5 seconds | Dashboard sidebar |
| Kafka Lag | <100 messages | Consumer groups command |

## Data Flow

### Event Generation
1. Actor factory creates clients and drivers
2. Fraud rings formed (5 clients × 5 drivers each)
3. Fraud brain (LLM) coordinates fraudster behavior
4. Events generated: book_ride, accept_request, rating
5. Events published to Kafka topic `synthetic.events`

### Event Processing
1. Consumer polls Kafka for messages
2. Messages deserialized to EventEnvelope
3. Events transformed to Cypher queries
4. Queries batched for performance
5. Batch written to Neo4j in transaction

### Visualization
1. Dashboard queries Neo4j every 5 seconds
2. Data transformed to DataFrames
3. Visualizations rendered with Plotly
4. UI updates without page reload

## Use Cases

### 1. Research & Development
- Study fraud ring behavior patterns
- Test detection algorithms
- Benchmark performance
- Prototype new features

**Setup**: Small population, slow rate
```bash
uv run python apps/driver/main.py --clients 15 --drivers 10 --rings 1 --rate 1.0
```

### 2. Demonstrations
- Stakeholder presentations
- Technical showcases
- Sales demos
- Conference talks

**Setup**: Medium population, moderate rate
```bash
uv run python apps/driver/main.py --clients 20 --drivers 15 --rings 2 --rate 2.0
```

### 3. Performance Testing
- Load testing
- Scalability analysis
- Resource optimization
- Bottleneck identification

**Setup**: Large population, high rate
```bash
uv run python apps/driver/main.py --clients 100 --drivers 50 --rings 5 --rate 10.0
```

### 4. Education & Training
- Teach fraud detection concepts
- Demonstrate graph analytics
- Show LLM applications
- Train analysts

**Setup**: Small population, very slow rate
```bash
uv run python apps/driver/main.py --clients 10 --drivers 8 --rings 1 --rate 0.5
```

## Troubleshooting

See [Troubleshooting Guide](troubleshooting.md) for detailed solutions.

### Quick Fixes

**No events generating**:
```bash
# Check Ollama
ollama list
ollama serve

# Check Kafka
make kafka-topics
```

**Consumer not processing**:
```bash
# Check Kafka messages
make kafka-consume

# Restart consumer
# Ctrl+C and restart
```

**Dashboard blank**:
```bash
# Check Neo4j data
make neo4j-shell
> MATCH (n) RETURN count(n);

# Wait for data to accumulate (30-60 seconds)
```

## Maintenance

### Clear Data
```bash
# Clear Neo4j only
make neo4j-clear

# Restart all services
make infra-restart

# Full cleanup
make infra-down
docker system prune -a
```

### Update Dependencies
```bash
# Update Python packages
uv sync --upgrade

# Update Docker images
docker-compose -f infra/docker-compose.yml pull
make infra-restart
```

### Backup Data
```bash
# Backup Neo4j
docker exec fraud-neo4j neo4j-admin dump \
  --database=neo4j \
  --to=/tmp/neo4j-backup.dump

# Copy backup
docker cp fraud-neo4j:/tmp/neo4j-backup.dump ./backups/
```

## Best Practices

### For Development
1. Use small datasets for fast iteration
2. Clear data between test runs
3. Monitor logs for errors
4. Use rule-based fraud (--no-llm) for speed

### For Demos
1. Clear data before demo
2. Use moderate population size
3. Start dashboard first
4. Narrate as system runs
5. Prepare Neo4j queries in advance

### For Production
1. Increase batch sizes
2. Add monitoring (Prometheus/Grafana)
3. Implement retry logic
4. Set up alerts
5. Use authentication
6. Regular backups

## Advanced Topics

### Scaling Horizontally
```bash
# Run multiple generators
python apps/driver/main.py --client-id-offset 0 --clients 50 &
python apps/driver/main.py --client-id-offset 50 --clients 50 &

# Run multiple consumers
python apps/client/main.py --group-id consumer-1 &
python apps/client/main.py --group-id consumer-1 &
```

### Custom Detection Algorithms
```python
from libs.utils.fraud_detection import FraudDetector

class CustomDetector(FraudDetector):
    def detect_custom_pattern(self):
        # Your custom logic
        pass
```

### Integration with External Systems
```python
# Export to external API
import requests

rings = detector.detect_fraud_rings()
requests.post('https://api.example.com/fraud', json=rings)
```

## Summary

The complete system provides:
- ✅ End-to-end fraud simulation
- ✅ Real-time event streaming
- ✅ Graph-based persistence
- ✅ Multi-algorithm detection
- ✅ Live visualization
- ✅ Comprehensive testing
- ✅ Professional documentation

For more details, see individual component documentation.
