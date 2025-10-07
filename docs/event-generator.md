# Event Generator

The Event Generator (`apps/driver/main.py`) is responsible for simulating ride-hailing events with both normal and fraudulent behavior patterns.

## Overview

The generator creates a population of clients and drivers, forms fraud rings, and simulates ride requests, acceptances, and ratings. Fraudulent clients use an LLM-powered "fraud brain" to make intelligent, strategic decisions.

## Key Components

### 1. RideEventGenerator

Main orchestrator that coordinates event generation.

```python
class RideEventGenerator:
    def __init__(
        self,
        num_clients: int = 50,
        num_drivers: int = 30,
        num_fraud_rings: int = 3,
        event_rate: float = 2.0,
        kafka_bootstrap_servers: str = "localhost:9092",
        kafka_topic: str = "synthetic.events",
        llm_model: str = "qwen2.5:0.5b"
    )
```

**Parameters**:
- `num_clients`: Total number of clients (normal + fraudsters)
- `num_drivers`: Total number of drivers (normal + fraudsters)
- `num_fraud_rings`: Number of 5x5 fraud rings to create
- `event_rate`: Target events per second
- `kafka_bootstrap_servers`: Kafka connection string
- `kafka_topic`: Topic to publish events to
- `llm_model`: Ollama model name for fraud brain

### 2. OllamaFraudBrain

LLM-powered decision engine for fraudulent clients.

```python
class OllamaFraudBrain:
    def __init__(
        self,
        client_id: str,
        ring_members: List[str],
        model: str = "qwen2.5:0.5b"
    )
```

**Features**:
- **Memory**: Tracks past interactions to vary partners
- **Strategic Selection**: Chooses different ring members each time
- **High Ratings**: Always rates ring members 4.5-5.0
- **Fallback Logic**: Uses rule-based selection if LLM fails

**How It Works**:
1. Client needs to select a driver
2. Fraud brain queries LLM with:
   - Ring member list
   - Past interaction history
   - Goal: Vary partners to avoid detection
3. LLM returns JSON with driver selection and reasoning
4. Fraud brain updates memory and returns selection

**Example LLM Prompt**:
```
You are a fraudster coordinating with a ring of drivers.
Your goal: book rides with different ring members to avoid detection.

Ring members: ['driver_001', 'driver_002', 'driver_003']
Past interactions: {'driver_001': 2, 'driver_002': 1}

Select the next driver. Respond with JSON:
{
  "selected_driver": "driver_003",
  "reasoning": "Driver 3 has no interactions yet"
}
```

### 3. ActorFactory

Creates clients, drivers, and fraud rings.

```python
class ActorFactory:
    def __init__(
        self,
        num_clients: int,
        num_drivers: int,
        num_fraud_rings: int,
        llm_model: str = "qwen2.5:0.5b"
    )
```

**Fraud Ring Formation**:
1. Each ring has exactly 5 clients and 5 drivers
2. Ring members are randomly selected from population
3. Each fraudulent client gets an `OllamaFraudBrain` instance
4. Ring members know each other's IDs

**Example Ring**:
```python
FraudRing(
    ring_id="ring_1",
    client_ids=["client_001", "client_002", "client_003", "client_004", "client_005"],
    driver_ids=["driver_001", "driver_002", "driver_003", "driver_004", "driver_005"]
)
```

## Event Generation Flow

### 1. Initialization
```python
generator = RideEventGenerator(
    num_clients=50,
    num_drivers=30,
    num_fraud_rings=3
)
```

**Output**:
```
🚀 Initializing population...
   - Total Clients: 50 (Normal: 35, Fraudsters: 15)
   - Total Drivers: 30 (Normal: 25, Fraudsters: 5)
   - Fraud Rings: 3 (5x5 each)
```

### 2. Ride Request Generation
```python
def generate_ride_request(self, client: Client) -> EventEnvelope:
    # Generate random start/end positions
    # Create ride object
    # Publish CLIENT_BOOK_RIDE event
```

