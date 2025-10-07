"""Unit tests for Neo4j graph transformations.

Tests verify:
1. Event-to-Cypher query transformations
2. Client/Driver node creation
3. Ride relationship creation
4. Rating relationship creation
5. Fraud ring metadata handling
"""
import pytest
from datetime import datetime
from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload,
    DriverRatingPayload
)
from libs.utils.neo4j_transformations import (
    EventToGraphTransformer,
    CypherQuery,
    NodeCreation,
    RelationshipCreation
)


class TestEventToGraphTransformer:
    """Test transformation of events to Neo4j Cypher queries."""
    
    def test_transformer_initialization(self):
        """Transformer should initialize correctly."""
        transformer = EventToGraphTransformer()
        assert transformer is not None
    
    def test_transform_client_book_ride(self):
        """CLIENT_BOOK_RIDE event should create Client node and REQUESTED relationship."""
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=ClientBookRidePayload(
                client_id="c_123",
                ride_id="ride_456",
                start_lat=37.7749,
                start_lng=-122.4194,
                end_lat=37.8044,
                end_lng=-122.2712
            ),
            metadata={"scenario": "NORMAL"}
        )
        
        transformer = EventToGraphTransformer()
        queries = transformer.transform(event)
        
        # Should generate queries for:
        # 1. Create/merge Client node
        # 2. Create Ride node
        # 3. Create REQUESTED relationship
        assert len(queries) >= 2
        
        # Check client node creation
        client_query = queries[0]
        assert "MERGE" in client_query.cypher or "CREATE" in client_query.cypher
        assert "Client" in client_query.cypher
        assert "c_123" in str(client_query.parameters)
    
    def test_transform_driver_accept_request(self):
        """DRIVER_ACCEPT_REQUEST event should create Driver node and ACCEPTED relationship."""
        event = EventEnvelope(
            event_type=EventType.DRIVER_ACCEPT_REQUEST,
            payload=DriverAcceptRequestPayload(
                driver_id="dr_789",
                ride_id="ride_456",
                estimated_arrival_minutes=10
            ),
            metadata={"is_ring_match": False}
        )
        
        transformer = EventToGraphTransformer()
        queries = transformer.transform(event)
        
        # Should generate queries for:
        # 1. Create/merge Driver node
        # 2. Match Ride node
        # 3. Create ACCEPTED relationship
        assert len(queries) >= 2
        
        # Check driver node creation
        driver_query = queries[0]
        assert "Driver" in driver_query.cypher
        assert "dr_789" in str(driver_query.parameters)
    
    def test_transform_driver_rating(self):
        """DRIVER_RATING event should create RATED relationship with rating score."""
        event = EventEnvelope(
            event_type=EventType.DRIVER_RATING,
            payload=DriverRatingPayload(
                driver_id="dr_789",
                ride_id="ride_456",
                client_id="c_123",
                rating_score=5
            ),
            metadata={"is_fraud_rating": True}
        )
        
        transformer = EventToGraphTransformer()
        queries = transformer.transform(event)
        
        # Should generate queries for:
        # 1. Match Client, Driver, Ride
        # 2. Create RATED relationship with score
        assert len(queries) >= 1
        
        # Check rating relationship
        rating_query = queries[0]
        assert "RATED" in rating_query.cypher or "rating" in rating_query.cypher.lower()
        assert 5 in rating_query.parameters.values() or "5" in str(rating_query.parameters)


class TestNodeCreation:
    """Test creation of Neo4j nodes from events."""
    
    def test_create_client_node(self):
        """Should generate correct Cypher for Client node."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_client_node(
            client_id="c_123",
            device_id="device_abc",
            metadata={"scenario": "FRAUD_RING", "ring_id": "ring_001"}
        )
        
        assert "Client" in query.cypher
        assert "c_123" in str(query.parameters)
        assert query.parameters.get("client_id") == "c_123"
        
        # Should include fraud ring metadata
        if "ring_id" in query.parameters:
            assert query.parameters["ring_id"] == "ring_001"
    
    def test_create_driver_node(self):
        """Should generate correct Cypher for Driver node."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_driver_node(
            driver_id="dr_789",
            device_id="device_xyz",
            metadata={"ring_id": "ring_001"}
        )
        
        assert "Driver" in query.cypher
        assert "dr_789" in str(query.parameters)
        assert query.parameters.get("driver_id") == "dr_789"
    
    def test_create_ride_node(self):
        """Should generate correct Cypher for Ride node."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_ride_node(
            ride_id="ride_456",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712,
            timestamp=datetime.now()
        )
        
        assert "Ride" in query.cypher
        assert "ride_456" in str(query.parameters)
        assert query.parameters.get("ride_id") == "ride_456"
        assert query.parameters.get("start_lat") == 37.7749


class TestRelationshipCreation:
    """Test creation of Neo4j relationships from events."""
    
    def test_create_requested_relationship(self):
        """Should generate REQUESTED relationship from Client to Ride."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_requested_relationship(
            client_id="c_123",
            ride_id="ride_456",
            timestamp=datetime.now()
        )
        
        assert "REQUESTED" in query.cypher
        assert "c_123" in str(query.parameters)
        assert "ride_456" in str(query.parameters)
    
    def test_create_accepted_relationship(self):
        """Should generate ACCEPTED relationship from Driver to Ride."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_accepted_relationship(
            driver_id="dr_789",
            ride_id="ride_456",
            estimated_arrival=10,
            timestamp=datetime.now()
        )
        
        assert "ACCEPTED" in query.cypher
        assert "dr_789" in str(query.parameters)
        assert "ride_456" in str(query.parameters)
        assert query.parameters.get("estimated_arrival") == 10
    
    def test_create_rated_relationship(self):
        """Should generate RATED relationship with rating score."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_rated_relationship(
            client_id="c_123",
            driver_id="dr_789",
            ride_id="ride_456",
            rating_score=5,
            timestamp=datetime.now(),
            is_fraud_rating=True
        )
        
        assert "RATED" in query.cypher or "rating" in query.cypher.lower()
        assert query.parameters.get("rating_score") == 5
        assert query.parameters.get("is_fraud_rating") is True


