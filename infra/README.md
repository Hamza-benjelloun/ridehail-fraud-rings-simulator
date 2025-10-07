# Infrastructure Setup Guide

## Overview

This directory contains Docker Compose configuration for the Fraud Ring Detection infrastructure stack:

- **Apache Kafka** - Event streaming platform
- **Apache Zookeeper** - Kafka coordination service
- **Neo4j** - Graph database for relationship analysis
- **Apache Spark** - Distributed stream processing

---

## Quick Start

```bash
# From project root
make infra-up

# Or directly with docker-compose
cd infra
docker-compose up -d
```

---

## Services

### Kafka (Port 9092)
**Purpose**: Stream ride events and fraud detections

**Topics**:
- `synthetic.events` - All ride events (3 partitions)
- `fraud.detections` - Detected fraud patterns (1 partition)
- `dlq.events` - Dead letter queue for failed events

**Useful Commands**:
```bash
# List topics
make kafka-topics

# Consume events
make kafka-consume

# Create topics manually
make kafka-create-topics
```

### Neo4j (Ports 7474, 7687)
**Purpose**: Store and query ride relationship graph

**Credentials**:
- Username: `neo4j`
- Password: `fraudpassword`

**Access**:
- Browser: http://localhost:7474
- Bolt: bolt://localhost:7687

**Plugins Installed**:
- APOC (Awesome Procedures On Cypher)
- Graph Data Science Library

**Useful Commands**:
```bash
# Open Cypher shell
make neo4j-shell

# Initialize schema
make neo4j-init-schema

# Clear all data
make neo4j-clear
```

### Spark (Ports 8080, 8081, 7077)
**Purpose**: Real-time stream processing

**Access**:
- Master UI: http://localhost:8080
- Worker UI: http://localhost:8081
- Master URL: spark://localhost:7077

**Configuration**:
- Driver Memory: 2GB
- Executor Memory: 2GB
- Executor Cores: 2
- Default Parallelism: 4

---

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Driver    │────▶│    Kafka    │────▶│   Client    │
│  (Producer) │     │  synthetic. │     │ (Spark +    │
│             │     │   events    │     │  Consumer)  │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
                                               ▼
                                        ┌─────────────┐
                                        │   Neo4j     │
                                        │  (Graph DB) │
                                        └──────┬──────┘
                                               │
                                               ▼
                                        ┌─────────────┐
                                        │  Dashboard  │
                                        │ (Streamlit) │
                                        └─────────────┘
```

---

## Data Flow

1. **Driver App** generates synthetic ride events (NORMAL + FRAUD_RING scenarios)
2. Events published to **Kafka** `synthetic.events` topic
3. **Spark Structured Streaming** consumes events
4. **Client App** transforms events to graph format
5. Relationships written to **Neo4j**
6. **Detection algorithms** analyze graph patterns
7. **Dashboard** visualizes real-time fraud detection

---

## Configuration Files

### Docker Compose
- `docker-compose.yml` - Main service definitions

### Kafka
- `kafka/create_topics.sh` - Topic creation script
- `kafka/kafka.properties` - Broker configuration

### Neo4j
- `neo4j/schema.cypher` - Graph schema and indexes
- `neo4j/constraints.cypher` - Additional validation rules

### Spark
- `spark/spark-defaults.conf` - Spark configuration

---

## Troubleshooting

### Kafka Not Starting
```bash
# Check Zookeeper is running
docker ps | grep zookeeper

# View Kafka logs
make infra-logs-kafka

# Restart Kafka
docker restart fraud-kafka
```

### Neo4j Connection Issues
```bash
# Check Neo4j is healthy
docker exec fraud-neo4j cypher-shell -u neo4j -p fraudpassword "RETURN 1"

# View Neo4j logs
make infra-logs-neo4j

# Reset Neo4j password (if needed)
docker exec fraud-neo4j neo4j-admin set-initial-password fraudpassword
```

### Spark Worker Not Connecting
```bash
# Check Spark master is running
curl http://localhost:8080

# Restart Spark worker
docker restart fraud-spark-worker
```

### Out of Memory
```bash
# Check Docker resources
docker stats

# Increase memory in Docker Desktop settings (recommend 8GB+)
```

---

## Resource Requirements

### Minimum
- **RAM**: 6GB
- **CPU**: 2 cores
- **Disk**: 10GB

### Recommended
- **RAM**: 8GB+
- **CPU**: 4+ cores
- **Disk**: 20GB+

---

## Development Workflow

### 1. Start Infrastructure
```bash
make infra-up
```

### 2. Verify Services
```bash
make infra-status
```

### 3. Initialize Neo4j Schema
```bash
make neo4j-init-schema
```

### 4. Run Tests
```bash
make test-unit
```

### 5. Generate Events
```bash
make run-driver
```

### 6. Monitor Kafka
```bash
# In one terminal
make kafka-consume
```

### 7. View Neo4j Graph
Open http://localhost:7474 and run:
```cypher
MATCH (c:Client)-[:BOOKED]->(r:Ride)<-[:ACCEPTED]-(d:Driver)
RETURN c, r, d
LIMIT 50
```

### 8. Check Spark Jobs
Open http://localhost:8080

---

## Cleanup

### Stop Services (Keep Data)
```bash
make infra-down
```

### Stop Services and Remove Volumes
```bash
make reset
```

---

## Environment Variables

Update `.env` file (not `.env.example`) with your settings:

```env
# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=fraudpassword

# Spark
SPARK_MASTER=spark://localhost:7077
```

---

## Monitoring

### Kafka
- Topics and partitions: `make kafka-topics`
- Consumer lag: Check Spark Streaming UI

### Neo4j
- Query performance: Check `PROFILE` in Cypher shell
- Memory usage: Neo4j Browser → System tab

### Spark
- Streaming metrics: http://localhost:8080
- Job details: http://localhost:4040 (when job running)

---

## Production Considerations

### Kafka
- Increase replication factor to 3
- Enable authentication (SASL/SSL)
- Configure proper retention policies
- Monitor consumer lag

### Neo4j
- Use Neo4j Enterprise for clustering
- Configure backups
- Tune memory settings based on graph size
- Enable SSL/TLS

### Spark
- Use cluster mode deployment
- Configure proper checkpointing
- Set up monitoring with Prometheus/Grafana
- Tune parallelism based on workload

---

## Next Steps

1. ✅ Infrastructure is running
2. Run integration tests: `make test-integration`
3. Implement event generator: `apps/driver/main.py`
4. Implement stream processor: `apps/client/main.py`
5. Build visualization dashboard: `apps/dashboard/main.py`

---

For more details, see:
- `../TDD_ROADMAP.md` - Development strategy
- `../docs/architecture.md` - System architecture
- `../START_HERE.md` - Getting started guide
