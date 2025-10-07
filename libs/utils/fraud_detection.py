"""Fraud ring detection algorithms for Neo4j graph analysis.

Implements multiple detection strategies:
1. Bipartite graph density analysis
2. Rating anomaly detection
3. Temporal clustering analysis
"""
from typing import List, Set, Tuple, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import statistics


class FraudSignalType(Enum):
    """Types of fraud signals that can be detected."""
    DENSE_BIPARTITE_SUBGRAPH = "dense_bipartite_subgraph"
    RATING_ANOMALY = "rating_anomaly"
    TEMPORAL_CLUSTERING = "temporal_clustering"
    COMMUNITY_DETECTION = "community_detection"


@dataclass
class FraudSignal:
    """Represents a detected fraud signal."""
    signal_type: FraudSignalType
    confidence: float  # 0.0 to 1.0
    involved_clients: List[str]
    involved_drivers: List[str]
    description: str
    evidence: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class GraphData:
    """Graph data for bipartite analysis."""
    clients: List[str]
    drivers: List[str]
    rides: List[Tuple[str, str]]  # (client_id, driver_id) pairs


@dataclass
class RatingData:
    """Rating data for anomaly detection."""
    client_id: str
    driver_id: str
    score: int
    timestamp: datetime


@dataclass
class TemporalData:
    """Temporal data for clustering analysis."""
    client_id: str
    driver_id: str
    timestamp: datetime


class BipartiteDensityAnalyzer:
    """Analyze bipartite graph density to detect fraud rings."""
    
    def __init__(self, density_threshold: float = 0.7):
        """Initialize analyzer.
        
        Args:
            density_threshold: Minimum density to flag as suspicious (0.0-1.0)
        """
        self.density_threshold = density_threshold
    
    def analyze(self, graph_data: GraphData) -> List[FraudSignal]:
        """Analyze graph for dense bipartite subgraphs.
        
        Args:
            graph_data: Graph data with clients, drivers, and rides
            
        Returns:
            List of fraud signals for detected dense subgraphs
        """
        signals = []
        
        # Find connected components
        components = self._find_connected_components(graph_data)
        
        # Analyze each component for density
        for clients, drivers, edges in components:
            if len(clients) < 3 or len(drivers) < 3:
                continue  # Too small to be a ring
            
            density = self.calculate_density(clients, drivers, edges)
            
            if density >= self.density_threshold:
                # Detected dense subgraph
                signal = FraudSignal(
                    signal_type=FraudSignalType.DENSE_BIPARTITE_SUBGRAPH,
                    confidence=min(density, 1.0),
                    involved_clients=clients,
                    involved_drivers=drivers,
                    description=f"Dense bipartite subgraph detected: {len(clients)} clients × {len(drivers)} drivers with density {density:.2f}",
                    evidence={
                        "density": density,
                        "num_clients": len(clients),
                        "num_drivers": len(drivers),
                        "num_edges": len(edges)
                    }
                )
                signals.append(signal)
        
        return signals
    
    def calculate_density(
        self,
        clients: List[str],
        drivers: List[str],
        edges: List[Tuple[str, str]]
    ) -> float:
        """Calculate density of bipartite subgraph.
        
        Density = actual_edges / possible_edges
        For bipartite graph: possible_edges = |clients| × |drivers|
        
        Args:
            clients: List of client IDs
            drivers: List of driver IDs
            edges: List of (client, driver) edges
            
        Returns:
            Density value between 0.0 and 1.0
        """
        if not clients or not drivers:
            return 0.0
        
        possible_edges = len(clients) * len(drivers)
        actual_edges = len(edges)
        
        return actual_edges / possible_edges
    
    def _find_connected_components(
        self,
        graph_data: GraphData
    ) -> List[Tuple[List[str], List[str], List[Tuple[str, str]]]]:
        """Find connected components in bipartite graph.
        
        Returns:
            List of (clients, drivers, edges) for each component
        """
        # Build adjacency lists
        client_neighbors: Dict[str, Set[str]] = {c: set() for c in graph_data.clients}
        driver_neighbors: Dict[str, Set[str]] = {d: set() for d in graph_data.drivers}
        
        for client, driver in graph_data.rides:
            if client in client_neighbors:
                client_neighbors[client].add(driver)
            if driver in driver_neighbors:
                driver_neighbors[driver].add(client)
        
        # Find components using BFS
        visited_clients = set()
        visited_drivers = set()
        components = []
        
        for start_client in graph_data.clients:
            if start_client in visited_clients:
                continue
            
            # BFS to find component
            component_clients = []
            component_drivers = []
            component_edges = []
            
            queue = [("client", start_client)]
            visited_clients.add(start_client)
            
            while queue:
                node_type, node_id = queue.pop(0)
                
                if node_type == "client":
                    component_clients.append(node_id)
                    for driver in client_neighbors.get(node_id, []):
                        component_edges.append((node_id, driver))
                        if driver not in visited_drivers:
                            visited_drivers.add(driver)
                            queue.append(("driver", driver))
                else:  # driver
                    component_drivers.append(node_id)
                    for client in driver_neighbors.get(node_id, []):
                        if client not in visited_clients:
                            visited_clients.add(client)
                            queue.append(("client", client))
            
            if component_clients and component_drivers:
                components.append((component_clients, component_drivers, component_edges))
        
        return components