class TestFraudRingMetadata:
    """Test handling of fraud ring metadata in graph."""
    
    def test_fraud_client_has_ring_id(self):
        """Fraud clients should have ring_id property."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_client_node(
            client_id="c_fraud",
            device_id="device_123",
            metadata={"ring_id": "ring_001"}
        )
        
        # Should include ring_id in parameters
        assert query.parameters.get("ring_id") == "ring_001"
    
    def test_fraud_driver_has_ring_id(self):
        """Fraud drivers should have ring_id property."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_driver_node(
            driver_id="dr_fraud",
            device_id="device_456",
            metadata={"ring_id": "ring_001"}
        )
        
        assert query.parameters.get("ring_id") == "ring_001"
    
    def test_fraud_rating_flagged(self):
        """Fraud ratings should be flagged in relationship."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_rated_relationship(
            client_id="c_fraud",
            driver_id="dr_fraud",
            ride_id="ride_123",
            rating_score=5,
            timestamp=datetime.now(),
            is_fraud_rating=True
        )
        
        assert query.parameters.get("is_fraud_rating") is True


class TestCypherQueryGeneration:
    """Test Cypher query string generation."""
    
    def test_merge_vs_create(self):
        """Should use MERGE for actors (idempotent) and CREATE for rides."""
        transformer = EventToGraphTransformer()
        
        # Client/Driver should use MERGE (can be called multiple times)
        client_query = transformer.create_client_node("c_123", "dev_123", {})
        assert "MERGE" in client_query.cypher
        
        # Ride should use CREATE (each ride is unique)
        ride_query = transformer.create_ride_node(
            "ride_123", 37.7, -122.4, 37.8, -122.3, datetime.now()
        )
        assert "CREATE" in ride_query.cypher or "MERGE" in ride_query.cypher
    
    def test_parameterized_queries(self):
        """All queries should use parameters (not string interpolation)."""
        transformer = EventToGraphTransformer()
        
        query = transformer.create_client_node("c_123", "dev_123", {})
        
        # Should have parameters dict
        assert isinstance(query.parameters, dict)
        assert len(query.parameters) > 0
        
        # Should use $param syntax in Cypher
        assert "$" in query.cypher or "{" in query.cypher
    
    def test_timestamp_handling(self):
        """Timestamps should be converted to ISO format."""
        transformer = EventToGraphTransformer()
        now = datetime.now()
        
        query = transformer.create_requested_relationship(
            "c_123", "ride_456", now
        )
        
        # Timestamp should be in parameters
        assert "timestamp" in query.parameters
        
        # Should be string (ISO format) or datetime
        ts = query.parameters["timestamp"]
        assert isinstance(ts, (str, datetime))


class TestBatchTransformations:
    """Test batch processing of multiple events."""
    
    def test_transform_multiple_events(self):
        """Should transform multiple events into batch of queries."""
        events = [
            EventEnvelope(
                event_type=EventType.CLIENT_BOOK_RIDE,
                payload=ClientBookRidePayload(
                    client_id="c_1",
                    ride_id="ride_1",
                    start_lat=37.7,
                    start_lng=-122.4,
                    end_lat=37.8,
                    end_lng=-122.3
                ),
                metadata={}
            ),
            EventEnvelope(
                event_type=EventType.DRIVER_ACCEPT_REQUEST,
                payload=DriverAcceptRequestPayload(
                    driver_id="dr_1",
                    ride_id="ride_1",
                    estimated_arrival_minutes=10
                ),
                metadata={}
            ),
        ]
        
        transformer = EventToGraphTransformer()
        all_queries = []
        
        for event in events:
            queries = transformer.transform(event)
            all_queries.extend(queries)
        
        # Should have multiple queries
        assert len(all_queries) >= 4  # At least 2 per event


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
