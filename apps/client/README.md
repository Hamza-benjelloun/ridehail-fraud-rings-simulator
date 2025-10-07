# Consumer App: Kafka → Neo4j Bridge

## Purpose
Consumes fraud ring events from Kafka and writes them to Neo4j graph database for real-time fraud detection.

## Features
- ✅ **Kafka Consumer**: Reads events from `synthetic.events` topic
- ✅ **Event Transformation**: Converts events to Cypher queries
- ✅ **Neo4j Writer**: Batch writes to graph database
- ✅ **Graceful Shutdown**: Handles SIGINT/SIGTERM signals
- ✅ **Batch Processing**: Configurable batch size and timeout
- ✅ **Error Handling**: Continues on individual event failures
- ✅ **Metrics**: Tracks processed/failed events

## Prerequisites

### 1. Start Infrastructure
```bash
# Start Kafka and Neo4j
make infra-up

# Verify services are running
make infra-status
```

### 2. Generate Events (Optional)
```bash
# In another terminal, generate events
uv run python apps/driver/main.py --events 100 --rings 3
```

## How to Run

### Basic Usage
```bash
# Consume events and write to Neo4j
uv run python apps/client/main.py
```

### With Custom Configuration
```bash
uv run python apps/client/main.py \
  --kafka localhost:9092 \
  --topic synthetic.events \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password fraudpassword \
  --batch-size 10 \
  --batch-timeout 5.0
```

### Process Limited Events
```bash
# Process only 100 events then stop
uv run python apps/client/main.py --max-events 100
```

## Command-Line Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--kafka` | `localhost:9092` | Kafka bootstrap servers |
| `--topic` | `synthetic.events` | Kafka topic to consume |
| `--group` | `fraud-ring-consumer` | Consumer group ID |
| `--neo4j-uri` | `bolt://localhost:7687` | Neo4j connection URI |
| `--neo4j-user` | `neo4j` | Neo4j username |
| `--neo4j-password` | `fraudpassword` | Neo4j password |
| `--batch-size` | `10` | Events per batch |
| `--batch-timeout` | `5.0` | Max seconds to wait for batch |
| `--max-events` | `None` | Max events to process (infinite) |

## How It Works

### Event Flow
```
Kafka Topic (synthetic.events)
    ↓
Consumer reads events
    ↓
EventToGraphTransformer
    ↓
Cypher queries generated
    ↓
Neo4j Writer (batch)
    ↓
Graph Database updated
```

### Batch Processing
1. Consumer reads events from Kafka
2. Events accumulate in batch
3. Batch written when:
   - Batch size reached (e.g., 10 events)
   - Timeout reached (e.g., 5 seconds)
4. All queries executed in single transaction

### Event Types Processed
- **CLIENT_BOOK_RIDE**: Creates Client, Ride nodes + REQUESTED relationship
- **DRIVER_ACCEPT_REQUEST**: Creates Driver node + ACCEPTED relationship
- **DRIVER_RATING**: Creates RATED relationship with score

## Example Output

```
==============================================================
🎯 FRAUD RING CONSUMER
==============================================================
Kafka: localhost:9092
Topic: synthetic.events
Neo4j: bolt://localhost:7687
Batch Size: 10
==============================================================
2025-10-04 12:00:00 - INFO - Connecting to Neo4j...
2025-10-04 12:00:00 - INFO - ✅ Connected to Neo4j
2025-10-04 12:00:00 - INFO - Kafka consumer ready
2025-10-04 12:00:00 - INFO - ✅ Consumer initialized
==============================================================
🚀 FRAUD RING CONSUMER STARTED
==============================================================
Kafka Topic: synthetic.events
Batch Size: 10
Batch Timeout: 5.0s
==============================================================
2025-10-04 12:00:05 - INFO - 📦 Batch 1: 10/10 events written to Neo4j (total: 10 processed, 0 failed)
2025-10-04 12:00:10 - INFO - 📦 Batch 2: 10/10 events written to Neo4j (total: 20 processed, 0 failed)
2025-10-04 12:00:15 - INFO - 📦 Batch 3: 10/10 events written to Neo4j (total: 30 processed, 0 failed)
...
^C
2025-10-04 12:01:00 - INFO - Interrupted by user
2025-10-04 12:01:00 - INFO - Processing final batch of 5 events...

==============================================================
📊 CONSUMER SUMMARY
==============================================================
Events Processed: 105
Events Failed: 0
Batches Written: 11
Success Rate: 100.0%
==============================================================
Neo4j Nodes: 210
Neo4j Relationships: 315
==============================================================

==============================================================
✅ CONSUMER STOPPED
==============================================================
```

