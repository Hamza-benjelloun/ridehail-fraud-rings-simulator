# Fraud Detection

The fraud detection system uses multiple algorithms to identify suspicious patterns in the ride-hailing graph.

## Overview

Fraud detection is implemented in `libs/utils/fraud_detection.py` with four main components:

1. **BipartiteDensityAnalyzer**: Detects dense client-driver subgraphs
2. **RatingAnomalyDetector**: Identifies suspicious rating patterns
3. **TemporalClusterAnalyzer**: Finds coordinated timing patterns
4. **FraudDetector**: Composite detector that combines all signals

## Detection Algorithms

### 1. Bipartite Density Analysis

**Goal**: Find densely connected client-driver subgraphs (potential fraud rings).

**Algorithm**:
```python
density = (number_of_rides) / (num_clients × num_drivers)
```

A fraud ring of 5 clients × 5 drivers with 20 rides has:
```
density = 20 / (5 × 5) = 0.8 (80% density)
```

**Implementation**:
```python
class BipartiteDensityAnalyzer:
    def detect_dense_subgraphs(
        self,
        min_clients: int = 3,
        min_drivers: int = 3,
        min_density: float = 0.3
    ) -> List[FraudSignal]
```

**Cypher Query**:
```cypher
MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
WHERE c.ring_id IS NOT NULL AND d.ring_id IS NOT NULL
WITH c.ring_id as ring_id, 
     collect(DISTINCT c.id) as clients,
     collect(DISTINCT d.id) as drivers,
     count(ride) as num_rides
WHERE size(clients) >= 3 AND size(drivers) >= 3
RETURN ring_id, clients, drivers, num_rides
```

**Detection Logic**:
- Calculate density for each ring
- Flag rings with density > threshold (default: 0.3)
- Higher density = higher confidence

**Example**:
```python
# Ring 1: 5 clients, 5 drivers, 20 rides
# Density: 20 / 25 = 0.8
FraudSignal(
    signal_type=FraudSignalType.DENSE_SUBGRAPH,
    confidence=0.8,
    details={
        "ring_id": "ring_1",
        "num_clients": 5,
        "num_drivers": 5,
        "num_rides": 20,
        "density": 0.8
    }
)
```

### 2. Rating Anomaly Detection

**Goal**: Identify suspiciously high or uniform ratings.

**Metrics**:
1. **High Average Rating**: Mean rating > 4.7
2. **Low Variance**: Ratings are too uniform (std < 0.3)
3. **Client Bias**: Client gives high ratings to specific drivers

**Implementation**:
```python
class RatingAnomalyDetector:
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
    
    def detect_client_rating_bias(
        self,
        min_avg_rating: float = 4.5,
        min_count: int = 3
    ) -> List[FraudSignal]
```

**Cypher Queries**:

#### High Ratings
```cypher
MATCH (c:Client)-[r:RATED]->(d:Driver)
WHERE r.is_fraud_rating = true
WITH c, d, avg(r.score) as avg_rating, count(r) as rating_count
WHERE avg_rating >= 4.7 AND rating_count >= 3
RETURN c.id, d.id, c.ring_id, d.ring_id, avg_rating, rating_count
```

#### Low Variance
```cypher
MATCH (c:Client)-[r:RATED]->(d:Driver)
WITH c, d, stdev(r.score) as rating_std, count(r) as rating_count
WHERE rating_std < 0.3 AND rating_count >= 5
RETURN c.id, d.id, rating_std, rating_count
```

#### Client Bias
```cypher
MATCH (c:Client)-[r:RATED]->(d:Driver)
WITH c, d, avg(r.score) as avg_rating, count(r) as rating_count
WHERE avg_rating >= 4.5 AND rating_count >= 3
RETURN c.id, d.id, avg_rating, rating_count
```

**Example**:
```python
# Client always rates specific drivers 5.0
FraudSignal(
    signal_type=FraudSignalType.HIGH_RATING_CLUSTER,
    confidence=0.9,
    details={
        "client_id": "client_001",
        "driver_id": "driver_001",
        "avg_rating": 5.0,
        "rating_count": 10,
        "ring_id": "ring_1"
    }
)
```

### 3. Temporal Clustering Analysis

**Goal**: Detect coordinated activity patterns over time.

**Metrics**:
1. **Burst Detection**: Many rides in short time window
2. **Temporal Density**: Rides concentrated in specific periods

**Implementation**:
```python
class TemporalClusterAnalyzer:
    def detect_temporal_clusters(
        self,
        time_window_hours: int = 24,
        min_rides: int = 5
    ) -> List[FraudSignal]
```

**Cypher Query**:
```cypher
MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
WHERE c.ring_id IS NOT NULL AND d.ring_id IS NOT NULL
WITH c.ring_id as ring_id,
     ride.timestamp as timestamp,
     count(ride) as num_rides
WHERE num_rides >= 5
RETURN ring_id, collect(timestamp) as timestamps, num_rides
```

