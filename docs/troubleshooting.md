# Troubleshooting

Common issues and solutions for the Fraud Ring Simulation system.

## Infrastructure Issues

### Docker Services Not Starting

**Symptoms**: `make infra-up` fails or services are unhealthy

**Solutions**:
```bash
# Check Docker is running
docker ps

# Check logs for specific service
docker logs fraud-kafka
docker logs fraud-neo4j
docker logs fraud-zookeeper

# Restart all services
make infra-restart

# Clean restart (removes volumes)
make infra-down
docker system prune -a
make infra-up
```

### Port Already in Use

**Symptoms**: `Bind for 0.0.0.0:7474 failed: port is already allocated`

**Solutions**:
```bash
# Find process using port
lsof -ti:7474

# Kill process
lsof -ti:7474 | xargs kill -9

# Or change port in docker-compose.yml
```

## Kafka Issues

### Kafka Not Accepting Connections

**Symptoms**: `Connection refused` or `Broker not available`

**Solutions**:
```bash
# Check Kafka is running
docker ps | grep kafka

# Check Kafka logs
docker logs fraud-kafka

# Restart Kafka
docker restart fraud-kafka

# Verify connectivity
docker exec -it fraud-kafka kafka-broker-api-versions --bootstrap-server localhost:9092
```

### Topic Not Found

**Symptoms**: `Unknown topic or partition`

**Solutions**:
```bash
# List topics
make kafka-topics

# Create topic
make kafka-create-topics

# Or manually
docker exec -it fraud-kafka kafka-topics --create \
  --bootstrap-server localhost:9092 \
  --topic synthetic.events \
  --partitions 3 \
  --replication-factor 1
```

### Consumer Lag

**Symptoms**: Consumer is behind producer

**Solutions**:
```bash
# Check consumer lag
kafka-consumer-groups --bootstrap-server localhost:9092 \
  --group neo4j-consumer-group \
  --describe

# Solutions:
# 1. Increase batch size
python apps/client/main.py --batch-size 500

# 2. Run multiple consumers
python apps/client/main.py &
python apps/client/main.py &

# 3. Increase Kafka partitions
```

## Neo4j Issues

### Neo4j Connection Failed

**Symptoms**: `Unable to connect to Neo4j` or `Authentication failed`

**Solutions**:
```bash
# Check Neo4j is running
docker ps | grep neo4j

# Check Neo4j logs
docker logs fraud-neo4j

# Verify credentials (default: neo4j/fraudpassword)
cypher-shell -u neo4j -p fraudpassword

# Reset password
docker exec -it fraud-neo4j neo4j-admin set-initial-password fraudpassword
```

### Slow Queries

**Symptoms**: Neo4j writes are slow

**Solutions**:
```cypher
// Add indexes
CREATE INDEX client_id FOR (c:Client) ON (c.id);
CREATE INDEX driver_id FOR (d:Driver) ON (d.id);
CREATE INDEX ride_id FOR (r:Ride) ON (r.id);

// Check query performance
CALL dbms.listQueries() YIELD query, elapsedTimeMillis
WHERE elapsedTimeMillis > 1000
RETURN query, elapsedTimeMillis;

// Kill slow queries
CALL dbms.listQueries() YIELD queryId, query
WHERE query CONTAINS 'slow_operation'
CALL dbms.killQuery(queryId) YIELD queryId
RETURN queryId;
```

### Out of Memory

**Symptoms**: `OutOfMemoryError` or Neo4j crashes

**Solutions**:
```bash
# Increase Neo4j memory in docker-compose.yml
NEO4J_dbms_memory_heap_initial__size=2G
NEO4J_dbms_memory_heap_max__size=4G

# Restart Neo4j
make infra-restart
```

## Ollama Issues

### Ollama Not Running

**Symptoms**: `Connection refused` on port 11434

**Solutions**:
```bash
# Start Ollama service
ollama serve

# Check if running
curl http://localhost:11434/api/tags

# Test model
ollama run qwen2.5:0.5b "Hello"
```

### Model Not Found

**Symptoms**: `model "qwen2.5:0.5b" not found`

**Solutions**:
```bash
# List installed models
ollama list

# Pull model
ollama pull qwen2.5:0.5b

# Verify model works
ollama run qwen2.5:0.5b "Test prompt"
```

### LLM Responses Are Slow

**Symptoms**: Event generation is slow

**Solutions**:
```bash
# Use smaller model
python apps/driver/main.py --llm-model qwen2.5:0.5b

# Reduce event rate
python apps/driver/main.py --event-rate 1.0

# Check Ollama CPU/memory usage
top | grep ollama

# Disable LLM for testing (falls back to rules)
# LLM failures automatically fall back to rule-based selection
```

### LLM JSON Parsing Errors

**Symptoms**: `LLM selection failed: Expecting value`

**Solutions**:
- This is expected occasionally and handled gracefully
- System falls back to rule-based selection
- If frequent, consider using a different model
- Check Ollama logs for issues

## Application Issues

### Event Generator Not Producing

**Symptoms**: No events in Kafka

**Solutions**:
```bash
# Check if generator is running
ps aux | grep "apps/driver/main.py"

# Check generator logs
# Look for errors in console output

# Test Kafka connectivity
python -c "from kafka import KafkaProducer; KafkaProducer(bootstrap_servers='localhost:9092')"

# Verify Ollama is accessible
curl http://localhost:11434/api/tags
```

