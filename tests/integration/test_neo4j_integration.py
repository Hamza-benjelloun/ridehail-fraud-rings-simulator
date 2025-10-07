"""Integration tests for Neo4j writer and graph operations.

These tests require a running Neo4j instance.
Run with: make infra-up
"""
import pytest
from datetime import datetime

from libs.utils.neo4j_writer import Neo4jWriter, Neo4jConfig
from libs.utils.neo4j_transformations import EventToGraphTransformer, CypherQuery
from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload,
    DriverRatingPayload
)


@pytest.fixture
def neo4j_writer():
    """Create Neo4j writer with test configuration."""
    config = Neo4jConfig(
        uri="bolt://localhost:7687",
        username="neo4j",
        password="fraudpassword"
    )
    writer = Neo4jWriter(config)
    
    try:
        writer.connect()
        # Clear database before each test
        writer.clear_database()
        yield writer
    finally:
        writer.close()


@pytest.fixture
def transformer():
    """Create event transformer."""
    return EventToGraphTransformer()


class TestNeo4jConnection:
    """Test Neo4j connection and basic operations."""
    
    @pytest.mark.integration
    def test_connect_to_neo4j(self):
        """Should successfully connect to Neo4j."""
        writer = Neo4jWriter()
        
        try:
            writer.connect()
            assert writer._connected is True
        finally:
            writer.close()
    
    @pytest.mark.integration
    def test_context_manager(self):
        """Should work as context manager."""
        with Neo4jWriter() as writer:
            assert writer._connected is True
        
        assert writer._connected is False
    
    @pytest.mark.integration
    def test_get_node_count(self, neo4j_writer):
        """Should get node count from database."""
        count = neo4j_writer.get_node_count()
        assert count == 0  # Database cleared in fixture
    
    @pytest.mark.integration
    def test_get_relationship_count(self, neo4j_writer):
        """Should get relationship count from database."""
        count = neo4j_writer.get_relationship_count()
        assert count == 0  # Database cleared in fixture


class TestCypherExecution:
    """Test Cypher query execution."""
    
    @pytest.mark.integration
    def test_execute_simple_query(self, neo4j_writer):
        """Should execute simple Cypher query."""
        query = CypherQuery(
            cypher="CREATE (n:TestNode {id: $id}) RETURN n",
            parameters={"id": "test_123"}
        )
        
        results = neo4j_writer.execute_query(query)
        
        assert len(results) == 1
        assert "n" in results[0]
    
    @pytest.mark.integration
    def test_execute_with_parameters(self, neo4j_writer):
        """Should execute query with parameters."""
        query = CypherQuery(
            cypher="CREATE (n:Client {id: $id, name: $name}) RETURN n.id as id, n.name as name",
            parameters={"id": "c_123", "name": "Test Client"}
        )
        
        results = neo4j_writer.execute_query(query)
        
        assert results[0]["id"] == "c_123"
        assert results[0]["name"] == "Test Client"
    
    @pytest.mark.integration
    def test_execute_batch_queries(self, neo4j_writer):
        """Should execute multiple queries in batch."""
        queries = [
            CypherQuery(
                cypher="CREATE (c:Client {id: $id})",
                parameters={"id": f"c_{i}"}
            )
            for i in range(5)
        ]
        
        count = neo4j_writer.execute_batch(queries)
        
        assert count == 5
        assert neo4j_writer.get_node_count() == 5


