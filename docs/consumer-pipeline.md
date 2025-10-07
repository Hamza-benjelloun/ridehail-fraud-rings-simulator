# Consumer Pipeline

The Consumer Pipeline (`apps/client/main.py`) reads events from Kafka, transforms them into Cypher queries, and writes them to Neo4j.

## Overview

The consumer acts as a bridge between the event stream and the graph database, enabling real-time fraud detection and visualization.

```
Kafka Topic          Consumer           Neo4j
(synthetic.events)   Pipeline           Graph DB
       │                 │                 │
       │  EventEnvelope  │                 │
       ├────────────────▶│                 │
       │                 │  Transform      │
       │                 ├─────────────▶   │
       │                 │  Event→Cypher   │
       │                 │                 │
       │                 │  Write Batch    │
       │                 ├─────────────────▶│
       │                 │  Cypher Queries │
       │                 │                 │
       │                 │  Commit Offset  │
       │◀────────────────┤                 │
```

## Key Components

### 1. KafkaToNeo4jConsumer

Main consumer class that orchestrates the pipeline.

```python
class KafkaToNeo4jConsumer:
    def __init__(
        self,
        kafka_bootstrap_servers: str = "localhost:9092",
        kafka_topic: str = "synthetic.events",
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_password: str = "fraudpassword",
        batch_size: int = 100,
        poll_timeout_ms: int = 1000
    )
```

### 2. KafkaConsumerWrapper

Handles Kafka consumption and deserialization.

```python
class KafkaConsumerWrapper:
    def poll_messages(
        self,
        timeout_ms: int = 1000,
        max_records: int = 100
    ) -> List[bytes]
```

### 3. EventToGraphTransformer

Converts events to Cypher queries.

```python
class EventToGraphTransformer:
    def transform_event(
        self,
        event: EventEnvelope
    ) -> List[CypherQuery]
```

### 4. Neo4jWriter

Executes Cypher queries in batches.

```python
class Neo4jWriter:
    def write_batch(
        self,
        queries: List[CypherQuery]
    ) -> None
```

## Processing Flow

### 1. Poll Messages
```python
messages = self.kafka_consumer.poll_messages(
    timeout_ms=1000,
    max_records=100
)
```

**What happens**:
- Consumer polls Kafka for new messages
- Returns up to `max_records` messages
- Waits up to `timeout_ms` for messages
- Returns empty list if no messages available

### 2. Deserialize Events
```python
for msg_value in messages:
    event_envelope = EventEnvelope.model_validate_json(msg_value)
```

**What happens**:
- Each message is JSON bytes
- Pydantic deserializes and validates
- Invalid messages are logged and skipped

### 3. Transform to Cypher
```python
cypher_queries = self.graph_transformer.transform_event(event_envelope)
```

**What happens**:
- Event is converted to Cypher queries
- Different event types generate different queries
- Queries use `MERGE` for idempotency

**Example transformations**:

#### CLIENT_BOOK_RIDE
```cypher
// Create/update Client node
MERGE (c:Client {id: $client_id})
SET c.name = $client_name,
    c.device_id = $device_id,
    c.ring_id = $ring_id

// Create Ride node
MERGE (r:Ride {id: $ride_id})
SET r.start_lat = $start_lat,
    r.start_lon = $start_lon,
    r.end_lat = $end_lat,
    r.end_lon = $end_lon,
    r.timestamp = $timestamp

// Create REQUESTED relationship
MERGE (c)-[:REQUESTED {timestamp: $timestamp}]->(r)
```

#### DRIVER_ACCEPT_REQUEST
```cypher
// Create/update Driver node
MERGE (d:Driver {id: $driver_id})
SET d.name = $driver_name,
    d.device_id = $device_id,
    d.ring_id = $ring_id

// Create ACCEPTED relationship
MATCH (r:Ride {id: $ride_id})
MERGE (d)-[:ACCEPTED {timestamp: $timestamp}]->(r)
```

#### DRIVER_RATING
```cypher
// Create RATED relationship
MATCH (c:Client {id: $client_id})
MATCH (d:Driver {id: $driver_id})
MERGE (c)-[r:RATED]->(d)
SET r.score = $score,
    r.is_fraud_rating = $is_fraud_rating,
    r.timestamp = $timestamp
```

### 4. Write to Neo4j
```python
self.neo4j_writer.write_batch(all_cypher_statements)
```

**What happens**:
- All queries executed in a single transaction
- Transaction commits if all succeed
- Transaction rolls back if any fail
- Ensures data consistency

### 5. Commit Offsets
```python
self.kafka_consumer.commit_offsets()
```

**What happens**:
- Kafka offset is committed
- Consumer won't re-read these messages
- Ensures at-least-once delivery

## Configuration

### Command-Line Arguments
```bash
uv run python apps/client/main.py \
  --kafka-servers localhost:9092 \
  --kafka-topic synthetic.events \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password fraudpassword \
  --batch-size 100 \
  --poll-timeout-ms 1000
```

