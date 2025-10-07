# Testing Guide

This document covers the testing strategy, test suite organization, and how to run tests.

## Testing Philosophy

This project follows **Test-Driven Development (TDD)**:

1. **Red**: Write a failing test
2. **Green**: Write minimal code to pass
3. **Refactor**: Improve code quality

## Test Organization

```
tests/
├── unit/                          # Unit tests (fast, isolated)
│   ├── test_contracts.py         # Pydantic models
│   ├── test_fraud_brain.py       # LLM fraud logic
│   ├── test_kafka_io.py          # Kafka serialization
│   ├── test_neo4j_transformations.py  # Event→Cypher
│   └── test_fraud_detection.py   # Detection algorithms
├── integration/                   # Integration tests (slower, external deps)
│   ├── test_neo4j_integration.py # Neo4j writer
│   └── test_kafka_flow.py        # End-to-end Kafka flow
└── fixtures/                      # Test data
    ├── sample_events.json
    └── sample_graph.cypher
```

## Running Tests

### All Tests
```bash
make test
```

### Unit Tests Only
```bash
make test-unit
# Or
pytest tests/unit/ -v
```

### Integration Tests Only
```bash
make test-integration
# Or
pytest tests/integration/ -v
```

### With Coverage
```bash
make test-cov
# Or
pytest --cov=libs --cov=apps --cov-report=html
```

### Specific Test File
```bash
pytest tests/unit/test_fraud_brain.py -v
```

### Specific Test Function
```bash
pytest tests/unit/test_fraud_brain.py::TestOllamaFraudBrain::test_select_driver_prefers_ring_members -v
```

## Test Coverage

### Current Coverage
- **Overall**: 90%+
- **Core Contracts**: 100%
- **Fraud Brain**: 95%
- **Kafka I/O**: 90%
- **Neo4j Transformations**: 95%
- **Fraud Detection**: 90%

### View Coverage Report
```bash
# Generate HTML report
pytest --cov=libs --cov=apps --cov-report=html

# Open in browser
open htmlcov/index.html
```

## Unit Tests

### Test Contracts (`test_contracts.py`)

Tests for Pydantic data models.

```python
def test_client_normal():
    """Test creating a normal client."""
    client = Client(
        id="client_001",
        name="Alice",
        device_id="device_abc",
        is_fraudster=False
    )
    assert client.id == "client_001"
    assert client.ring_id is None
    assert client.fraud_brain is None

def test_fraud_ring_validation():
    """Test fraud ring must have exactly 5 clients and 5 drivers."""
    with pytest.raises(ValidationError):
        FraudRing(
            ring_id="ring_1",
            client_ids=["c1", "c2"],  # Only 2 clients
            driver_ids=["d1", "d2", "d3", "d4", "d5"]
        )
```

### Test Fraud Brain (`test_fraud_brain.py`)

Tests for LLM-powered fraud logic.

```python
def test_select_driver_prefers_ring_members():
    """Fraud brain should prefer ring members over non-ring drivers."""
    fraud_brain = OllamaFraudBrain(
        client_id="client_001",
        ring_members=["driver_001", "driver_002"],
        model="qwen2.5:0.5b"
    )
    
    available_drivers = ["driver_001", "driver_003", "driver_004"]
    selected = fraud_brain.select_driver(available_drivers)
    
    assert selected == "driver_001"  # Should pick ring member

def test_fraud_brain_memory():
    """Fraud brain should remember past interactions."""
    fraud_brain = OllamaFraudBrain(...)
    
    # First selection
    fraud_brain.select_driver(["driver_001", "driver_002"])
    
    # Check memory
    assert "driver_001" in fraud_brain.memory or "driver_002" in fraud_brain.memory
```

### Test Kafka I/O (`test_kafka_io.py`)

Tests for Kafka producer/consumer.

```python
def test_producer_serialization():
    """Test event serialization to JSON."""
    producer = KafkaProducerWrapper(...)
    event = EventEnvelope(...)
    
    # Should serialize to JSON bytes
    serialized = producer.serialize(event)
    assert isinstance(serialized, bytes)
    
    # Should be valid JSON
    json.loads(serialized)

def test_consumer_deserialization():
    """Test event deserialization from JSON."""
    consumer = KafkaConsumerWrapper(...)
    json_bytes = b'{"event_id": "123", ...}'
    
    event = consumer.deserialize(json_bytes)
    assert isinstance(event, EventEnvelope)
    assert event.event_id == "123"
```

### Test Neo4j Transformations (`test_neo4j_transformations.py`)

Tests for event→Cypher conversion.

```python
def test_transform_book_ride_event():
    """Test transforming CLIENT_BOOK_RIDE to Cypher."""
    transformer = EventToGraphTransformer()
    event = EventEnvelope(
        event_type=EventType.CLIENT_BOOK_RIDE,
        payload={...}
    )
    
    queries = transformer.transform_event(event)
    
    # Should generate queries for Client, Ride, and REQUESTED relationship
    assert len(queries) >= 3
    assert any("MERGE (c:Client" in q.query for q in queries)
    assert any("MERGE (r:Ride" in q.query for q in queries)
    assert any("MERGE (c)-[:REQUESTED]->(r)" in q.query for q in queries)
```

### Test Fraud Detection (`test_fraud_detection.py`)

Tests for detection algorithms.

