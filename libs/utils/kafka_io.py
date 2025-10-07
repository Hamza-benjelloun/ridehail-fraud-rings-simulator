"""Kafka producer/consumer interfaces with event serialization."""
from typing import Optional, Dict, Any
import json
from libs.contracts.events import EventEnvelope


class KafkaProducerWrapper:
    """Wrapper for Kafka producer with schema validation and serialization."""
    
    def __init__(self, bootstrap_servers: str, topic: str = "synthetic.events"):
        """Initialize Kafka producer wrapper.
        
        Args:
            bootstrap_servers: Kafka bootstrap servers
            topic: Default topic for publishing events
        """
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self._producer = None  # Lazy initialization for testing
    
    def serialize_event(self, event: EventEnvelope) -> bytes:
        """Serialize event to JSON bytes with schema validation.
        
        Args:
            event: EventEnvelope to serialize
            
        Returns:
            JSON bytes representation of event
        """
        # Pydantic validation happens automatically on event creation
        json_str = event.model_dump_json()
        return json_str.encode('utf-8')
    
    def publish(self, event: EventEnvelope, topic: Optional[str] = None) -> None:
        """Publish event to Kafka topic.
        
        Args:
            event: EventEnvelope to publish
            topic: Optional topic override (uses default if None)
        """
        target_topic = topic or self.topic
        serialized = self.serialize_event(event)
        
        # Initialize producer lazily
        if self._producer is None:
            from kafka import KafkaProducer
            self._producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: v  # Already serialized
            )
        
        self._producer.send(target_topic, value=serialized)
    
    def close(self):
        """Close producer connection."""
        if self._producer:
            self._producer.close()


class KafkaConsumerWrapper:
    """Wrapper for Kafka consumer with deserialization."""
    
    def __init__(self, bootstrap_servers: str, topic: str, group_id: str = "fraud-detection"):
        """Initialize Kafka consumer wrapper.
        
        Args:
            bootstrap_servers: Kafka bootstrap servers
            topic: Topic to consume from
            group_id: Consumer group ID
        """
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.group_id = group_id
        self._consumer = None
    
    def deserialize_event(self, event_bytes: bytes) -> Dict[str, Any]:
        """Deserialize event bytes to dictionary.
        
        Args:
            event_bytes: JSON bytes from Kafka
            
        Returns:
            Dictionary representation of event
            
        Raises:
            json.JSONDecodeError: If bytes are not valid JSON
        """
        json_str = event_bytes.decode('utf-8')
        return json.loads(json_str)
    
    def consume(self):
        """Start consuming events from topic.
        
        Yields:
            Deserialized event dictionaries
        """
        if self._consumer is None:
            from kafka import KafkaConsumer
            self._consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: self.deserialize_event(m)
            )
        
        for message in self._consumer:
            yield message.value
    
    def close(self):
        """Close consumer connection."""
        if self._consumer:
            self._consumer.close()
