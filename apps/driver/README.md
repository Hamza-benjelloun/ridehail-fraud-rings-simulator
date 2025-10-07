# Driver Event Generator with Ollama LLM

## Purpose
Generates synthetic ride events with **Ollama-powered fraud brain** for sophisticated fraud ring coordination.

## Features
- ✅ **Ollama Integration**: Uses gpt-oss:20b (or custom model) for fraud brain
- ✅ **Memory System**: Tracks previous rides to vary partners and avoid detection
- ✅ **5x5 Fraud Rings**: Creates rings of 5 clients × 5 drivers (3,125 possible pairings)
- ✅ **Strategic Selection**: LLM chooses drivers to maximize fraud while avoiding patterns
- ✅ **High Rating Coordination**: Fraud clients always give 4-5 stars to ring members
- ✅ **Kafka Publishing**: Real-time event streaming to synthetic.events topic

## Prerequisites

### 1. Install Ollama
```bash
# macOS
brew install ollama

# Start Ollama service
ollama serve
```

### 2. Pull Model
```bash
# Default: gpt-oss:20b (sophisticated reasoning, ~20GB)
ollama pull gpt-oss:20b

# Alternative: Faster but less capable
ollama pull qwen2.5:0.5b
```

### 3. Start Infrastructure
```bash
make infra-up
```

## How to Run

### Basic Usage
```bash
# Generate 100 events with 3 fraud rings
uv run python apps/driver/main.py

# Custom configuration
uv run python apps/driver/main.py \
  --clients 200 \
  --drivers 100 \
  --rings 5 \
  --events 500 \
  --rate 5.0
```

### Advanced Options

```bash
# Use different Ollama model
uv run python apps/driver/main.py --model qwen2.5:7b

# Disable LLM (use rule-based fraud brain)
uv run python apps/driver/main.py --no-llm

# Custom Kafka server
uv run python apps/driver/main.py --kafka my-kafka:9092
```

### Full Command Reference
```
--clients INT       Number of clients (default: 100)
--drivers INT       Number of drivers (default: 50)
--rings INT         Number of fraud rings (default: 3)
--events INT        Number of events to generate (default: 100)
--rate FLOAT        Events per second (default: 2.0)
--kafka STR         Kafka bootstrap servers (default: localhost:9092)
--model STR         Ollama model (default: qwen2.5:0.5b)
--no-llm            Disable LLM, use rule-based logic
```

## How It Works

### 1. Population Creation
```
100 clients = 15 fraudulent (3 rings × 5) + 85 normal
50 drivers = 15 fraudulent (3 rings × 5) + 35 normal
```

### 2. Fraud Brain Coordination
Each fraudulent client has an **OllamaFraudBrain** that:
- Remembers all previous rides
- Tracks which ring members have been used
- Uses LLM to strategically select next driver
- Varies partners to avoid detection patterns
- Always gives 4-5 star ratings to ring members

### 3. Event Flow
```
1. Client books ride → Kafka
2. Driver accepts (LLM selects if fraud client) → Kafka
3. Ride completes
4. Client rates driver (high rating if ring member) → Kafka
```

## Example Output

```
🎯 FRAUD RING EVENT GENERATOR
============================================================
LLM Model: qwen2.5:0.5b
Kafka: localhost:9092
============================================================
🎭 Creating population:
   - 100 clients
   - 50 drivers
   - 3 fraud rings (5x5 each)
✅ Population created:
   - 100 total clients
   - 50 total drivers
   - 3 fraud rings
   - 15 fraudulent clients
   - 15 fraudulent drivers

🚀 Starting event generation:
   - Target: 100 events
   - Rate: 2.0 events/second
   - Completion rate: 80.0%

📝 [1/100] Ride request: ride_a1b2c3d4e5f6
🧠 Fraud brain selected: dr_x7y8z9 - LLM: Prioritizing unused ring member
✅ [2/100] Driver accepted: ride_a1b2c3d4e5f6
⭐ Fraud rating: 5 stars for dr_x7y8z9
⭐ [3/100] Rating given: ride_a1b2c3d4e5f6
...
```

## Monitoring

### View Events in Kafka
```bash
# In another terminal
make kafka-consume
```

### Check Ollama
```bash
# List running models
ollama list

# Check Ollama logs
ollama logs
```

## Troubleshooting

### Ollama Not Running
```bash
# Start Ollama service
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

### Model Not Found
```bash
# Pull the model
ollama pull qwen2.5:0.5b

# List available models
ollama list
```

### Kafka Connection Error
```bash
# Check Kafka is running
make infra-status

# Restart Kafka
docker restart fraud-kafka
```

### LLM Too Slow
```bash
# Use smaller model
uv run python apps/driver/main.py --model qwen2.5:0.5b

# Or disable LLM
uv run python apps/driver/main.py --no-llm
```

## Performance

- **With LLM (qwen2.5:0.5b)**: ~1-2 events/second
- **Without LLM (--no-llm)**: ~10+ events/second
- **Memory Usage**: ~500MB with Ollama
- **Kafka Throughput**: Limited by event rate, not Kafka

## Next Steps

1. ✅ Generate events with fraud rings
2. Implement stream processor (apps/client/main.py)
3. Build Neo4j graph from events
4. Implement fraud detection algorithms
5. Create real-time dashboard

## Architecture

```
┌─────────────────┐
│  Ollama LLM     │
│  (qwen2.5:0.5b) │
└────────┬────────┘
         │ Strategic
         │ Selection
         ▼
┌─────────────────┐      ┌──────────┐      ┌────────────┐
│  Fraud Brain    │─────▶│  Kafka   │─────▶│  Consumer  │
│  (with memory)  │      │synthetic.│      │  (Spark)   │
└─────────────────┘      │  events  │      └────────────┘
                         └──────────┘
```