**Detection Logic**:
- Group rides by time windows (e.g., 24 hours)
- Calculate ride density per window
- Flag windows with > threshold rides

**Example**:
```python
# Ring 1: 15 rides in 2-hour window
FraudSignal(
    signal_type=FraudSignalType.TEMPORAL_CLUSTERING,
    confidence=0.75,
    details={
        "ring_id": "ring_1",
        "time_window": "2025-10-04 10:00-12:00",
        "num_rides": 15,
        "temporal_density": 7.5  # rides per hour
    }
)
```

### 4. Composite Fraud Detector

**Goal**: Combine multiple signals into a single confidence score.

**Implementation**:
```python
class FraudDetector:
    def __init__(self, neo4j_uri: str, user: str, password: str):
        self.density_analyzer = BipartiteDensityAnalyzer(...)
        self.rating_detector = RatingAnomalyDetector(...)
        self.temporal_analyzer = TemporalClusterAnalyzer(...)
    
    def detect_fraud_rings(self) -> List[Dict[str, Any]]:
        # Run all analyzers
        signals = []
        signals.extend(self.density_analyzer.detect_dense_subgraphs())
        signals.extend(self.rating_detector.detect_high_ratings())
        signals.extend(self.temporal_analyzer.detect_temporal_clusters())
        
        # Group by ring_id
        # Calculate composite confidence
        # Return ranked results
```

**Confidence Scoring**:
```python
# Weighted average of all signals
confidence = (
    0.4 * density_score +
    0.3 * rating_score +
    0.3 * temporal_score
)
```

**Example Output**:
```python
[
    {
        "ring_id": "ring_1",
        "confidence": 0.85,
        "signals": [
            {"type": "DENSE_SUBGRAPH", "confidence": 0.8},
            {"type": "HIGH_RATING_CLUSTER", "confidence": 0.9},
            {"type": "TEMPORAL_CLUSTERING", "confidence": 0.75}
        ],
        "num_clients": 5,
        "num_drivers": 5,
        "num_rides": 20
    },
    {
        "ring_id": "ring_2",
        "confidence": 0.72,
        "signals": [
            {"type": "DENSE_SUBGRAPH", "confidence": 0.7},
            {"type": "HIGH_RATING_CLUSTER", "confidence": 0.85}
        ],
        "num_clients": 5,
        "num_drivers": 5,
        "num_rides": 18
    }
]
```

## Usage

### Basic Detection
```python
from libs.utils.fraud_detection import FraudDetector

# Initialize detector
detector = FraudDetector(
    neo4j_uri="bolt://localhost:7687",
    user="neo4j",
    password="fraudpassword"
)

# Run detection
fraud_rings = detector.detect_fraud_rings()

# Print results
for ring in fraud_rings:
    print(f"Ring {ring['ring_id']}: {ring['confidence']:.2f} confidence")
    for signal in ring['signals']:
        print(f"  - {signal['type']}: {signal['confidence']:.2f}")
```

### Individual Analyzers
```python
from libs.utils.fraud_detection import BipartiteDensityAnalyzer

# Run only density analysis
analyzer = BipartiteDensityAnalyzer(
    neo4j_uri="bolt://localhost:7687",
    user="neo4j",
    password="fraudpassword"
)

signals = analyzer.detect_dense_subgraphs(
    min_clients=3,
    min_drivers=3,
    min_density=0.3
)

for signal in signals:
    print(f"Found dense subgraph: {signal.details}")
```

### Custom Thresholds
```python
# Adjust detection sensitivity
detector = FraudDetector(...)

# More sensitive (more false positives)
fraud_rings = detector.detect_fraud_rings(
    min_density=0.2,          # Lower density threshold
    min_rating=4.5,           # Lower rating threshold
    min_temporal_rides=3      # Fewer rides needed
)

# Less sensitive (fewer false positives)
fraud_rings = detector.detect_fraud_rings(
    min_density=0.5,          # Higher density threshold
    min_rating=4.8,           # Higher rating threshold
    min_temporal_rides=10     # More rides needed
)
```

## Evaluation Metrics

### Confusion Matrix
```python
# Known fraud rings (ground truth)
known_rings = {"ring_1", "ring_2", "ring_3"}

# Detected rings
detected_rings = {ring["ring_id"] for ring in fraud_rings if ring["confidence"] > 0.7}

# Calculate metrics
true_positives = len(known_rings & detected_rings)
false_positives = len(detected_rings - known_rings)
false_negatives = len(known_rings - detected_rings)

precision = true_positives / (true_positives + false_positives)
recall = true_positives / (true_positives + false_negatives)
f1_score = 2 * (precision * recall) / (precision + recall)
```

