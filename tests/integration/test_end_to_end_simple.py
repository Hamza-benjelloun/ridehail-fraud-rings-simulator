"""Simple end-to-end integration test for the complete pipeline.

This test validates the core flow without complex scenarios:
1. Generate events → Kafka
2. Transform events → Cypher
3. Write to Neo4j
4. Verify in Neo4j

Requires: Running Kafka and Neo4j services.
"""
import pytest
from neo4j import GraphDatabase
from datetime import datetime

from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload, DriverRatingPayload
)
from libs.utils.kafka_io import KafkaProducerWrapper
from libs.utils.neo4j_transformations import EventToGraphTransformer
from libs.utils.neo4j_writer import Neo4jWriter, Neo4jConfig

# Configuration
KAFKA_SERVERS = "localhost:9092"
KAFKA_TOPIC = "test.e2e.simple"
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "fraudpassword"


@pytest.fixture(scope="module")
def neo4j_driver():
    """Provides a Neo4j driver for tests."""
    driver = None
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
        print("\n✅ Neo4j connection successful for E2E tests.")
        yield driver
    except Exception as e:
        pytest.skip(f"❌ Could not connect to Neo4j: {e}. Run 'make infra-up'.")
    finally:
        if driver:
            driver.close()


@pytest.fixture(scope="module")
def kafka_producer():
    """Provides a Kafka producer for tests."""
    try:
        producer = KafkaProducerWrapper(
            bootstrap_servers=KAFKA_SERVERS,
            topic=KAFKA_TOPIC
        )
        print("✅ Kafka producer connected for E2E tests.")
        yield producer
    except Exception as e:
        pytest.skip(f"❌ Could not connect to Kafka: {e}. Run 'make infra-up'.")


@pytest.fixture(autouse=True)
def clear_neo4j_database(neo4j_driver):
    """Clears the Neo4j database before each test."""
    with neo4j_driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
    yield


