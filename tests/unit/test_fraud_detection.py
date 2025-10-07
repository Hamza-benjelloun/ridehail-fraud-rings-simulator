"""Unit tests for fraud ring detection algorithms.

Tests verify:
1. Bipartite graph density analysis
2. Community detection algorithms
3. Rating anomaly detection
4. Temporal clustering analysis
5. Known fraud pattern recognition
"""
import pytest
from typing import List, Set, Tuple
from datetime import datetime, timedelta

from libs.utils.fraud_detection import (
    FraudDetector,
    BipartiteDensityAnalyzer,
    RatingAnomalyDetector,
    TemporalClusterAnalyzer,
    FraudSignal,
    FraudSignalType,
    GraphData,
    RatingData,
    TemporalData
)


class TestBipartiteDensityAnalyzer:
    """Test bipartite graph density analysis for fraud detection."""
    
    def test_analyzer_initialization(self):
        """Analyzer should initialize with threshold."""
        analyzer = BipartiteDensityAnalyzer(density_threshold=0.7)
        assert analyzer.density_threshold == 0.7
    
    def test_detect_dense_bipartite_subgraph(self):
        """Should detect dense bipartite subgraph (fraud ring)."""
        # Create a 5x5 fraud ring (25 actors, high density)
        clients = [f"c_{i}" for i in range(5)]
        drivers = [f"dr_{i}" for i in range(5)]
        
        # All clients ride with all drivers (perfect density = 1.0)
        rides = []
        for client in clients:
            for driver in drivers:
                rides.append((client, driver))
        
        graph_data = GraphData(
            clients=clients,
            drivers=drivers,
            rides=rides
        )
        
        analyzer = BipartiteDensityAnalyzer(density_threshold=0.7)
        signals = analyzer.analyze(graph_data)
        
        # Should detect fraud ring
        assert len(signals) > 0
        signal = signals[0]
        assert signal.signal_type == FraudSignalType.DENSE_BIPARTITE_SUBGRAPH
        assert signal.confidence >= 0.7
        assert len(signal.involved_clients) == 5
        assert len(signal.involved_drivers) == 5
    
    def test_no_detection_for_sparse_graph(self):
        """Should not detect fraud in sparse graph."""
        # Create sparse connections (normal behavior)
        clients = [f"c_{i}" for i in range(10)]
        drivers = [f"dr_{i}" for i in range(10)]
        
        # Each client rides with only 1-2 drivers (low density)
        rides = [
            ("c_0", "dr_0"),
            ("c_1", "dr_1"),
            ("c_2", "dr_2"),
            # ... sparse connections
        ]
        
        graph_data = GraphData(
            clients=clients,
            drivers=drivers,
            rides=rides
        )
        
        analyzer = BipartiteDensityAnalyzer(density_threshold=0.7)
        signals = analyzer.analyze(graph_data)
        
        # Should not detect fraud (density too low)
        assert len(signals) == 0
    
    def test_calculate_subgraph_density(self):
        """Should correctly calculate bipartite subgraph density."""
        analyzer = BipartiteDensityAnalyzer()
        
        # 3 clients × 3 drivers = 9 possible edges
        # If 6 edges exist, density = 6/9 = 0.667
        clients = ["c_1", "c_2", "c_3"]
        drivers = ["dr_1", "dr_2", "dr_3"]
        edges = [
            ("c_1", "dr_1"),
            ("c_1", "dr_2"),
            ("c_2", "dr_1"),
            ("c_2", "dr_3"),
            ("c_3", "dr_2"),
            ("c_3", "dr_3"),
        ]
        
        density = analyzer.calculate_density(clients, drivers, edges)
        
        assert density == pytest.approx(0.667, abs=0.01)
    
    def test_detect_multiple_fraud_rings(self):
        """Should detect multiple independent fraud rings."""
        # Ring 1: c_0-4 with dr_0-4
        ring1_clients = [f"c_{i}" for i in range(5)]
        ring1_drivers = [f"dr_{i}" for i in range(5)]
        ring1_rides = [(c, d) for c in ring1_clients for d in ring1_drivers]
        
        # Ring 2: c_10-14 with dr_10-14
        ring2_clients = [f"c_{i}" for i in range(10, 15)]
        ring2_drivers = [f"dr_{i}" for i in range(10, 15)]
        ring2_rides = [(c, d) for c in ring2_clients for d in ring2_drivers]
        
        # Normal users
        normal_rides = [("c_100", "dr_100"), ("c_101", "dr_101")]
        
        graph_data = GraphData(
            clients=ring1_clients + ring2_clients + ["c_100", "c_101"],
            drivers=ring1_drivers + ring2_drivers + ["dr_100", "dr_101"],
            rides=ring1_rides + ring2_rides + normal_rides
        )
        
        analyzer = BipartiteDensityAnalyzer(density_threshold=0.7)
        signals = analyzer.analyze(graph_data)
        
        # Should detect both rings
        assert len(signals) >= 2


