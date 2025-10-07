# API Reference

Complete API documentation for all modules and classes.

## Core Contracts

### `libs/contracts/events.py`

#### EventType
```python
class EventType(str, Enum):
    CLIENT_BOOK_RIDE = "CLIENT_BOOK_RIDE"
    DRIVER_ACCEPT_REQUEST = "DRIVER_ACCEPT_REQUEST"
    DRIVER_RATING = "DRIVER_RATING"
```

#### ScenarioType
```python
class ScenarioType(str, Enum):
    NORMAL = "NORMAL"
    FRAUD_RING = "FRAUD_RING"
```

#### EventEnvelope
```python
class EventEnvelope(BaseModel):
    event_id: str
    event_type: EventType
    timestamp: datetime
    scenario: ScenarioType
    payload: dict
```

### `libs/contracts/actors.py`

#### Client
```python
class Client(BaseModel):
    id: str
    name: str
    device_id: str
    is_fraudster: bool = False
    ring_id: Optional[str] = None
    fraud_brain: Optional[Any] = None
```

#### Driver
```python
class Driver(BaseModel):
    id: str
    name: str
    device_id: str
    is_fraudster: bool = False
    ring_id: Optional[str] = None
```

#### FraudRing
```python
class FraudRing(BaseModel):
    ring_id: str
    client_ids: List[str]  # Must have exactly 5
    driver_ids: List[str]  # Must have exactly 5
```

## Utilities

### `libs/utils/fraud_brain.py`

#### OllamaFraudBrain
```python
class OllamaFraudBrain:
    def __init__(
        self,
        client_id: str,
        ring_members: List[str],
        model: str = "qwen2.5:0.5b"
    )
    
    def select_driver(
        self,
        available_drivers: List[str]
    ) -> str
    
    def generate_rating(
        self,
        driver_id: str
    ) -> float
```

### `libs/utils/kafka_io.py`

#### KafkaProducerWrapper
```python
class KafkaProducerWrapper:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "synthetic.events"
    )
    
    def send_event(
        self,
        event: EventEnvelope
    ) -> None
```

#### KafkaConsumerWrapper
```python
class KafkaConsumerWrapper:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "synthetic.events",
        group_id: str = "default-group"
    )
    
    def poll_messages(
        self,
        timeout_ms: int = 1000,
        max_records: int = 100
    ) -> List[bytes]
    
    def commit_offsets(self) -> None
    
    def close(self) -> None
```

### `libs/utils/neo4j_transformations.py`

#### CypherQuery
```python
class CypherQuery(BaseModel):
    query: str
    parameters: Dict[str, Any]
```

#### EventToGraphTransformer
```python
class EventToGraphTransformer:
    def transform_event(
        self,
        event: EventEnvelope
    ) -> List[CypherQuery]
```

### `libs/utils/neo4j_writer.py`

#### Neo4jWriter
```python
class Neo4jWriter:
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "fraudpassword"
    )
    
    def write_batch(
        self,
        queries: List[CypherQuery]
    ) -> None
    
    def close(self) -> None
```

### `libs/utils/fraud_detection.py`

#### FraudSignalType
```python
class FraudSignalType(str, Enum):
    DENSE_SUBGRAPH = "DENSE_SUBGRAPH"
    HIGH_RATING_CLUSTER = "HIGH_RATING_CLUSTER"
    TEMPORAL_CLUSTERING = "TEMPORAL_CLUSTERING"
    LOW_RATING_VARIANCE = "LOW_RATING_VARIANCE"
```

#### FraudSignal
```python
class FraudSignal(BaseModel):
    signal_type: FraudSignalType
    confidence: float
    details: Dict[str, Any]
```

#### BipartiteDensityAnalyzer
```python
class BipartiteDensityAnalyzer:
    def __init__(
        self,
        neo4j_uri: str,
        user: str,
        password: str
    )
    
    def detect_dense_subgraphs(
        self,
        min_clients: int = 3,
        min_drivers: int = 3,
        min_density: float = 0.3
    ) -> List[FraudSignal]
```

#### RatingAnomalyDetector
```python
class RatingAnomalyDetector:
    def __init__(
        self,
        neo4j_uri: str,
        user: str,
        password: str
    )
    
    def detect_high_ratings(
        self,
        min_rating: float = 4.7,
        min_count: int = 3
    ) -> List[FraudSignal]
    
    def detect_rating_variance_anomaly(
        self,
        max_variance: float = 0.3,
        min_count: int = 5
    ) -> List[FraudSignal]
```

#### FraudDetector
```python
class FraudDetector:
    def __init__(
        self,
        neo4j_uri: str,
        user: str,
        password: str
    )
    
    def detect_fraud_rings(self) -> List[Dict[str, Any]]
```

## Applications

### `apps/driver/main.py`

#### RideEventGenerator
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
    
    def run(self) -> None
```

### `apps/client/main.py`

#### KafkaToNeo4jConsumer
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
    
    def run(self) -> None
```

## Type Hints

All functions use type hints for parameters and return values:

```python
def transform_event(self, event: EventEnvelope) -> List[CypherQuery]:
    """Transform an event into Cypher queries.
    
    Args:
        event: The event envelope to transform
        
    Returns:
        List of Cypher queries to execute
        
    Raises:
        ValueError: If event type is unknown
    """
```

## Error Handling

All functions handle errors gracefully:

```python
try:
    result = risky_operation()
except SpecificError as e:
    logger.error(f"Operation failed: {e}")
    raise
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    # Handle or re-raise
```

## Next Steps
- [Testing Guide](testing.md) - Test the APIs
- [Troubleshooting](troubleshooting.md) - Common issues
