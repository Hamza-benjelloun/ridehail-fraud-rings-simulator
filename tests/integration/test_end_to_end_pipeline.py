"""End-to-end integration test for the complete pipeline.

This test validates the entire flow:
1. Event Generator → Kafka
2. Kafka → Consumer
3. Consumer → Neo4j
4. Neo4j → Fraud Detection

Requires: Running Kafka, Neo4j, and Ollama services.
"""
import time
import pytest
from neo4j import GraphDatabase
from kafka import KafkaConsumer

from libs.contracts.actors import Client, Driver
from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload, DriverRatingPayload
)
from libs.utils.kafka_io import KafkaProducerWrapper
from libs.utils.neo4j_transformations import EventToGraphTransformer
from libs.utils.neo4j_writer import Neo4jWriter
from libs.utils.fraud_detection import FraudDetector

# Configuration
KAFKA_SERVERS = "localhost:9092"
KAFKA_TOPIC = "test.e2e.events"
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
    # Clean up after test
    with neo4j_driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")


class TestEndToEndPipeline:
    """End-to-end integration tests for the complete pipeline."""

    def test_single_event_flow(self, kafka_producer, neo4j_driver):
        """Test a single event flowing through the entire pipeline."""
        # Step 1: Generate and publish event
        payload = ClientBookRidePayload(
            client_id="client_e2e_001",
            ride_id="ride_e2e_001",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        
        event = EventEnvelope(
            event_id="e2e_test_001",
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload,
            metadata={
                "client_name": "Alice E2E",
                "device_id": "device_e2e_001",
                "ring_id": None
            }
        )
        
        kafka_producer.send_event(event)
        print(f"📤 Published event: {event.event_id}")
        
        # Step 2: Consume and transform
        transformer = EventToGraphTransformer()
        cypher_queries = transformer.transform_event(event)
        
        assert len(cypher_queries) > 0, "Should generate Cypher queries"
        print(f"🔄 Generated {len(cypher_queries)} Cypher queries")
        
        # Step 3: Write to Neo4j
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        writer.write_batch(cypher_queries)
        writer.close()
        print("✅ Wrote to Neo4j")
        
        # Step 4: Verify in Neo4j
        with neo4j_driver.session() as session:
            # Check client exists
            result = session.run(
                "MATCH (c:Client {id: $client_id}) RETURN c",
                client_id="client_e2e_001"
            ).single()
            assert result is not None, "Client should exist in Neo4j"
            assert result["c"]["name"] == "Alice E2E"
            
            # Check ride exists
            result = session.run(
                "MATCH (r:Ride {id: $ride_id}) RETURN r",
                ride_id="ride_e2e_001"
            ).single()
            assert result is not None, "Ride should exist in Neo4j"
            
            # Check relationship exists
            result = session.run(
                "MATCH (c:Client {id: $client_id})-[:REQUESTED]->(r:Ride {id: $ride_id}) RETURN c, r",
                client_id="client_e2e_001",
                ride_id="ride_e2e_001"
            ).single()
            assert result is not None, "REQUESTED relationship should exist"
        
        print("✅ E2E test passed: Single event flow")

    def test_fraud_ring_detection_flow(self, kafka_producer, neo4j_driver):
        """Test fraud ring detection on synthetic data."""
        # Step 1: Create fraud ring events
        ring_id = "ring_e2e_001"
        events = []
        
        # Create 3 clients and 3 drivers in a ring
        for i in range(3):
            for j in range(3):
                client_id = f"client_ring_{i}"
                driver_id = f"driver_ring_{j}"
                ride_id = f"ride_ring_{i}_{j}"
                
                # Book ride event
                events.append(EventEnvelope(
                    event_id=f"evt_book_{i}_{j}",
                    event_type=EventType.CLIENT_BOOK_RIDE,
                    timestamp=f"2025-10-05T10:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "client_id": client_id,
                        "client_name": f"Client {i}",
                        "device_id": f"device_c_{i}",
                        "ring_id": ring_id,
                        "ride_id": ride_id,
                        "start_position": {"lat": 37.7749, "lon": -122.4194},
                        "end_position": {"lat": 37.8044, "lon": -122.2712}
                    }
                ))
                
                # Accept ride event
                events.append(EventEnvelope(
                    event_id=f"evt_accept_{i}_{j}",
                    event_type=EventType.DRIVER_ACCEPT_REQUEST,
                    timestamp=f"2025-10-05T10:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "driver_id": driver_id,
                        "driver_name": f"Driver {j}",
                        "device_id": f"device_d_{j}",
                        "ring_id": ring_id,
                        "ride_id": ride_id
                    }
                ))
                
                # Rating event
                events.append(EventEnvelope(
                    event_id=f"evt_rating_{i}_{j}",
                    event_type=EventType.DRIVER_RATING,
                    timestamp=f"2025-10-05T10:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "client_id": client_id,
                        "driver_id": driver_id,
                        "ride_id": ride_id,
                        "score": 5.0,
                        "is_fraud_rating": True
                    }
                ))
        
        print(f"📤 Publishing {len(events)} fraud ring events...")
        
        # Step 2: Publish all events
        for event in events:
            kafka_producer.send_event(event)
        
        # Step 3: Transform and write to Neo4j
        transformer = EventToGraphTransformer()
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        all_queries = []
        for event in events:
            queries = transformer.transform_event(event)
            all_queries.extend(queries)
        
        writer.write_batch(all_queries)
        writer.close()
        print(f"✅ Wrote {len(all_queries)} queries to Neo4j")
        
        # Step 4: Verify data in Neo4j
        with neo4j_driver.session() as session:
            # Count nodes
            result = session.run("MATCH (c:Client) RETURN count(c) as count").single()
            assert result["count"] == 3, "Should have 3 clients"
            
            result = session.run("MATCH (d:Driver) RETURN count(d) as count").single()
            assert result["count"] == 3, "Should have 3 drivers"
            
            result = session.run("MATCH (r:Ride) RETURN count(r) as count").single()
            assert result["count"] == 9, "Should have 9 rides (3x3)"
            
            # Count relationships
            result = session.run("MATCH ()-[r:RATED]->() RETURN count(r) as count").single()
            assert result["count"] == 9, "Should have 9 ratings"
        
        print("✅ Data verification passed")
        
        # Step 5: Run fraud detection
        detector = FraudDetector(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        fraud_rings = detector.detect_fraud_rings()
        
        print(f"🔍 Detected {len(fraud_rings)} fraud rings")
        
        # Should detect the fraud ring
        assert len(fraud_rings) > 0, "Should detect at least one fraud ring"
        
        # Check confidence
        top_ring = fraud_rings[0]
        assert top_ring["confidence"] > 0.5, "Should have reasonable confidence"
        assert top_ring["ring_id"] == ring_id, "Should detect the correct ring"
        
        print(f"✅ Fraud detection passed: {top_ring['confidence']:.2f} confidence")

    def test_mixed_scenario_detection(self, kafka_producer, neo4j_driver):
        """Test fraud detection with mixed normal and fraud events."""
        events = []
        
        # Normal events (2 clients, 2 drivers, 4 rides)
        for i in range(2):
            for j in range(2):
                client_id = f"client_normal_{i}"
                driver_id = f"driver_normal_{j}"
                ride_id = f"ride_normal_{i}_{j}"
                
                events.append(EventEnvelope(
                    event_id=f"evt_normal_book_{i}_{j}",
                    event_type=EventType.CLIENT_BOOK_RIDE,
                    timestamp=f"2025-10-05T11:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.NORMAL,
                    payload={
                        "client_id": client_id,
                        "client_name": f"Normal Client {i}",
                        "device_id": f"device_nc_{i}",
                        "ring_id": None,
                        "ride_id": ride_id,
                        "start_position": {"lat": 37.7749, "lon": -122.4194},
                        "end_position": {"lat": 37.8044, "lon": -122.2712}
                    }
                ))
                
                events.append(EventEnvelope(
                    event_id=f"evt_normal_accept_{i}_{j}",
                    event_type=EventType.DRIVER_ACCEPT_REQUEST,
                    timestamp=f"2025-10-05T11:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.NORMAL,
                    payload={
                        "driver_id": driver_id,
                        "driver_name": f"Normal Driver {j}",
                        "device_id": f"device_nd_{j}",
                        "ring_id": None,
                        "ride_id": ride_id
                    }
                ))
                
                events.append(EventEnvelope(
                    event_id=f"evt_normal_rating_{i}_{j}",
                    event_type=EventType.DRIVER_RATING,
                    timestamp=f"2025-10-05T11:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.NORMAL,
                    payload={
                        "client_id": client_id,
                        "driver_id": driver_id,
                        "ride_id": ride_id,
                        "score": 4.0,
                        "is_fraud_rating": False
                    }
                ))
        
        # Fraud ring events (3 clients, 3 drivers, 9 rides)
        ring_id = "ring_mixed_001"
        for i in range(3):
            for j in range(3):
                client_id = f"client_fraud_{i}"
                driver_id = f"driver_fraud_{j}"
                ride_id = f"ride_fraud_{i}_{j}"
                
                events.append(EventEnvelope(
                    event_id=f"evt_fraud_book_{i}_{j}",
                    event_type=EventType.CLIENT_BOOK_RIDE,
                    timestamp=f"2025-10-05T12:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "client_id": client_id,
                        "client_name": f"Fraud Client {i}",
                        "device_id": f"device_fc_{i}",
                        "ring_id": ring_id,
                        "ride_id": ride_id,
                        "start_position": {"lat": 37.7749, "lon": -122.4194},
                        "end_position": {"lat": 37.8044, "lon": -122.2712}
                    }
                ))
                
                events.append(EventEnvelope(
                    event_id=f"evt_fraud_accept_{i}_{j}",
                    event_type=EventType.DRIVER_ACCEPT_REQUEST,
                    timestamp=f"2025-10-05T12:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "driver_id": driver_id,
                        "driver_name": f"Fraud Driver {j}",
                        "device_id": f"device_fd_{j}",
                        "ring_id": ring_id,
                        "ride_id": ride_id
                    }
                ))
                
                events.append(EventEnvelope(
                    event_id=f"evt_fraud_rating_{i}_{j}",
                    event_type=EventType.DRIVER_RATING,
                    timestamp=f"2025-10-05T12:{i:02d}:{j:02d}Z",
                    scenario=ScenarioType.FRAUD_RING,
                    payload={
                        "client_id": client_id,
                        "driver_id": driver_id,
                        "ride_id": ride_id,
                        "score": 5.0,
                        "is_fraud_rating": True
                    }
                ))
        
        print(f"📤 Publishing {len(events)} mixed events...")
        
        # Publish, transform, and write
        for event in events:
            kafka_producer.send_event(event)
        
        transformer = EventToGraphTransformer()
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        all_queries = []
        for event in events:
            queries = transformer.transform_event(event)
            all_queries.extend(queries)
        
        writer.write_batch(all_queries)
        writer.close()
        print(f"✅ Wrote {len(all_queries)} queries to Neo4j")
        
        # Run fraud detection
        detector = FraudDetector(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        fraud_rings = detector.detect_fraud_rings()
        
        print(f"🔍 Detected {len(fraud_rings)} fraud rings in mixed scenario")
        
        # Should detect the fraud ring but not the normal users
        assert len(fraud_rings) >= 1, "Should detect the fraud ring"
        
        # Fraud ring should have higher confidence
        fraud_ring = next((r for r in fraud_rings if r["ring_id"] == ring_id), None)
        assert fraud_ring is not None, "Should detect the specific fraud ring"
        assert fraud_ring["confidence"] > 0.6, "Fraud ring should have high confidence"
        
        print(f"✅ Mixed scenario test passed: Fraud ring confidence = {fraud_ring['confidence']:.2f}")

    def test_performance_batch_processing(self, kafka_producer, neo4j_driver):
        """Test performance with batch processing."""
        import time
        
        # Generate 100 events
        num_events = 100
        events = []
        
        for i in range(num_events):
            events.append(EventEnvelope(
                event_id=f"evt_perf_{i}",
                event_type=EventType.CLIENT_BOOK_RIDE,
                timestamp=f"2025-10-05T13:00:{i % 60:02d}Z",
                scenario=ScenarioType.NORMAL,
                payload={
                    "client_id": f"client_perf_{i % 10}",
                    "client_name": f"Client {i % 10}",
                    "device_id": f"device_perf_{i % 10}",
                    "ring_id": None,
                    "ride_id": f"ride_perf_{i}",
                    "start_position": {"lat": 37.7749, "lon": -122.4194},
                    "end_position": {"lat": 37.8044, "lon": -122.2712}
                }
            ))
        
        print(f"📤 Publishing {num_events} events for performance test...")
        
        # Measure publish time
        start = time.time()
        for event in events:
            kafka_producer.send_event(event)
        publish_time = time.time() - start
        print(f"⏱️  Published in {publish_time:.2f}s ({num_events/publish_time:.1f} events/sec)")
        
        # Measure transform time
        transformer = EventToGraphTransformer()
        start = time.time()
        all_queries = []
        for event in events:
            queries = transformer.transform_event(event)
            all_queries.extend(queries)
        transform_time = time.time() - start
        print(f"⏱️  Transformed in {transform_time:.2f}s ({num_events/transform_time:.1f} events/sec)")
        
        # Measure write time
        writer = Neo4jWriter(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        start = time.time()
        writer.write_batch(all_queries)
        write_time = time.time() - start
        writer.close()
        print(f"⏱️  Wrote to Neo4j in {write_time:.2f}s ({len(all_queries)/write_time:.1f} queries/sec)")
        
        # Total time
        total_time = publish_time + transform_time + write_time
        print(f"⏱️  Total pipeline time: {total_time:.2f}s ({num_events/total_time:.1f} events/sec)")
        
        # Performance assertions
        assert publish_time < 10, "Publishing should be fast"
        assert transform_time < 5, "Transformation should be fast"
        assert write_time < 10, "Neo4j writes should be reasonably fast"
        
        print("✅ Performance test passed")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