class TestRatingAnomalyDetector:
    """Test rating anomaly detection for fraud patterns."""
    
    def test_detector_initialization(self):
        """Detector should initialize with thresholds."""
        detector = RatingAnomalyDetector(
            high_rating_threshold=4.5,
            anomaly_threshold=2.0
        )
        assert detector.high_rating_threshold == 4.5
        assert detector.anomaly_threshold == 2.0
    
    def test_detect_suspiciously_high_ratings(self):
        """Should detect drivers with suspiciously high ratings from specific clients."""
        # Fraud driver gets all 5-star ratings from ring members
        ratings = [
            RatingData(client_id="c_1", driver_id="dr_fraud", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_2", driver_id="dr_fraud", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_3", driver_id="dr_fraud", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_4", driver_id="dr_fraud", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_5", driver_id="dr_fraud", score=5, timestamp=datetime.now()),
        ]
        
        # Normal driver gets varied ratings
        ratings.extend([
            RatingData(client_id="c_10", driver_id="dr_normal", score=3, timestamp=datetime.now()),
            RatingData(client_id="c_11", driver_id="dr_normal", score=4, timestamp=datetime.now()),
            RatingData(client_id="c_12", driver_id="dr_normal", score=2, timestamp=datetime.now()),
        ])
        
        detector = RatingAnomalyDetector(high_rating_threshold=4.5)
        signals = detector.analyze(ratings)
        
        # Should detect fraud driver
        assert len(signals) > 0
        fraud_signal = next((s for s in signals if "dr_fraud" in s.involved_drivers), None)
        assert fraud_signal is not None
        assert fraud_signal.signal_type == FraudSignalType.RATING_ANOMALY
    
    def test_detect_rating_variance_anomaly(self):
        """Should detect low variance in ratings (all same score)."""
        # Fraud pattern: All ratings are exactly 5 stars (variance = 0)
        fraud_ratings = [
            RatingData(client_id=f"c_{i}", driver_id="dr_fraud", score=5, timestamp=datetime.now())
            for i in range(10)
        ]
        
        # Normal pattern: Varied ratings (variance > 0)
        normal_ratings = [
            RatingData(client_id=f"c_{i}", driver_id="dr_normal", score=score, timestamp=datetime.now())
            for i, score in enumerate([5, 4, 5, 3, 4, 5, 2, 4, 5, 3])
        ]
        
        detector = RatingAnomalyDetector()
        signals = detector.analyze(fraud_ratings + normal_ratings)
        
        # Should detect low variance for fraud driver
        fraud_signals = [s for s in signals if "dr_fraud" in s.involved_drivers]
        assert len(fraud_signals) > 0
    
    def test_calculate_rating_statistics(self):
        """Should correctly calculate rating mean and variance."""
        detector = RatingAnomalyDetector()
        
        ratings = [
            RatingData(client_id="c_1", driver_id="dr_1", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_2", driver_id="dr_1", score=4, timestamp=datetime.now()),
            RatingData(client_id="c_3", driver_id="dr_1", score=5, timestamp=datetime.now()),
        ]
        
        mean, variance = detector.calculate_statistics(ratings)
        
        assert mean == pytest.approx(4.667, abs=0.01)
        assert variance > 0  # Should have some variance
    
    def test_detect_client_rating_bias(self):
        """Should detect clients who always give high ratings to specific drivers."""
        # Fraud client gives high ratings only to ring members
        ratings = [
            # High ratings to ring members
            RatingData(client_id="c_fraud", driver_id="dr_ring_1", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_fraud", driver_id="dr_ring_2", score=5, timestamp=datetime.now()),
            RatingData(client_id="c_fraud", driver_id="dr_ring_3", score=5, timestamp=datetime.now()),
            # Low ratings to others
            RatingData(client_id="c_fraud", driver_id="dr_normal_1", score=2, timestamp=datetime.now()),
            RatingData(client_id="c_fraud", driver_id="dr_normal_2", score=3, timestamp=datetime.now()),
        ]
        
        detector = RatingAnomalyDetector()
        signals = detector.analyze(ratings)
        
        # Should detect biased rating pattern
        assert len(signals) > 0


class TestTemporalClusterAnalyzer:
    """Test temporal clustering analysis for coordinated fraud."""
    
    def test_analyzer_initialization(self):
        """Analyzer should initialize with time window."""
        analyzer = TemporalClusterAnalyzer(time_window_minutes=60)
        assert analyzer.time_window_minutes == 60
    
    def test_detect_temporal_clustering(self):
        """Should detect rides clustered in time (coordinated fraud)."""
        base_time = datetime.now()
        
        # Fraud ring: All rides happen within 30 minutes
        fraud_rides = [
            TemporalData(
                client_id=f"c_{i}",
                driver_id=f"dr_{i}",
                timestamp=base_time + timedelta(minutes=i*5)
            )
            for i in range(5)
        ]
        
        # Normal rides: Spread over days
        normal_rides = [
            TemporalData(
                client_id=f"c_n_{i}",
                driver_id=f"dr_n_{i}",
                timestamp=base_time + timedelta(days=i)
            )
            for i in range(5)
        ]
        
        analyzer = TemporalClusterAnalyzer(time_window_minutes=60)
        signals = analyzer.analyze(fraud_rides + normal_rides)
        
        # Should detect temporal clustering
        assert len(signals) > 0
        signal = signals[0]
        assert signal.signal_type == FraudSignalType.TEMPORAL_CLUSTERING
    
    def test_calculate_temporal_density(self):
        """Should calculate density of events in time window."""
        analyzer = TemporalClusterAnalyzer(time_window_minutes=60)
        
        base_time = datetime.now()
        events = [
            TemporalData(
                client_id="c_1",
                driver_id="dr_1",
                timestamp=base_time + timedelta(minutes=i*10)
            )
            for i in range(6)  # 6 events in 60 minutes
        ]
        
        density = analyzer.calculate_temporal_density(events, time_window_minutes=60)
        
        # Should have high density (6 events in 60 min window)
        assert density >= 5
    
    def test_no_detection_for_sparse_temporal_pattern(self):
        """Should not detect fraud for normally distributed rides."""
        base_time = datetime.now()
        
        # Normal pattern: Rides spread over weeks
        normal_rides = [
            TemporalData(
                client_id=f"c_{i}",
                driver_id=f"dr_{i}",
                timestamp=base_time + timedelta(days=i*7)
            )
            for i in range(10)
        ]
        
        analyzer = TemporalClusterAnalyzer(time_window_minutes=60)
        signals = analyzer.analyze(normal_rides)
        
        # Should not detect clustering
        assert len(signals) == 0


class TestFraudDetector:
    """Test integrated fraud detector using multiple algorithms."""
    
    def test_detector_initialization(self):
        """Detector should initialize with all analyzers."""
        detector = FraudDetector()
        assert detector.bipartite_analyzer is not None
        assert detector.rating_detector is not None
        assert detector.temporal_analyzer is not None
    
    def test_detect_known_fraud_ring(self):
        """Should detect a known 5x5 fraud ring pattern."""
        # Create perfect fraud ring: 5 clients × 5 drivers
        clients = [f"c_fraud_{i}" for i in range(5)]
        drivers = [f"dr_fraud_{i}" for i in range(5)]
        
        base_time = datetime.now()
        
        # All clients ride with all drivers (dense bipartite)
        rides = [(c, d) for c in clients for d in drivers]
        
        # All ratings are 5 stars (anomaly)
        ratings = [
            RatingData(
                client_id=c,
                driver_id=d,
                score=5,
                timestamp=base_time + timedelta(minutes=i)
            )
            for i, (c, d) in enumerate(rides)
        ]
        
        # All rides happen within short time window (temporal clustering)
        temporal_data = [
            TemporalData(
                client_id=c,
                driver_id=d,
                timestamp=base_time + timedelta(minutes=i*2)
            )
            for i, (c, d) in enumerate(rides)
        ]
        
        graph_data = GraphData(clients=clients, drivers=drivers, rides=rides)
        
        detector = FraudDetector()
        signals = detector.detect(
            graph_data=graph_data,
            rating_data=ratings,
            temporal_data=temporal_data
        )
        
        # Should detect fraud with multiple signals
        assert len(signals) >= 2  # At least bipartite + rating anomaly
        
        # Check signal types
        signal_types = {s.signal_type for s in signals}
        assert FraudSignalType.DENSE_BIPARTITE_SUBGRAPH in signal_types
        assert FraudSignalType.RATING_ANOMALY in signal_types
    
    def test_no_false_positives_for_normal_behavior(self):
        """Should not detect fraud in normal ride patterns."""
        # Normal behavior: sparse connections, varied ratings, distributed time
        clients = [f"c_{i}" for i in range(20)]
        drivers = [f"dr_{i}" for i in range(20)]
        
        base_time = datetime.now()
        
        # Sparse rides (each client rides with 1-2 drivers)
        rides = [(f"c_{i}", f"dr_{i}") for i in range(20)]
        
        # Varied ratings
        ratings = [
            RatingData(
                client_id=f"c_{i}",
                driver_id=f"dr_{i}",
                score=[3, 4, 5, 2, 4][i % 5],
                timestamp=base_time + timedelta(days=i)
            )
            for i in range(20)
        ]
        
        # Distributed over time
        temporal_data = [
            TemporalData(
                client_id=f"c_{i}",
                driver_id=f"dr_{i}",
                timestamp=base_time + timedelta(days=i)
            )
            for i in range(20)
        ]
        
        graph_data = GraphData(clients=clients, drivers=drivers, rides=rides)
        
        detector = FraudDetector()
        signals = detector.detect(
            graph_data=graph_data,
            rating_data=ratings,
            temporal_data=temporal_data
        )
        
        # Should not detect fraud
        assert len(signals) == 0
    
    def test_confidence_scoring(self):
        """Signals should have confidence scores based on evidence strength."""
        # Strong fraud evidence
        clients = [f"c_{i}" for i in range(5)]
        drivers = [f"dr_{i}" for i in range(5)]
        rides = [(c, d) for c in clients for d in drivers]
        
        ratings = [
            RatingData(client_id=c, driver_id=d, score=5, timestamp=datetime.now())
            for c, d in rides
        ]
        
        graph_data = GraphData(clients=clients, drivers=drivers, rides=rides)
        
        detector = FraudDetector()
        signals = detector.detect(graph_data=graph_data, rating_data=ratings)
        
        # All signals should have confidence scores
        for signal in signals:
            assert 0.0 <= signal.confidence <= 1.0
            assert signal.confidence > 0.5  # Strong evidence


class TestFraudSignal:
    """Test fraud signal data structure."""
    
    def test_signal_creation(self):
        """Should create fraud signal with all required fields."""
        signal = FraudSignal(
            signal_type=FraudSignalType.DENSE_BIPARTITE_SUBGRAPH,
            confidence=0.95,
            involved_clients=["c_1", "c_2"],
            involved_drivers=["dr_1", "dr_2"],
            description="Dense bipartite subgraph detected",
            evidence={"density": 0.95, "size": 4}
        )
        
        assert signal.signal_type == FraudSignalType.DENSE_BIPARTITE_SUBGRAPH
        assert signal.confidence == 0.95
        assert len(signal.involved_clients) == 2
        assert len(signal.involved_drivers) == 2
        assert "density" in signal.evidence


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