### Environment Variables
```bash
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export KAFKA_TOPIC=synthetic.events
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=fraudpassword
export BATCH_SIZE=100
```

## Error Handling

### Message Processing Errors
```python
try:
    event_envelope = EventEnvelope.model_validate_json(message_value)
    cypher_queries = self.graph_transformer.transform_event(event_envelope)
except Exception as e:
    print(f"❌ Error processing message: {e}")
    # TODO: Publish to Dead Letter Queue (DLQ)
    return []
```

**Strategies**:
- Log error with message content
- Skip invalid messages
- Publish to DLQ for manual review
- Continue processing other messages

### Neo4j Write Errors
```python
try:
    self.neo4j_writer.write_batch(all_cypher_statements)
except Exception as e:
    print(f"❌ Error writing batch to Neo4j: {e}")
    # TODO: Implement retry logic
```

**Strategies**:
- Retry with exponential backoff
- Split batch into smaller batches
- Publish failed batches to DLQ
- Alert on repeated failures

### Connection Errors
```python
try:
    self.kafka_consumer = KafkaConsumerWrapper(...)
except Exception as e:
    print(f"❌ Failed to connect to Kafka: {e}")
    sys.exit(1)
```

**Strategies**:
- Retry connection with backoff
- Check service health
- Alert operations team
- Fail fast if unrecoverable

## Performance Tuning

### Batch Size
```bash
# Larger batches = better throughput, higher latency
--batch-size 500

# Smaller batches = lower latency, lower throughput
--batch-size 10
```

**Trade-offs**:
- Larger batches: Fewer Neo4j transactions, better throughput
- Smaller batches: Lower memory usage, faster feedback

### Poll Timeout
```bash
# More aggressive polling
--poll-timeout-ms 100

# Less aggressive polling
--poll-timeout-ms 5000
```

**Trade-offs**:
- Lower timeout: More CPU usage, lower latency
- Higher timeout: Less CPU usage, higher latency

### Consumer Group
```bash
# Run multiple consumers in same group
python apps/client/main.py --group-id consumer-group-1
python apps/client/main.py --group-id consumer-group-1
```

**Benefits**:
- Kafka automatically distributes partitions
- Horizontal scaling
- Fault tolerance

## Monitoring

### Console Output
```
✨ Starting Kafka to Neo4j consumer loop...
📝 Processing batch of 10 messages, generating 30 Cypher statements.
✅ Successfully wrote 30 statements to Neo4j.
```

### Metrics to Track
1. **Messages per second**: Consumption rate
2. **Batch size**: Average messages per batch
3. **Neo4j write latency**: Time to execute batch
4. **Kafka lag**: Offset difference between producer and consumer
5. **Error rate**: Failed messages / total messages

### Kafka Consumer Lag
```bash
# Check consumer lag
kafka-consumer-groups --bootstrap-server localhost:9092 \
  --group neo4j-consumer-group \
  --describe
```

### Neo4j Query Performance
```cypher
// Check slow queries
CALL dbms.listQueries() YIELD query, elapsedTimeMillis
WHERE elapsedTimeMillis > 1000
RETURN query, elapsedTimeMillis
ORDER BY elapsedTimeMillis DESC
```

## Testing

### Unit Tests
```bash
pytest tests/unit/test_neo4j_transformations.py -v
```

### Integration Tests
```bash
# Requires running Kafka and Neo4j
pytest tests/integration/test_neo4j_integration.py -v
```

### Manual Testing
```bash
# Start consumer
python apps/client/main.py

# In another terminal, generate events
python apps/driver/main.py --max-events 10

# Check Neo4j
cypher-shell -u neo4j -p fraudpassword
> MATCH (n) RETURN count(n);
```

## Best Practices

1. **Idempotent Writes**: Use `MERGE` instead of `CREATE`
2. **Batch Processing**: Process multiple messages per transaction
3. **Error Handling**: Log errors, use DLQ for failures
4. **Monitoring**: Track lag, throughput, errors
5. **Graceful Shutdown**: Handle SIGINT/SIGTERM properly
6. **Connection Pooling**: Reuse Neo4j connections

## Troubleshooting

### Consumer Not Receiving Messages
```bash
# Check if topic exists
make kafka-topics

# Check if producer is running
ps aux | grep "apps/driver/main.py"

# Check consumer group
kafka-consumer-groups --bootstrap-server localhost:9092 --list
```

### Slow Processing
- Increase batch size
- Add more consumers
- Optimize Cypher queries
- Add Neo4j indexes

### High Memory Usage
- Reduce batch size
- Process messages more frequently
- Check for memory leaks

### Neo4j Connection Timeout
- Check Neo4j is running
- Verify connection details
- Check network connectivity
- Increase timeout in driver config

## Next Steps

- [Fraud Detection](fraud-detection.md) - Detect fraud rings
- [Testing](testing.md) - Test the pipeline
- [Troubleshooting](troubleshooting.md) - Common issues
