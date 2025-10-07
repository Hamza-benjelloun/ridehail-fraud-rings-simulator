# Architecture

This document describes the system architecture, design decisions, and component interactions.

## System Overview

The Fraud Ring Simulation is built on an event-driven architecture with three main components:

```mermaid
flowchart TB
    subgraph EG["Event Generator (apps/driver/main.py)"]
        AF[Actor Factory<br/>• Clients<br/>• Drivers<br/>• Rings]
        FB[Fraud Brain<br/>LLM<br/>• Memory<br/>• Strategy]
        KP[Kafka Producer<br/>• Serialization<br/>• Validation]
        
        AF --> FB --> KP
    end
    
    subgraph K["Apache Kafka"]
        Topic[Topic: synthetic.events]
    end
    
    subgraph CP["Consumer Pipeline (apps/client/main.py)"]
        KC[Kafka Consumer<br/>• Poll<br/>• Deserialize]
        T[Transformer<br/>• Event → Cypher<br/>• Validation]
        NW[Neo4j Writer<br/>• Batch Write<br/>• Transaction]
        
        KC --> T --> NW
    end
    
    subgraph N["Neo4j Graph Database"]
        Clients[(Clients)]
        Drivers[(Drivers)]
        Rides[(Rides)]
        Rels[(Relationships)]
    end
    
    KP -->|EventEnvelope<br/>JSON| Topic
    Topic -->|EventEnvelope<br/>JSON| KC
    NW -->|Cypher Queries| Clients
    NW --> Drivers
    NW --> Rides
    NW --> Rels
    
    style EG fill:#e3f2fd
    style CP fill:#f3e5f5
    style N fill:#e8f5e9
    style K fill:#fff3e0
```

## Core Components

### 1. Event Generator (`apps/driver/`)

**Purpose**: Simulate ride-hailing events with both normal and fraudulent behavior.

**Key Classes**:
- `RideEventGenerator`: Main orchestrator
- `OllamaFraudBrain`: LLM-powered fraud decision engine
- `ActorFactory`: Creates clients, drivers, and fraud rings
- `KafkaProducerWrapper`: Publishes events to Kafka

**Event Flow**:
1. Initialize population (clients, drivers, fraud rings)
2. Generate ride request (client books ride)
3. Select driver (LLM for fraudsters, random for normal)
4. Driver accepts request
5. Generate rating (high for ring members, normal otherwise)
6. Publish all events to Kafka

**Configuration**:
```python
RideEventGenerator(
    num_clients=50,        # Total clients
    num_drivers=30,        # Total drivers
    num_fraud_rings=3,     # Number of 5x5 rings
    event_rate=2.0,        # Events per second
    llm_model="qwen2.5:0.5b"  # Ollama model
)
```

### 2. Consumer Pipeline (`apps/client/`)

**Purpose**: Transform Kafka events into Neo4j graph updates.

**Key Classes**:
- `KafkaToNeo4jConsumer`: Main consumer loop
- `EventToGraphTransformer`: Converts events to Cypher
- `Neo4jWriter`: Executes Cypher in batches
- `KafkaConsumerWrapper`: Reads from Kafka

**Processing Flow**:
1. Poll Kafka for messages (batch of 100)
2. Deserialize JSON to `EventEnvelope`
3. Transform each event to Cypher queries
4. Execute batch of queries in Neo4j transaction
5. Commit Kafka offsets

**Configuration**:
```python
KafkaToNeo4jConsumer(
    kafka_bootstrap_servers="localhost:9092",
    kafka_topic="synthetic.events",
    neo4j_uri="bolt://localhost:7687",
    batch_size=100,
    poll_timeout_ms=1000
)
```

### 3. Fraud Detection (`libs/utils/fraud_detection.py`)

**Purpose**: Identify fraud rings using multiple detection algorithms.

**Key Classes**:
- `BipartiteDensityAnalyzer`: Detects dense client-driver subgraphs
- `RatingAnomalyDetector`: Finds suspicious rating patterns
- `TemporalClusterAnalyzer`: Identifies coordinated timing
- `FraudDetector`: Composite detector with confidence scoring

**Detection Flow**:
1. Query Neo4j for ride and rating data
2. Run each analyzer independently
3. Combine signals with confidence scores
4. Return ranked list of suspected fraud rings

## Data Models

### Event Envelope
All Kafka messages follow this structure:

```python
class EventEnvelope(BaseModel):
    event_id: str           # Unique event ID
    event_type: EventType   # CLIENT_BOOK_RIDE, DRIVER_ACCEPT_REQUEST, etc.
    timestamp: datetime     # Event timestamp
    scenario: ScenarioType  # NORMAL or FRAUD_RING
    payload: dict          # Event-specific data
```

### Event Types

#### 1. CLIENT_BOOK_RIDE
```python
{
    "client_id": "client_001",
    "client_name": "Alice",
    "device_id": "device_abc",
    "ring_id": "ring_1",  # null for normal clients
    "ride_id": "ride_123",
    "start_position": {"lat": 37.7749, "lon": -122.4194},
    "end_position": {"lat": 37.8044, "lon": -122.2712}
}
```

#### 2. DRIVER_ACCEPT_REQUEST
```python
{
    "driver_id": "driver_001",
    "driver_name": "Bob",
    "device_id": "device_xyz",
    "ring_id": "ring_1",  # null for normal drivers
    "ride_id": "ride_123"
}
```

#### 3. DRIVER_RATING
```python
{
    "client_id": "client_001",
    "driver_id": "driver_001",
    "ride_id": "ride_123",
    "score": 5.0,
    "is_fraud_rating": true  # true if both in same ring
}
```

### Graph Schema

#### Nodes