class RatingAnomalyDetector:
    """Detect rating anomalies indicative of fraud."""
    
    def __init__(
        self,
        high_rating_threshold: float = 4.5,
        anomaly_threshold: float = 2.0
    ):
        """Initialize detector.
        
        Args:
            high_rating_threshold: Threshold for "high" rating
            anomaly_threshold: Standard deviations from mean to flag as anomaly
        """
        self.high_rating_threshold = high_rating_threshold
        self.anomaly_threshold = anomaly_threshold
    
    def analyze(self, ratings: List[RatingData]) -> List[FraudSignal]:
        """Analyze ratings for anomalies.
        
        Args:
            ratings: List of rating data
            
        Returns:
            List of fraud signals for detected anomalies
        """
        signals = []
        
        # Group ratings by driver
        driver_ratings: Dict[str, List[RatingData]] = {}
        for rating in ratings:
            if rating.driver_id not in driver_ratings:
                driver_ratings[rating.driver_id] = []
            driver_ratings[rating.driver_id].append(rating)
        
        # Analyze each driver's ratings
        for driver_id, driver_rating_list in driver_ratings.items():
            if len(driver_rating_list) < 5:
                continue  # Need enough data
            
            mean, variance = self.calculate_statistics(driver_rating_list)
            
            # Check for suspiciously high average
            if mean >= self.high_rating_threshold:
                # Check for low variance (all same score)
                if variance < 0.5:  # Very low variance
                    clients = list(set(r.client_id for r in driver_rating_list))
                    
                    signal = FraudSignal(
                        signal_type=FraudSignalType.RATING_ANOMALY,
                        confidence=min(mean / 5.0, 1.0),
                        involved_clients=clients,
                        involved_drivers=[driver_id],
                        description=f"Driver {driver_id} has suspiciously high ratings (avg={mean:.2f}, var={variance:.2f})",
                        evidence={
                            "mean_rating": mean,
                            "variance": variance,
                            "num_ratings": len(driver_rating_list)
                        }
                    )
                    signals.append(signal)
        
        # Check for client rating bias
        client_signals = self._detect_client_bias(ratings)
        signals.extend(client_signals)
        
        return signals
    
    def calculate_statistics(
        self,
        ratings: List[RatingData]
    ) -> Tuple[float, float]:
        """Calculate mean and variance of ratings.
        
        Args:
            ratings: List of ratings
            
        Returns:
            Tuple of (mean, variance)
        """
        if not ratings:
            return 0.0, 0.0
        
        scores = [r.score for r in ratings]
        mean = statistics.mean(scores)
        variance = statistics.variance(scores) if len(scores) > 1 else 0.0
        
        return mean, variance
    
    def _detect_client_bias(self, ratings: List[RatingData]) -> List[FraudSignal]:
        """Detect clients who show rating bias (high to some, low to others)."""
        signals = []
        
        # Group ratings by client
        client_ratings: Dict[str, List[RatingData]] = {}
        for rating in ratings:
            if rating.client_id not in client_ratings:
                client_ratings[rating.client_id] = []
            client_ratings[rating.client_id].append(rating)
        
        # Analyze each client
        for client_id, client_rating_list in client_ratings.items():
            if len(client_rating_list) < 5:
                continue
            
            # Group by driver to find bias
            high_rated_drivers = []
            low_rated_drivers = []
            
            for rating in client_rating_list:
                if rating.score >= 5:
                    high_rated_drivers.append(rating.driver_id)
                elif rating.score <= 3:
                    low_rated_drivers.append(rating.driver_id)
            
            # If client gives many 5-stars to some and low ratings to others
            if len(high_rated_drivers) >= 3 and len(low_rated_drivers) >= 2:
                signal = FraudSignal(
                    signal_type=FraudSignalType.RATING_ANOMALY,
                    confidence=0.7,
                    involved_clients=[client_id],
                    involved_drivers=list(set(high_rated_drivers)),
                    description=f"Client {client_id} shows rating bias pattern",
                    evidence={
                        "high_rated_count": len(high_rated_drivers),
                        "low_rated_count": len(low_rated_drivers)
                    }
                )
                signals.append(signal)
        
        return signals