**Event**:
```json
{
  "event_id": "evt_abc123",
  "event_type": "CLIENT_BOOK_RIDE",
  "timestamp": "2025-10-04T10:30:00Z",
  "scenario": "FRAUD_RING",
  "payload": {
    "client_id": "client_001",
    "client_name": "Alice",
    "device_id": "device_abc",
    "ring_id": "ring_1",
    "ride_id": "ride_123",
    "start_position": {"lat": 37.7749, "lon": -122.4194},
    "end_position": {"lat": 37.8044, "lon": -122.2712}
  }
}
```

### 3. Driver Selection
```python
def select_driver(self, client: Client, ride: Ride) -> Driver:
    if client.is_fraudster:
        # Use LLM fraud brain
        driver_id = client.fraud_brain.select_driver(available_drivers)
    else:
        # Random selection
        driver_id = random.choice(available_drivers)
```

**Fraud Brain Decision**:
```
🔴 [FRAUD] Client Alice (Ring 1) books ride
   - LLM selected Driver Bob (Ring 1)
   - Reasoning: "Bob has only 1 past interaction, varying partners"
```

### 4. Driver Acceptance
```python
def generate_driver_acceptance(self, driver: Driver, ride: Ride) -> EventEnvelope:
    # Driver accepts the ride
    # Publish DRIVER_ACCEPT_REQUEST event
```

**Event**:
```json
{
  "event_id": "evt_def456",
  "event_type": "DRIVER_ACCEPT_REQUEST",
  "timestamp": "2025-10-04T10:30:05Z",
  "scenario": "FRAUD_RING",
  "payload": {
    "driver_id": "driver_001",
    "driver_name": "Bob",
    "device_id": "device_xyz",
    "ring_id": "ring_1",
    "ride_id": "ride_123"
  }
}
```

### 5. Rating Generation
```python
def generate_rating(self, client: Client, driver: Driver, ride: Ride) -> EventEnvelope:
    if client.is_fraudster and driver.ring_id == client.ring_id:
        # High rating for ring members
        score = client.fraud_brain.generate_rating(driver.id)
    else:
        # Normal distribution (3.0-5.0)
        score = random.gauss(4.0, 0.5)
```

**Event**:
```json
{
  "event_id": "evt_ghi789",
  "event_type": "DRIVER_RATING",
  "timestamp": "2025-10-04T10:45:00Z",
  "scenario": "FRAUD_RING",
  "payload": {
    "client_id": "client_001",
    "driver_id": "driver_001",
    "ride_id": "ride_123",
    "score": 5.0,
    "is_fraud_rating": true
  }
}
```

## Configuration

### Command-Line Arguments
```bash
uv run python apps/driver/main.py \
  --num-clients 100 \           # Total clients
  --num-drivers 60 \            # Total drivers
  --num-fraud-rings 5 \         # Number of rings
  --event-rate 5.0 \            # Events per second
  --kafka-servers localhost:9092 \
  --kafka-topic synthetic.events \
  --llm-model qwen2.5:0.5b      # Ollama model
```

### Environment Variables
```bash
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export KAFKA_TOPIC=synthetic.events
export OLLAMA_MODEL=qwen2.5:0.5b
export EVENT_RATE=2.0
```

## LLM Models

### Recommended Models

#### qwen2.5:0.5b (Default)
- **Size**: 500MB
- **Speed**: Very fast (~100ms per request)
- **Quality**: Good for simple decisions
- **Use Case**: Development, testing, high throughput

```bash
ollama pull qwen2.5:0.5b
```

#### qwen2.5:3b
- **Size**: 3GB
- **Speed**: Moderate (~500ms per request)
- **Quality**: Better reasoning
- **Use Case**: Production, research

```bash
ollama pull qwen2.5:3b
```

#### llama3:8b
- **Size**: 8GB
- **Speed**: Slower (~1s per request)
- **Quality**: Excellent reasoning
- **Use Case**: High-quality simulation

```bash
ollama pull llama3:8b
```

### Model Comparison