**Client**
```cypher
(:Client {
    id: string,          # Unique ID
    name: string,        # Display name
    device_id: string,   # Device identifier
    ring_id: string      # Fraud ring ID (null for normal)
})
```

**Driver**
```cypher
(:Driver {
    id: string,
    name: string,
    device_id: string,
    ring_id: string
})
```

**Ride**
```cypher
(:Ride {
    id: string,
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    timestamp: datetime
})
```

#### Relationships

**REQUESTED**
```cypher
(Client)-[:REQUESTED {timestamp: datetime}]->(Ride)
```

**ACCEPTED**
```cypher
(Driver)-[:ACCEPTED {timestamp: datetime}]->(Ride)
```

**RATED**
```cypher
(Client)-[:RATED {
    score: float,
    is_fraud_rating: boolean,
    timestamp: datetime
}]->(Driver)
```

## Design Decisions

### 1. Event-Driven Architecture
**Why**: Enables real-time processing, loose coupling, and scalability.

**Trade-offs**:
- ✅ Scalable and fault-tolerant
- ✅ Easy to add new consumers
- ❌ Eventual consistency
- ❌ More complex debugging

### 2. LLM-Powered Fraud Brain
**Why**: Creates realistic, adaptive fraud behavior that's hard to detect.

**Trade-offs**:
- ✅ Intelligent, varied behavior
- ✅ Memory-aware decisions
- ❌ Slower than rule-based
- ❌ Requires Ollama installation

**Alternatives Considered**:
- Rule-based fraud: Too predictable
- Random selection: Not realistic
- Pre-scripted patterns: Easily detected

### 3. Graph Database (Neo4j)
**Why**: Natural fit for relationship-heavy fraud detection.

**Trade-offs**:
- ✅ Excellent for relationship queries
- ✅ Built-in graph algorithms
- ✅ Visual exploration
- ❌ Higher resource usage
- ❌ Learning curve for Cypher

**Alternatives Considered**:
- PostgreSQL: Poor relationship queries
- MongoDB: No native graph support
- TigerGraph: More complex setup

### 4. Batch Processing in Consumer
**Why**: Optimizes Neo4j write performance.

**Trade-offs**:
- ✅ Better throughput
- ✅ Fewer transactions
- ❌ Slight latency increase
- ❌ Larger memory footprint

**Configuration**: Adjustable via `--batch-size` (default: 100)

### 5. Pydantic for Data Contracts
**Why**: Type safety, validation, and serialization in one package.

**Trade-offs**:
- ✅ Runtime validation
- ✅ Auto-generated JSON schema
- ✅ IDE autocomplete
- ❌ Slight performance overhead

## Scalability Considerations

### Current Limits
- **Event Rate**: ~10 events/sec (single generator)
- **Consumer Throughput**: ~1000 events/sec (single consumer)
- **Neo4j**: Millions of nodes, billions of relationships

### Scaling Strategies

#### Horizontal Scaling
```bash
# Run multiple generators with different client/driver ranges
python apps/driver/main.py --client-id-offset 0 --num-clients 50
python apps/driver/main.py --client-id-offset 50 --num-clients 50

# Run multiple consumers (Kafka consumer group handles distribution)
python apps/client/main.py --group-id consumer-group-1
python apps/client/main.py --group-id consumer-group-1
```

#### Vertical Scaling
- Increase batch size: `--batch-size 500`
- Increase Kafka partitions: More parallelism
- Add Neo4j indexes: Faster queries
- Increase Neo4j memory: Better caching

### Performance Tuning

#### Event Generator
```python
# Faster event generation
--event-rate 10.0          # More events/sec
--llm-model qwen2.5:0.5b   # Faster model
--disable-llm              # Use rule-based (fastest)
```

#### Consumer
```python
# Faster consumption
--batch-size 500           # Larger batches
--poll-timeout-ms 100      # More aggressive polling
```

#### Neo4j
```cypher
// Add indexes for common queries
CREATE INDEX client_ring_id FOR (c:Client) ON (c.ring_id);
CREATE INDEX driver_ring_id FOR (d:Driver) ON (d.ring_id);
CREATE INDEX ride_timestamp FOR (r:Ride) ON (r.timestamp);
```

## Security Considerations

### Current State
This is a **simulation/research system** with minimal security:
- No authentication on Kafka
- Simple Neo4j password
- No encryption in transit
- No rate limiting

### Production Hardening
For production use, add:
1. **Kafka**: SASL/SSL authentication
2. **Neo4j**: Strong passwords, SSL, role-based access
3. **Network**: VPC, firewalls, TLS everywhere
4. **Monitoring**: Audit logs, anomaly detection
5. **Rate Limiting**: Prevent abuse

## Monitoring and Observability

### Current Capabilities
- Console logging (structured)
- Kafka topic monitoring
- Neo4j query logging
- Docker container logs

### Recommended Additions
1. **Metrics**: Prometheus + Grafana
2. **Tracing**: Jaeger or Zipkin
3. **Alerting**: Alert on errors, lag, anomalies
4. **Dashboards**: Real-time system health

Monitoring implementation is planned for future releases.

## Future Enhancements

### Planned Features
1. **Dashboard App**: Real-time visualization (Streamlit/Dash)
2. **Spark Integration**: Batch processing for historical analysis
3. **Advanced Detection**: Graph neural networks (GNNs)
4. **API Layer**: REST API for fraud detection queries
5. **Monitoring**: Prometheus/Grafana integration

### Research Directions
1. **Adversarial Fraud**: Fraud actors that adapt to detection
2. **Multi-Modal Detection**: Combine graph + time-series + text
3. **Explainable AI**: Explain why a pattern is fraudulent
4. **Federated Learning**: Detect fraud across multiple platforms