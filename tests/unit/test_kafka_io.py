"""Unit tests for Kafka I/O utilities."""
import pytest
from unittest.mock import MagicMock, patch
import json

from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverRatingPayload
)


class TestKafkaProducerWrapper:
    """Test Kafka producer wrapper with schema validation."""
    
    def test_producer_validates_schema_before_publish(self):
        """Test producer validates event schema before publishing."""
        from libs.utils.kafka_io import KafkaProducerWrapper
        
        producer = KafkaProducerWrapper(bootstrap_servers="localhost:9092")
        
        # Valid event should not raise
        payload = ClientBookRidePayload(
            client_id="c1",
            ride_id="ride_123",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload
        )
        
        # Should serialize successfully
        serialized = producer.serialize_event(event)
        assert isinstance(serialized, bytes)
        
    def test_producer_serialization_includes_metadata(self):
        """Test serialized events include required metadata."""
        from libs.utils.kafka_io import KafkaProducerWrapper
        
        producer = KafkaProducerWrapper(bootstrap_servers="localhost:9092")
        
        payload = DriverRatingPayload(
            driver_id="dr1",
            ride_id="ride_123",
            client_id="c1",
            rating_score=5
        )
        event = EventEnvelope(
            event_type=EventType.DRIVER_RATING,
            payload=payload
        )
        
        serialized = producer.serialize_event(event)
        event_dict = json.loads(serialized)
        
        # Check required metadata
        assert "event_id" in event_dict
        assert "timestamp" in event_dict
        assert "event_type" in event_dict
        assert event_dict["event_type"] == "DRIVER_RATING"
        
    def test_producer_serialize_method_works(self):
        """Test producer serialization without requiring kafka library."""
        from libs.utils.kafka_io import KafkaProducerWrapper
        
        producer = KafkaProducerWrapper(
            bootstrap_servers="localhost:9092",
            topic="test.topic"
        )
        
        payload = ClientBookRidePayload(
            client_id="c1",
            ride_id="ride_123",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload
        )
        
        # Test serialization works
        serialized = producer.serialize_event(event)
        assert isinstance(serialized, bytes)
        
        # Deserialize and verify
        event_dict = json.loads(serialized.decode('utf-8'))
        assert event_dict["event_type"] == "CLIENT_BOOK_RIDE"
        assert event_dict["payload"]["client_id"] == "c1"
        assert event_dict["payload"]["ride_id"] == "ride_123"


class TestKafkaConsumerWrapper:
    """Test Kafka consumer wrapper with deserialization."""
    
    def test_consumer_deserializes_events(self):
        """Test consumer correctly deserializes event bytes."""
        from libs.utils.kafka_io import KafkaConsumerWrapper
        
        consumer = KafkaConsumerWrapper(
            bootstrap_servers="localhost:9092",
            topic="test.topic"
        )
        
        # Create serialized event
        payload = ClientBookRidePayload(
            client_id="c1",
            ride_id="ride_123",
            start_lat=37.7749,
            start_lng=-122.4194,
            end_lat=37.8044,
            end_lng=-122.2712
        )
        event = EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload
        )
        
        serialized = event.model_dump_json().encode('utf-8')
        
        # Deserialize
        deserialized = consumer.deserialize_event(serialized)
        
        assert deserialized is not None
        assert deserialized["event_type"] == "CLIENT_BOOK_RIDE"
        assert deserialized["payload"]["client_id"] == "c1"
        
    def test_consumer_handles_invalid_json(self):
        """Test consumer handles invalid JSON gracefully."""
        from libs.utils.kafka_io import KafkaConsumerWrapper
        
        consumer = KafkaConsumerWrapper(
            bootstrap_servers="localhost:9092",
            topic="test.topic"
        )
        
        invalid_json = b"not valid json {{"
        
        # Should handle gracefully
        with pytest.raises(json.JSONDecodeError):
            consumer.deserialize_event(invalid_json)