### Consumer Not Processing

**Symptoms**: Events in Kafka but not in Neo4j

**Solutions**:
```bash
# Check if consumer is running
ps aux | grep "apps/client/main.py"

# Check consumer logs
# Look for errors in console output

# Verify Kafka connectivity
python -c "from kafka import KafkaConsumer; KafkaConsumer('synthetic.events', bootstrap_servers='localhost:9092')"

# Verify Neo4j connectivity
cypher-shell -u neo4j -p fraudpassword "MATCH (n) RETURN count(n);"
```

### High Memory Usage

**Symptoms**: Python process using too much memory

**Solutions**:
```bash
# Reduce batch size
python apps/client/main.py --batch-size 50

# Reduce population size
python apps/driver/main.py --num-clients 20 --num-drivers 10

# Restart services
make infra-restart
```

## Testing Issues

### Tests Failing

**Symptoms**: `pytest` shows failures

**Solutions**:
```bash
# Run tests with verbose output
pytest -vv

# Run specific test
pytest tests/unit/test_fraud_brain.py::test_specific_function -vv

# Check if infrastructure is running (for integration tests)
make infra-status

# Clear Neo4j database
make neo4j-clear

# Reinstall dependencies
uv sync
```

### Integration Tests Timeout

**Symptoms**: Tests hang or timeout

**Solutions**:
```bash
# Ensure services are running
make infra-up

# Check service health
make infra-status

# Clear Neo4j database
make neo4j-clear

# Run with timeout
pytest tests/integration/ --timeout=30
```

## Performance Issues

### Low Event Generation Rate

**Symptoms**: Generating fewer events than target rate

**Solutions**:
- Use smaller LLM model
- Reduce number of fraud rings
- Increase event rate parameter
- Check Ollama performance

### High Latency

**Symptoms**: Slow end-to-end processing

**Solutions**:
- Increase consumer batch size
- Add more consumers
- Optimize Neo4j queries
- Add Neo4j indexes
- Reduce poll timeout

## Data Issues

### Duplicate Nodes

**Symptoms**: Multiple nodes with same ID

**Solutions**:
```cypher
// Check for duplicates
MATCH (n:Client)
WITH n.id as id, count(*) as count
WHERE count > 1
RETURN id, count;

// Fix: Use MERGE instead of CREATE
// Already implemented in transformations

// Clean up duplicates manually
MATCH (n:Client)
WITH n.id as id, collect(n) as nodes
WHERE size(nodes) > 1
FOREACH (node IN tail(nodes) | DETACH DELETE node);
```

### Missing Relationships

**Symptoms**: Nodes exist but relationships are missing

**Solutions**:
```cypher
// Check for orphaned rides
MATCH (r:Ride)
WHERE NOT (r)<-[:REQUESTED]-() OR NOT (r)<-[:ACCEPTED]-()
RETURN count(r);

// Check event ordering
// Ensure DRIVER_ACCEPT_REQUEST comes after CLIENT_BOOK_RIDE
```

## Debugging Tips

### Enable Debug Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Monitor Kafka Messages
```bash
# Watch events in real-time
make kafka-consume

# Count messages
kafka-console-consumer --bootstrap-server localhost:9092 \
  --topic synthetic.events --from-beginning | wc -l
```

### Monitor Neo4j Queries
```cypher
// Show running queries
CALL dbms.listQueries();

// Show query plan
EXPLAIN MATCH (c:Client)-[:REQUESTED]->(r:Ride) RETURN c, r;

// Profile query
PROFILE MATCH (c:Client)-[:REQUESTED]->(r:Ride) RETURN c, r;
```

### Check Resource Usage
```bash
# Docker stats
docker stats

# System resources
top
htop

# Disk usage
df -h
du -sh /var/lib/docker
```

## Getting Help

### Logs to Check
1. **Docker logs**: `docker logs <container_name>`
2. **Application logs**: Console output
3. **Kafka logs**: `docker logs fraud-kafka`
4. **Neo4j logs**: `docker logs fraud-neo4j`

### Information to Provide
When asking for help, include:
- Error messages (full stack trace)
- Relevant logs
- Steps to reproduce
- System information (OS, Docker version)
- Configuration (command-line args, env vars)

### Useful Commands
```bash
# System info
uname -a
docker --version
python --version

# Service status
make infra-status
docker ps -a

# Check connectivity
curl http://localhost:11434/api/tags  # Ollama
curl http://localhost:7474  # Neo4j Browser
telnet localhost 9092  # Kafka
```

## Common Error Messages

### "Connection refused"
- Service not running
- Wrong host/port
- Firewall blocking connection

### "Authentication failed"
- Wrong username/password
- Credentials not set
- Service not initialized

### "Topic does not exist"
- Topic not created
- Wrong topic name
- Kafka not initialized

### "Out of memory"
- Increase heap size
- Reduce batch size
- Restart services

### "Timeout"
- Service overloaded
- Network issues
- Increase timeout value

## Prevention

### Best Practices
1. Always check service health before running apps
2. Monitor resource usage regularly
3. Use appropriate batch sizes
4. Add indexes to Neo4j
5. Handle errors gracefully
6. Log everything
7. Test with small datasets first

### Monitoring
- Set up alerts for errors
- Track key metrics (lag, throughput, latency)
- Monitor resource usage
- Regular health checks

## Next Steps
- [Testing Guide](testing.md) - Test your setup
- [API Reference](api-reference.md) - Code documentation
