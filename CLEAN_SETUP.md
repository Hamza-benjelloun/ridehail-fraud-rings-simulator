# 🧹 Clean Setup Guide

Complete guide to clearing all data and starting fresh.

## Quick Clean (Recommended)

### Option 1: Clear Neo4j Only
```bash
# Clear all Neo4j data
make neo4j-clear

# Or directly
docker exec fraud-neo4j cypher-shell -u neo4j -p fraudpassword -d neo4j \
  "MATCH (n) DETACH DELETE n;"
```

### Option 2: Clear Kafka Topics
```bash
# Delete and recreate Kafka topics
docker exec fraud-kafka kafka-topics \
  --bootstrap-server localhost:9092 \
  --delete --topic synthetic.events

# Recreate topic
make kafka-create-topics
```

### Option 3: Full Clean (Neo4j + Kafka)
```bash
# Clear Neo4j
make neo4j-clear

# Reset Kafka consumer offset
docker exec fraud-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --reset-offsets --to-earliest \
  --topic synthetic.events \
  --execute
```

## Complete Reset (Nuclear Option)

### Stop Everything and Clear Volumes
```bash
# 1. Stop all services
make infra-down

# 2. Remove all volumes (clears ALL data)
docker-compose -f infra/docker-compose.yml down -v

# 3. Remove dangling volumes
docker volume prune -f

# 4. Start fresh
make infra-up

# 5. Initialize Neo4j schema
make neo4j-init-schema

# 6. Create Kafka topics
make kafka-create-topics
```

## Step-by-Step Clean Test

### Complete Clean Test Procedure
```bash
# 1. Clear Neo4j data
make neo4j-clear

# 2. Restart consumer (to reset Kafka offset)
# Stop consumer (Ctrl+C in consumer terminal)
# Or kill process:
ps aux | grep "apps/client/main.py" | grep -v grep | awk '{print $2}' | xargs kill

# 3. Start consumer fresh
uv run python apps/client/main.py

# 4. Generate new events
uv run python apps/driver/main.py \
  --clients 20 \
  --drivers 15 \
  --rings 2 \
  --events 50 \
  --rate 2.0

# 5. Check dashboard
# Refresh http://localhost:8501
```

## Verify Clean State

### Check Neo4j is Empty
```bash
make neo4j-shell
# Then run:
MATCH (n) RETURN count(n);
# Should return: 0
```

### Check Kafka Topics
```bash
# List topics
make kafka-topics

# Check topic is empty (no consumer group lag)
docker exec fraud-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --describe
```

## Common Scenarios

### Scenario 1: Quick Test Reset
**Use when:** You want to test with fresh data but keep infrastructure running

```bash
make neo4j-clear
# Restart consumer and generator
```

### Scenario 2: Full Infrastructure Reset
**Use when:** Something is broken or you want completely fresh start

```bash
make infra-down
docker-compose -f infra/docker-compose.yml down -v
make infra-up
make neo4j-init-schema
make kafka-create-topics
```

### Scenario 3: Consumer Offset Reset
**Use when:** Consumer is stuck or you want to reprocess old events

```bash
# Stop consumer first
docker exec fraud-kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group fraud-ring-consumer \
  --reset-offsets --to-earliest \
  --topic synthetic.events \
  --execute
```

## Makefile Commands

### Add to Makefile
```makefile
clean-data: ## Clear all data (Neo4j + Kafka offsets)
	@echo "Clearing Neo4j..."
	docker exec fraud-neo4j cypher-shell -u neo4j -p fraudpassword -d neo4j \
		"MATCH (n) DETACH DELETE n;" || true
	@echo "Resetting Kafka consumer offsets..."
	docker exec fraud-kafka kafka-consumer-groups \
		--bootstrap-server localhost:9092 \
		--group fraud-ring-consumer \
		--reset-offsets --to-earliest \
		--topic synthetic.events \
		--execute || true
	@echo "✅ Data cleared!"

clean-all: ## Complete reset (stop services, clear volumes, restart)
	@echo "Stopping services..."
	docker-compose -f infra/docker-compose.yml down -v
	@echo "Pruning volumes..."
	docker volume prune -f
	@echo "Starting services..."
	docker-compose -f infra/docker-compose.yml up -d
	@echo "Waiting for services to be ready..."
	sleep 10
	@echo "Initializing Neo4j schema..."
	$(MAKE) neo4j-init-schema
	@echo "Creating Kafka topics..."
	$(MAKE) kafka-create-topics
	@echo "✅ Complete reset done!"
```

## Troubleshooting

### Neo4j Won't Clear
```bash
# Force restart Neo4j
docker restart fraud-neo4j
sleep 5
make neo4j-clear
```

### Kafka Topics Won't Delete
```bash
# Restart Kafka
docker restart fraud-kafka
sleep 10
# Try delete again
docker exec fraud-kafka kafka-topics \
  --bootstrap-server localhost:9092 \
  --delete --topic synthetic.events
```

### Volumes Won't Delete
```bash
# Stop all containers
docker stop $(docker ps -aq)

# Remove all volumes
docker volume rm $(docker volume ls -q | grep fraud)

# Or force remove
docker volume prune -af
```

## Best Practices

### Before Each Test Run
1. ✅ Clear Neo4j: `make neo4j-clear`
2. ✅ Restart consumer (fresh offset)
3. ✅ Verify empty: Check dashboard shows 0 nodes
4. ✅ Run generator with known parameters
5. ✅ Verify results in dashboard

### For Demos
1. ✅ Full clean: `make clean-all` (if you add to Makefile)
2. ✅ Generate controlled data (small dataset first)
3. ✅ Verify visualization looks good
4. ✅ Generate full dataset for demo

### For Development
- Use `make neo4j-clear` frequently
- Keep infrastructure running
- Only do full reset when needed

## Quick Reference

| Command | What It Clears | When to Use |
|---------|---------------|-------------|
| `make neo4j-clear` | Neo4j data only | Quick test reset |
| `make infra-restart` | Restarts services | Fix stuck services |
| `make infra-down && make infra-up` | Restarts but keeps volumes | Service issues |
| `docker-compose down -v` | Everything + volumes | Complete fresh start |
| Consumer offset reset | Kafka consumer position | Reprocess events |

---

**For a clean test, the quickest method is:**
```bash
make neo4j-clear
# Restart consumer
# Run generator
```