class TestSimpleE2E:
    """Simple end-to-end integration tests."""

    def test_book_ride_flow(self, kafka_producer, neo4j_driver):
        """Test CLIENT_BOOK_RIDE event flow."""
        # Step 1: Create event
        payload = ClientBookRidePayload(
            client_id="client_001",
            ride_id="ride_001",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        
        event = EventEnvelope(
            event_id="evt_001",
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload,
            metadata={"client_name": "Alice", "device_id": "device_001"}
        )
        
        print(f"📤 Publishing event: {event.event_id}")
        kafka_producer.publish(event)
        
        # Step 2: Transform to Cypher
        transformer = EventToGraphTransformer()
        cypher_queries = transformer.transform(event)
        
        assert len(cypher_queries) > 0, "Should generate Cypher queries"
        print(f"🔄 Generated {len(cypher_queries)} Cypher queries")
        
        # Step 3: Write to Neo4j
        config = Neo4jConfig()
        config.uri = NEO4J_URI
        config.username = NEO4J_USER
        config.password = NEO4J_PASSWORD
        writer = Neo4jWriter(config)
        writer.write_batch(cypher_queries)
        writer.close()
        print("✅ Wrote to Neo4j")
        
        # Step 4: Verify in Neo4j
        with neo4j_driver.session() as session:
            # Check client
            result = session.run(
                "MATCH (c:Client {id: $id}) RETURN c",
                id="client_001"
            ).single()
            assert result is not None, "Client should exist"
            
            # Check ride
            result = session.run(
                "MATCH (r:Ride {id: $id}) RETURN r",
                id="ride_001"
            ).single()
            assert result is not None, "Ride should exist"
            
            # Check relationship
            result = session.run(
                "MATCH (c:Client {id: 'client_001'})-[:REQUESTED]->(r:Ride {id: 'ride_001'}) RETURN c, r"
            ).single()
            assert result is not None, "REQUESTED relationship should exist"
        
        print("✅ E2E test passed: Book ride flow")

    def test_accept_ride_flow(self, kafka_producer, neo4j_driver):
        """Test DRIVER_ACCEPT_REQUEST event flow."""
        # First create a ride
        book_payload = ClientBookRidePayload(
            client_id="client_002",
            ride_id="ride_002",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        
        book_event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=book_payload,
            metadata={"client_name": "Bob"}
        )
        
        # Then accept it
        accept_payload = DriverAcceptRequestPayload(
            driver_id="driver_001",
            ride_id="ride_002",
            estimated_arrival_minutes=5
        )
        
        accept_event = EventEnvelope(
            event_type=EventType.DRIVER_ACCEPT_REQUEST,
            payload=accept_payload,
            metadata={"driver_name": "Charlie"}
        )
        
        # Publish both
        kafka_producer.publish(book_event)
        kafka_producer.publish(accept_event)
        
        # Transform and write
        transformer = EventToGraphTransformer()
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        all_queries = []
        for event in [book_event, accept_event]:
            queries = transformer.transform(event)
            all_queries.extend(queries)
        
        writer.write_batch(all_queries)
        writer.close()
        
        # Verify
        with neo4j_driver.session() as session:
            # Check driver
            result = session.run(
                "MATCH (d:Driver {id: $id}) RETURN d",
                id="driver_001"
            ).single()
            assert result is not None, "Driver should exist"
            
            # Check ACCEPTED relationship
            result = session.run(
                "MATCH (d:Driver {id: 'driver_001'})-[:ACCEPTED]->(r:Ride {id: 'ride_002'}) RETURN d, r"
            ).single()
            assert result is not None, "ACCEPTED relationship should exist"
        
        print("✅ E2E test passed: Accept ride flow")

    def test_rating_flow(self, kafka_producer, neo4j_driver):
        """Test DRIVER_RATING event flow."""
        # Create ride and acceptance first
        book_payload = ClientBookRidePayload(
            client_id="client_003",
            ride_id="ride_003",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        
        accept_payload = DriverAcceptRequestPayload(
            driver_id="driver_002",
            ride_id="ride_003",
            estimated_arrival_minutes=5
        )
        
        rating_payload = DriverRatingPayload(
            client_id="client_003",
            driver_id="driver_002",
            ride_id="ride_003",
            rating_score=5
        )
        
        # Create events
        events = [
            EventEnvelope(
                event_type=EventType.CLIENT_BOOK_RIDE,
                payload=book_payload,
                metadata={"client_name": "Dave"}
            ),
            EventEnvelope(
                event_type=EventType.DRIVER_ACCEPT_REQUEST,
                payload=accept_payload,
                metadata={"driver_name": "Eve"}
            ),
            EventEnvelope(
                event_type=EventType.DRIVER_RATING,
                payload=rating_payload,
                metadata={"is_fraud_rating": False}
            )
        ]
        
        # Publish all
        for event in events:
            kafka_producer.publish(event)
        
        # Transform and write
        transformer = EventToGraphTransformer()
        config = Neo4jConfig()
        config.uri = NEO4J_URI
        config.username = NEO4J_USER
        config.password = NEO4J_PASSWORD
        writer = Neo4jWriter(config)
        
        all_queries = []
        for event in events:
            queries = transformer.transform(event)
            all_queries.extend(queries)
        
        writer.write_batch(all_queries)
        writer.close()
        
        # Verify
        with neo4j_driver.session() as session:
            # Check RATED relationship
            result = session.run(
                "MATCH (c:Client {id: 'client_003'})-[r:RATED]->(d:Driver {id: 'driver_002'}) RETURN r"
            ).single()
            assert result is not None, "RATED relationship should exist"
            assert result["r"]["score"] == 5, "Rating score should be 5"
        
        print("✅ E2E test passed: Rating flow")

    def test_complete_ride_cycle(self, kafka_producer, neo4j_driver):
        """Test complete ride cycle: book → accept → rate."""
        # Create all events
        client_id = "client_complete"
        driver_id = "driver_complete"
        ride_id = "ride_complete"
        
        events = [
            EventEnvelope(
                event_type=EventType.CLIENT_BOOK_RIDE,
                payload=ClientBookRidePayload(
                    client_id=client_id,
                    ride_id=ride_id,
                    start_lat=37.7749,
                    start_lng=-122.4194,
                    end_lat=37.8044,
                    end_lng=-122.2712
                ),
                metadata={"client_name": "Complete Client"}
            ),
            EventEnvelope(
                event_type=EventType.DRIVER_ACCEPT_REQUEST,
                payload=DriverAcceptRequestPayload(
                    driver_id=driver_id,
                    ride_id=ride_id,
                    estimated_arrival_minutes=5
                ),
                metadata={"driver_name": "Complete Driver"}
            ),
            EventEnvelope(
                event_type=EventType.DRIVER_RATING,
                payload=DriverRatingPayload(
                    client_id=client_id,
                    driver_id=driver_id,
                    ride_id=ride_id,
                    rating_score=4
                ),
                metadata={"is_fraud_rating": False}
            )
        ]
        
        # Publish, transform, and write
        for event in events:
            kafka_producer.publish(event)
        
        transformer = EventToGraphTransformer()
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        all_queries = []
        for event in events:
            queries = transformer.transform_event(event)
            all_queries.extend(queries)
        
        writer.write_batch(all_queries)
        writer.close()
        
        print(f"✅ Wrote {len(all_queries)} queries for complete cycle")
        
        # Verify complete graph structure
        with neo4j_driver.session() as session:
            # Check all nodes exist
            result = session.run("MATCH (n) RETURN count(n) as count").single()
            assert result["count"] >= 3, "Should have at least 3 nodes"
            
            # Check complete path
            result = session.run("""
                MATCH path = (c:Client {id: $client_id})-[:REQUESTED]->(r:Ride {id: $ride_id})
                             <-[:ACCEPTED]-(d:Driver {id: $driver_id})
                MATCH (c)-[:RATED]->(d)
                RETURN path
            """, client_id=client_id, driver_id=driver_id, ride_id=ride_id).single()
            
            assert result is not None, "Complete ride cycle should exist in graph"
        
        print("✅ E2E test passed: Complete ride cycle")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