```python
def test_detect_dense_subgraph():
    """Test bipartite density analysis."""
    analyzer = BipartiteDensityAnalyzer(...)
    
    # Create test data: 5 clients × 5 drivers with 20 rides
    # Density = 20 / 25 = 0.8
    
    signals = analyzer.detect_dense_subgraphs(min_density=0.3)
    
    assert len(signals) > 0
    assert signals[0].signal_type == FraudSignalType.DENSE_SUBGRAPH
    assert signals[0].confidence >= 0.8

def test_no_false_positives():
    """Test that normal behavior is not flagged."""
    detector = FraudDetector(...)
    
    # Create test data: random clients/drivers with normal ratings
    
    fraud_rings = detector.detect_fraud_rings()
    
    # Should not detect any fraud
    assert len(fraud_rings) == 0
```

## Integration Tests

### Test Neo4j Integration (`test_neo4j_integration.py`)

Tests for Neo4j writer with real database.

```python
@pytest.fixture(scope="module")
def neo4j_driver():
    """Provides a Neo4j driver for tests."""
    driver = GraphDatabase.driver(NEO4J_URI, auth=(USER, PASSWORD))
    driver.verify_connectivity()
    yield driver
    driver.close()

@pytest.fixture(autouse=True)
def clear_neo4j_database(neo4j_driver):
    """Clears database before each test."""
    with neo4j_driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

def test_write_batch_queries(neo4j_driver):
    """Test writing multiple Cypher queries."""
    writer = Neo4jWriter(...)
    queries = [
        CypherQuery(query="CREATE (n:TestNode {id: 'a'})", parameters={}),
        CypherQuery(query="CREATE (n:TestNode {id: 'b'})", parameters={})
    ]
    
    writer.write_batch(queries)
    
    # Verify nodes were created
    with neo4j_driver.session() as session:
        result = session.run("MATCH (n:TestNode) RETURN count(n) as count")
        assert result.single()["count"] == 2
```

## Test Fixtures

### Sample Events
```python
@pytest.fixture
def sample_book_ride_event():
    """Sample CLIENT_BOOK_RIDE event."""
    return EventEnvelope(
        event_id="evt_001",
        event_type=EventType.CLIENT_BOOK_RIDE,
        timestamp=datetime.now(),
        scenario=ScenarioType.NORMAL,
        payload={
            "client_id": "client_001",
            "ride_id": "ride_001",
            "start_position": {"lat": 37.7749, "lon": -122.4194},
            "end_position": {"lat": 37.8044, "lon": -122.2712}
        }
    )
```

### Sample Fraud Ring
```python
@pytest.fixture
def sample_fraud_ring():
    """Sample fraud ring with 5 clients and 5 drivers."""
    return FraudRing(
        ring_id="ring_1",
        client_ids=[f"client_{i:03d}" for i in range(5)],
        driver_ids=[f"driver_{i:03d}" for i in range(5)]
    )
```

## Mocking

### Mock Ollama
```python
@pytest.fixture
def mock_ollama(monkeypatch):
    """Mock Ollama LLM responses."""
    def mock_chat(*args, **kwargs):
        return {
            "message": {
                "content": '{"selected_driver": "driver_001", "reasoning": "Test"}'
            }
        }
    
    monkeypatch.setattr("ollama.chat", mock_chat)
```

### Mock Kafka
```python
@pytest.fixture
def mock_kafka_producer(monkeypatch):
    """Mock Kafka producer."""
    class MockProducer:
        def send(self, topic, value):
            pass
        def flush(self):
            pass
    
    monkeypatch.setattr("kafka.KafkaProducer", MockProducer)
```

## Continuous Integration

### GitHub Actions
```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      neo4j:
        image: neo4j:latest
        env:
          NEO4J_AUTH: neo4j/fraudpassword
        ports:
          - 7687:7687
    
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install uv
          uv sync
      
      - name: Run tests
        run: |
          uv run pytest --cov=libs --cov=apps --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Best Practices

1. **Test One Thing**: Each test should verify one behavior
2. **Use Descriptive Names**: `test_fraud_brain_selects_ring_member_when_available`
3. **Arrange-Act-Assert**: Clear test structure
4. **Use Fixtures**: Share setup code
5. **Mock External Services**: Keep tests fast and reliable
6. **Test Edge Cases**: Empty inputs, invalid data, errors
7. **Parametrize**: Test multiple inputs with `@pytest.mark.parametrize`
8. **Clean Up**: Use fixtures for setup/teardown

## Debugging Tests

### Run with Verbose Output
```bash
pytest -vv
```

### Show Print Statements
```bash
pytest -s
```

### Stop on First Failure
```bash
pytest -x
```

### Run Last Failed Tests
```bash
pytest --lf
```

### Debug with pdb
```python
def test_something():
    import pdb; pdb.set_trace()
    # Test code
```

## Performance Testing

### Benchmark Event Generation
```python
def test_event_generation_performance():
    """Test event generation speed."""
    generator = RideEventGenerator(...)
    
    start = time.time()
    for _ in range(1000):
        generator.generate_ride_request(client)
    elapsed = time.time() - start
    
    events_per_sec = 1000 / elapsed
    assert events_per_sec >= 10  # Should generate at least 10/sec
```

### Benchmark Neo4j Writes
```python
def test_neo4j_write_performance():
    """Test Neo4j batch write speed."""
    writer = Neo4jWriter(...)
    queries = [create_test_query() for _ in range(1000)]
    
    start = time.time()
    writer.write_batch(queries)
    elapsed = time.time() - start
    
    writes_per_sec = 1000 / elapsed
    assert writes_per_sec >= 100  # Should write at least 100/sec
```

## Next Steps

- [API Reference](api-reference.md) - Code documentation
- [Troubleshooting](troubleshooting.md) - Common issues
- Contributing guide (planned)