class TemporalClusterAnalyzer:
    """Analyze temporal patterns for coordinated fraud activity."""
    
    def __init__(self, time_window_minutes: int = 60):
        """Initialize analyzer.
        
        Args:
            time_window_minutes: Time window for clustering analysis
        """
        self.time_window_minutes = time_window_minutes
    
    def analyze(self, temporal_data: List[TemporalData]) -> List[FraudSignal]:
        """Analyze temporal patterns for clustering.
        
        Args:
            temporal_data: List of temporal data points
            
        Returns:
            List of fraud signals for detected temporal clusters
        """
        signals = []
        
        if len(temporal_data) < 5:
            return signals
        
        # Sort by timestamp
        sorted_data = sorted(temporal_data, key=lambda x: x.timestamp)
        
        # Find temporal clusters
        clusters = self._find_temporal_clusters(sorted_data)
        
        # Analyze each cluster
        for cluster in clusters:
            if len(cluster) < 5:
                continue
            
            density = self.calculate_temporal_density(cluster, self.time_window_minutes)
            
            if density >= 5:  # At least 5 events in time window
                clients = list(set(d.client_id for d in cluster))
                drivers = list(set(d.driver_id for d in cluster))
                
                signal = FraudSignal(
                    signal_type=FraudSignalType.TEMPORAL_CLUSTERING,
                    confidence=min(density / 10.0, 1.0),
                    involved_clients=clients,
                    involved_drivers=drivers,
                    description=f"Temporal clustering detected: {len(cluster)} events in {self.time_window_minutes} minutes",
                    evidence={
                        "num_events": len(cluster),
                        "time_window_minutes": self.time_window_minutes,
                        "density": density
                    }
                )
                signals.append(signal)
        
        return signals
    
    def calculate_temporal_density(
        self,
        events: List[TemporalData],
        time_window_minutes: int
    ) -> float:
        """Calculate density of events in time window.
        
        Args:
            events: List of temporal events
            time_window_minutes: Time window size
            
        Returns:
            Number of events per time window
        """
        if not events:
            return 0.0
        
        # Find max density in sliding window
        sorted_events = sorted(events, key=lambda x: x.timestamp)
        max_density = 0
        
        for i, event in enumerate(sorted_events):
            window_end = event.timestamp + timedelta(minutes=time_window_minutes)
            count = sum(1 for e in sorted_events[i:] if e.timestamp <= window_end)
            max_density = max(max_density, count)
        
        return max_density
    
    def _find_temporal_clusters(
        self,
        sorted_data: List[TemporalData]
    ) -> List[List[TemporalData]]:
        """Find temporal clusters in sorted data."""
        clusters = []
        current_cluster = []
        
        for i, event in enumerate(sorted_data):
            if not current_cluster:
                current_cluster.append(event)
                continue
            
            # Check if event is within time window of cluster start
            time_diff = (event.timestamp - current_cluster[0].timestamp).total_seconds() / 60
            
            if time_diff <= self.time_window_minutes:
                current_cluster.append(event)
            else:
                if len(current_cluster) >= 3:
                    clusters.append(current_cluster)
                current_cluster = [event]
        
        if len(current_cluster) >= 3:
            clusters.append(current_cluster)
        
        return clusters


class FraudDetector:
    """Integrated fraud detector using multiple algorithms."""
    
    def __init__(self):
        """Initialize fraud detector with all analyzers."""
        self.bipartite_analyzer = BipartiteDensityAnalyzer(density_threshold=0.7)
        self.rating_detector = RatingAnomalyDetector(high_rating_threshold=4.5)
        self.temporal_analyzer = TemporalClusterAnalyzer(time_window_minutes=60)
    
    def detect(
        self,
        graph_data: Optional[GraphData] = None,
        rating_data: Optional[List[RatingData]] = None,
        temporal_data: Optional[List[TemporalData]] = None
    ) -> List[FraudSignal]:
        """Run all detection algorithms and aggregate signals.
        
        Args:
            graph_data: Graph data for bipartite analysis
            rating_data: Rating data for anomaly detection
            temporal_data: Temporal data for clustering analysis
            
        Returns:
            List of all detected fraud signals
        """
        all_signals = []
        
        # Run bipartite analysis
        if graph_data:
            signals = self.bipartite_analyzer.analyze(graph_data)
            all_signals.extend(signals)
        
        # Run rating anomaly detection
        if rating_data:
            signals = self.rating_detector.analyze(rating_data)
            all_signals.extend(signals)
        
        # Run temporal clustering analysis
        if temporal_data:
            signals = self.temporal_analyzer.analyze(temporal_data)
            all_signals.extend(signals)
        
        # Sort by confidence (highest first)
        all_signals.sort(key=lambda s: s.confidence, reverse=True)
        
        return all_signals