### ROC Curve
```python
import matplotlib.pyplot as plt

# Vary confidence threshold
thresholds = [0.5, 0.6, 0.7, 0.8, 0.9]
tpr_values = []  # True positive rate
fpr_values = []  # False positive rate

for threshold in thresholds:
    detected = {r["ring_id"] for r in fraud_rings if r["confidence"] > threshold}
    tp = len(known_rings & detected)
    fp = len(detected - known_rings)
    fn = len(known_rings - detected)
    tn = total_rings - tp - fp - fn
    
    tpr = tp / (tp + fn)
    fpr = fp / (fp + tn)
    
    tpr_values.append(tpr)
    fpr_values.append(fpr)

# Plot ROC curve
plt.plot(fpr_values, tpr_values)
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curve - Fraud Detection")
plt.show()
```

## Advanced Techniques

### Graph Neural Networks (GNNs)

For more sophisticated detection, consider using GNNs:

```python
import torch
from torch_geometric.nn import GCNConv

class FraudGNN(torch.nn.Module):
    def __init__(self, num_features, hidden_dim):
        super().__init__()
        self.conv1 = GCNConv(num_features, hidden_dim)
        self.conv2 = GCNConv(hidden_dim, 2)  # Binary classification
    
    def forward(self, x, edge_index):
        x = self.conv1(x, edge_index).relu()
        x = self.conv2(x, edge_index)
        return x
```

### Ensemble Methods

Combine multiple models for better accuracy:

```python
class EnsembleFraudDetector:
    def __init__(self):
        self.detectors = [
            BipartiteDensityAnalyzer(...),
            RatingAnomalyDetector(...),
            TemporalClusterAnalyzer(...),
            GNNFraudDetector(...)  # Add GNN
        ]
    
    def detect(self):
        all_signals = []
        for detector in self.detectors:
            all_signals.extend(detector.detect())
        
        # Voting or weighted average
        return self.aggregate_signals(all_signals)
```

### Online Learning

Update detection models in real-time:

```python
class OnlineFraudDetector:
    def __init__(self):
        self.model = ...
        self.feedback_buffer = []
    
    def detect(self, data):
        predictions = self.model.predict(data)
        return predictions
    
    def update(self, feedback):
        # User confirms/rejects detection
        self.feedback_buffer.append(feedback)
        
        if len(self.feedback_buffer) >= batch_size:
            # Retrain model
            self.model.fit(self.feedback_buffer)
            self.feedback_buffer.clear()
```

## Visualization

### Neo4j Browser Queries

#### Visualize Fraud Ring
```cypher
MATCH (c:Client)-[req:REQUESTED]->(ride:Ride)<-[acc:ACCEPTED]-(d:Driver)
WHERE c.ring_id = 'ring_1' AND d.ring_id = 'ring_1'
OPTIONAL MATCH (c)-[rat:RATED]->(d)
RETURN c, req, ride, acc, d, rat
LIMIT 100
```

#### Highlight High Ratings
```cypher
MATCH (c:Client)-[r:RATED]->(d:Driver)
WHERE r.is_fraud_rating = true AND r.score >= 4.8
RETURN c, r, d
```

#### Show Temporal Patterns
```cypher
MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
WHERE c.ring_id IS NOT NULL
WITH c.ring_id as ring_id, 
     ride.timestamp as timestamp,
     count(ride) as num_rides
RETURN ring_id, 
       datetime(timestamp).year as year,
       datetime(timestamp).month as month,
       datetime(timestamp).day as day,
       datetime(timestamp).hour as hour,
       num_rides
ORDER BY timestamp
```

### Python Visualization

```python
import networkx as nx
import matplotlib.pyplot as plt

# Build graph
G = nx.Graph()
for ride in rides:
    G.add_edge(ride["client_id"], ride["driver_id"])

# Color fraud ring nodes
colors = []
for node in G.nodes():
    if node in fraud_ring_members:
        colors.append('red')
    else:
        colors.append('blue')

# Draw
nx.draw(G, node_color=colors, with_labels=True)
plt.show()
```

## Testing

### Unit Tests
```bash
pytest tests/unit/test_fraud_detection.py -v
```

### Integration Tests
```bash
# Requires running Neo4j
pytest tests/integration/test_fraud_detection_integration.py -v
```

### Benchmark Tests
```python
import time

# Test detection speed
start = time.time()
fraud_rings = detector.detect_fraud_rings()
elapsed = time.time() - start

print(f"Detected {len(fraud_rings)} rings in {elapsed:.2f}s")
```

## Best Practices

1. **Tune Thresholds**: Adjust based on your false positive tolerance
2. **Combine Signals**: Use multiple algorithms for robustness
3. **Monitor Performance**: Track precision, recall, F1 score
4. **Validate Results**: Manually review high-confidence detections
5. **Update Models**: Retrain as fraud patterns evolve
6. **Explain Decisions**: Provide reasoning for each detection

## Next Steps

- Dashboard - Visualize detections (planned)
- [API Reference](api-reference.md) - Code documentation
- [Testing](testing.md) - Test your changes