class TestEventToGraphIntegration:
    """Test end-to-end event transformation and writing to Neo4j."""
    
    @pytest.mark.integration
    def test_write_client_book_ride_event(self, neo4j_writer, transformer):
        """Should write CLIENT_BOOK_RIDE event to Neo4j."""
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=ClientBookRidePayload(
                client_id="c_test_1",
                ride_id="ride_test_1",
                start_lat=37.7749,
                start_lng=-122.4194,
                end_lat=37.8044,
                end_lng=-122.2712
            ),
            metadata={"scenario": "NORMAL"}
        )
        
        # Transform event to queries
        queries = transformer.transform(event)
        
        # Execute queries
        neo4j_writer.execute_batch(queries)
        
        # Verify nodes created
        node_count = neo4j_writer.get_node_count()
        assert node_count >= 2  # Client + Ride
        
        # Verify relationship created
        rel_count = neo4j_writer.get_relationship_count()
        assert rel_count >= 1  # REQUESTED
    
    @pytest.mark.integration
    def test_write_driver_accept_event(self, neo4j_writer, transformer):
        """Should write DRIVER_ACCEPT_REQUEST event to Neo4j."""
        # First create a ride
        book_event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=ClientBookRidePayload(
                client_id="c_test_2",
                ride_id="ride_test_2",
                start_lat=37.7749,
                start_lng=-122.4194,
                end_lat=37.8044,
                end_lng=-122.2712
            ),
            metadata={}
        )
        neo4j_writer.execute_batch(transformer.transform(book_event))
        
        # Then driver accepts
        accept_event = EventEnvelope(
            event_type=EventType.DRIVER_ACCEPT_REQUEST,
            payload=DriverAcceptRequestPayload(
                driver_id="dr_test_1",
                ride_id="ride_test_2",
                estimated_arrival_minutes=10
            ),
            metadata={}
        )
        
        queries = transformer.transform(accept_event)
        neo4j_writer.execute_batch(queries)
        
        # Verify driver node and relationship created
        node_count = neo4j_writer.get_node_count()
        assert node_count >= 3  # Client + Ride + Driver
        
        rel_count = neo4j_writer.get_relationship_count()
        assert rel_count >= 2  # REQUESTED + ACCEPTED
    
    @pytest.mark.integration
    def test_write_rating_event(self, neo4j_writer, transformer):
        """Should write DRIVER_RATING event to Neo4j."""
        # Setup: Create client, driver, and ride
        book_event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=ClientBookRidePayload(
                client_id="c_test_3",
                ride_id="ride_test_3",
                start_lat=37.7749,
                start_lng=-122.4194,
                end_lat=37.8044,
                end_lng=-122.2712
            ),
            metadata={}
        )
        neo4j_writer.execute_batch(transformer.transform(book_event))
        
        accept_event = EventEnvelope(
            event_type=EventType.DRIVER_ACCEPT_REQUEST,
            payload=DriverAcceptRequestPayload(
                driver_id="dr_test_2",
                ride_id="ride_test_3",
                estimated_arrival_minutes=10
            ),
            metadata={}
        )
        neo4j_writer.execute_batch(transformer.transform(accept_event))
        
        # Now rate the driver
        rating_event = EventEnvelope(
            event_type=EventType.DRIVER_RATING,
            payload=DriverRatingPayload(
                driver_id="dr_test_2",
                ride_id="ride_test_3",
                client_id="c_test_3",
                rating_score=5
            ),
            metadata={"is_fraud_rating": False}
        )
        
        queries = transformer.transform(rating_event)
        neo4j_writer.execute_batch(queries)
        
        # Verify RATED relationship created
        rel_count = neo4j_writer.get_relationship_count()
        assert rel_count >= 3  # REQUESTED + ACCEPTED + RATED
    
    @pytest.mark.integration
    def test_fraud_ring_metadata_persisted(self, neo4j_writer, transformer):
        """Should persist fraud ring metadata in Neo4j."""
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=ClientBookRidePayload(
                client_id="c_fraud_1",
                ride_id="ride_fraud_1",
                start_lat=37.7749,
                start_lng=-122.4194,
                end_lat=37.8044,
                end_lng=-122.2712
            ),
            metadata={"scenario": "FRAUD_RING", "ring_id": "ring_001"}
        )
        
        queries = transformer.transform(event)
        neo4j_writer.execute_batch(queries)
        
        # Query to verify ring_id is set
        query = CypherQuery(
            cypher="MATCH (c:Client {id: $id}) RETURN c.ring_id as ring_id",
            parameters={"id": "c_fraud_1"}
        )
        
        results = neo4j_writer.execute_query(query)
        assert len(results) == 1
        assert results[0]["ring_id"] == "ring_001"


class TestBatchProcessing:
    """Test batch processing of multiple events."""
    
    @pytest.mark.integration
    def test_process_multiple_events(self, neo4j_writer, transformer):
        """Should process multiple events in batch."""
        events = [
            EventEnvelope(
                event_type=EventType.CLIENT_BOOK_RIDE,
                payload=ClientBookRidePayload(
                    client_id=f"c_batch_{i}",
                    ride_id=f"ride_batch_{i}",
                    start_lat=37.7749,
                    start_lng=-122.4194,
                    end_lat=37.8044,
                    end_lng=-122.2712
                ),
                metadata={}
            )
            for i in range(10)
        ]
        
        # Transform all events
        all_queries = []
        for event in events:
            queries = transformer.transform(event)
            all_queries.extend(queries)
        
        # Execute in batch
        count = neo4j_writer.execute_batch(all_queries)
        
        assert count == len(all_queries)
        assert neo4j_writer.get_node_count() >= 20  # 10 clients + 10 rides


class TestErrorHandling:
    """Test error handling in Neo4j operations."""
    
    @pytest.mark.integration
    def test_execute_without_connection_raises_error(self):
        """Should raise error when executing without connection."""
        writer = Neo4jWriter()
        
        query = CypherQuery(
            cypher="RETURN 1",
            parameters={}
        )
        
        with pytest.raises(RuntimeError, match="Not connected"):
            writer.execute_query(query)
    
    @pytest.mark.integration
    def test_invalid_cypher_raises_error(self, neo4j_writer):
        """Should raise error for invalid Cypher."""
        query = CypherQuery(
            cypher="INVALID CYPHER SYNTAX",
            parameters={}
        )
        
        with pytest.raises(Exception):
            neo4j_writer.execute_query(query)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "integration"])