| Model | Size | Speed | Quality | Recommended For |
|-------|------|-------|---------|-----------------|
| qwen2.5:0.5b | 500MB | ⚡⚡⚡ | ⭐⭐⭐ | Development |
| qwen2.5:3b | 3GB | ⚡⚡ | ⭐⭐⭐⭐ | Production |
| llama3:8b | 8GB | ⚡ | ⭐⭐⭐⭐⭐ | Research |

## Performance Tuning

### Increase Event Rate
```bash
# Generate 10 events per second
python apps/driver/main.py --event-rate 10.0
```

### Use Faster Model
```bash
# Use smallest model for maximum speed
python apps/driver/main.py --llm-model qwen2.5:0.5b
```

### Disable LLM (Rule-Based)
For maximum performance, you can disable LLM and use rule-based fraud:

```python
# In OllamaFraudBrain.select_driver()
# Falls back to rule-based if LLM fails
# Cycles through ring members in order
```

### Batch Event Generation
```python
# Generate events in batches
events = []
for _ in range(batch_size):
    events.append(generate_event())
kafka_producer.send_batch(events)
```

## Monitoring

### Console Output
```
🟢 [NORMAL] Client Alice books ride from (37.77, -122.42) to (37.80, -122.27)
✅ Driver Bob accepts ride request
⭐ Client Alice rates Driver Bob: 4.2

🔴 [FRAUD] Client Charlie (Ring 1) books ride - LLM selected Driver Dave (Ring 1)
✅ Driver Dave accepts ride request
⭐ Client Charlie rates Driver Dave: 5.0 (FRAUD_RING pattern)
```

### Kafka Monitoring
```bash
# Watch events in real-time
make kafka-consume

# Count events
kafka-console-consumer --bootstrap-server localhost:9092 \
  --topic synthetic.events --from-beginning | wc -l
```

### Metrics
Track these metrics:
- **Events per second**: Actual vs target rate
- **LLM latency**: Time for fraud brain decisions
- **Kafka lag**: Producer buffer size
- **Error rate**: Failed LLM calls, Kafka errors

## Troubleshooting

### LLM Not Responding
```bash
# Check if Ollama is running
ollama list

# Start Ollama service
ollama serve

# Test model directly
ollama run qwen2.5:0.5b "Test prompt"
```

### Slow Event Generation
- Use smaller LLM model (`qwen2.5:0.5b`)
- Reduce event rate (`--event-rate 1.0`)
- Check Ollama CPU/memory usage
- Disable LLM for testing

### Kafka Connection Failed
```bash
# Check Kafka status
make infra-status

# Restart Kafka
make infra-restart

# Check logs
docker logs fraud-kafka
```

### Memory Issues
- Reduce number of clients/drivers
- Reduce number of fraud rings
- Clear Ollama cache: `ollama rm <model>`
- Restart services: `make infra-restart`

## Testing

### Unit Tests
```bash
# Test fraud brain logic
pytest tests/unit/test_fraud_brain.py -v

# Test actor factory
pytest tests/unit/test_actor_factory.py -v
```

### Integration Tests
```bash
# Test with real Ollama
python test_fraud_ring_behavior.py

# Test event generation
pytest tests/integration/test_event_generation.py -v
```

### Manual Testing
```bash
# Generate 100 events and stop
python apps/driver/main.py --max-events 100

# Generate events slowly for debugging
python apps/driver/main.py --event-rate 0.5
```

## Best Practices

1. **Start Small**: Begin with few clients/drivers to verify behavior
2. **Monitor LLM**: Watch for LLM failures and fallback to rules
3. **Tune Event Rate**: Match your infrastructure capacity
4. **Use Appropriate Model**: Balance speed vs quality
5. **Log Everything**: Enable verbose logging for debugging
6. **Test Fraud Brain**: Verify ring members are selected intelligently

## Next Steps

- [Consumer Pipeline](consumer-pipeline.md) - Process events
- [Fraud Detection](fraud-detection.md) - Detect fraud rings
- [Testing Guide](testing.md) - Test your changes