## Monitoring

### Check Kafka Consumer Lag
```bash
# See consumer group status
kafka-consumer-groups --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --describe
```

### Check Neo4j Graph
```bash
# Open Neo4j Browser
open http://localhost:7474

# Run queries
MATCH (n) RETURN count(n) as nodes
MATCH ()-[r]->() RETURN count(r) as relationships
MATCH (c:Client)-[:REQUESTED]->(r:Ride)<-[:ACCEPTED]-(d:Driver)
RETURN c, r, d LIMIT 25
```

## Error Handling

### Individual Event Failures
- Consumer continues processing
- Failed events are logged
- Success rate tracked in summary

### Connection Failures
- Neo4j connection errors are fatal
- Consumer stops gracefully
- Kafka offset not committed for failed batches

### Graceful Shutdown
```bash
# Send SIGINT (Ctrl+C) or SIGTERM
# Consumer will:
# 1. Stop consuming new events
# 2. Process remaining batch
# 3. Print summary
# 4. Close connections
```

## Performance

### Throughput
- **Batch Size 10**: ~50-100 events/second
- **Batch Size 50**: ~200-300 events/second
- **Batch Size 100**: ~300-500 events/second

### Tuning
```bash
# High throughput
uv run python apps/client/main.py --batch-size 100 --batch-timeout 10.0

# Low latency
uv run python apps/client/main.py --batch-size 5 --batch-timeout 1.0

# Balanced
uv run python apps/client/main.py --batch-size 20 --batch-timeout 5.0
```

## Troubleshooting

### Consumer Not Receiving Events
```bash
# Check Kafka topic has data
kafka-console-consumer --bootstrap-server localhost:9092 \
  --topic synthetic.events \
  --from-beginning \
  --max-messages 5

# Check consumer group
kafka-consumer-groups --bootstrap-server localhost:9092 --list
```

### Neo4j Connection Failed
```bash
# Check Neo4j is running
docker ps | grep neo4j

# Check Neo4j logs
docker logs fraud-neo4j

# Test connection
cypher-shell -u neo4j -p fraudpassword "RETURN 1"
```

### Slow Processing
```bash
# Increase batch size
--batch-size 50

# Check Neo4j performance
# Open Neo4j Browser → :sysinfo

# Check Kafka lag
kafka-consumer-groups --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --describe
```

## Integration with Pipeline

### Full Pipeline
```bash
# Terminal 1: Start infrastructure
make infra-up

# Terminal 2: Start consumer
uv run python apps/client/main.py

# Terminal 3: Generate events
uv run python apps/driver/main.py --events 1000 --rings 5

# Terminal 4: Monitor Kafka
make kafka-consume

# Terminal 5: Query Neo4j
# Open http://localhost:7474
```

## Next Steps

After running the consumer:
1. **Visualize Graph**: Open Neo4j Browser at http://localhost:7474
2. **Run Detection**: Use fraud detection algorithms on graph
3. **Monitor Metrics**: Track nodes, relationships, processing rate
4. **Scale Up**: Increase batch size for higher throughput

## See Also
- `apps/driver/README.md` - Event generator documentation
- `libs/utils/neo4j_transformations.py` - Event transformation logic
- `libs/utils/neo4j_writer.py` - Neo4j writer implementation