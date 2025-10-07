"""Consumer app that reads events from Kafka and writes to Neo4j.

Why: Bridge between event stream (Kafka) and graph database (Neo4j).
     Transforms streaming events into graph relationships for fraud detection.
"""
import argparse
import logging
import signal
import sys
from typing import Optional
import time

from libs.utils.kafka_io import KafkaConsumerWrapper
from libs.utils.neo4j_writer import Neo4jWriter, Neo4jConfig
from libs.utils.neo4j_transformations import EventToGraphTransformer
from libs.contracts.events import EventEnvelope

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FraudRingConsumer:
    """Consume events from Kafka and write to Neo4j graph database."""
    
    def __init__(
        self,
        kafka_bootstrap_servers: str = "localhost:9092",
        kafka_topic: str = "synthetic.events",
        kafka_group_id: str = "fraud-ring-consumer",
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_username: str = "neo4j",
        neo4j_password: str = "fraudpassword",
        batch_size: int = 10,
        batch_timeout_seconds: float = 5.0
    ):
        """Initialize consumer.
        
        Args:
            kafka_bootstrap_servers: Kafka bootstrap servers
            kafka_topic: Topic to consume from
            kafka_group_id: Consumer group ID
            neo4j_uri: Neo4j connection URI
            neo4j_username: Neo4j username
            neo4j_password: Neo4j password
            batch_size: Number of events to batch before writing
            batch_timeout_seconds: Max time to wait for batch to fill
        """
        self.kafka_consumer = KafkaConsumerWrapper(
            bootstrap_servers=kafka_bootstrap_servers,
            topic=kafka_topic,
            group_id=kafka_group_id
        )
        
        neo4j_config = Neo4jConfig(
            uri=neo4j_uri,
            username=neo4j_username,
            password=neo4j_password
        )
        self.neo4j_writer = Neo4jWriter(neo4j_config)
        
        self.transformer = EventToGraphTransformer()
        
        self.batch_size = batch_size
        self.batch_timeout_seconds = batch_timeout_seconds
        
        self.running = False
        self.events_processed = 0
        self.events_failed = 0
        self.batches_written = 0
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def connect(self):
        """Connect to Kafka and Neo4j."""
        logger.info("Connecting to Neo4j...")
        self.neo4j_writer.connect()
        logger.info("✅ Connected to Neo4j")
        
        logger.info("Kafka consumer ready")
        logger.info("✅ Consumer initialized")
    
    def close(self):
        """Close connections."""
        logger.info("Closing connections...")
        self.neo4j_writer.close()
        logger.info("✅ Connections closed")
    
    def process_event(self, event: EventEnvelope) -> bool:
        """Process a single event.
        
        Args:
            event: Event to process
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Transform event to Cypher queries
            queries = self.transformer.transform(event)
            
            if not queries:
                logger.warning(f"No queries generated for event type: {event.event_type}")
                return False
            
            # Execute queries
            self.neo4j_writer.execute_batch(queries)
            
            logger.debug(f"✅ Processed {event.event_type.value} event")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to process event: {e}")
            logger.error(f"   Event: {event.event_type.value}")
            return False
    
    def run(self, max_events: Optional[int] = None):
        """Run consumer loop.
        
        Args:
            max_events: Maximum number of events to process (None = infinite)
        """
        self.running = True
        
        logger.info("=" * 60)
        logger.info("🚀 FRAUD RING CONSUMER STARTED")
        logger.info("=" * 60)
        logger.info(f"Kafka Topic: {self.kafka_consumer.topic}")
        logger.info(f"Batch Size: {self.batch_size}")
        logger.info(f"Batch Timeout: {self.batch_timeout_seconds}s")
        logger.info("=" * 60)
        
        batch = []
        last_batch_time = time.time()
        
        try:
            for event_dict in self.kafka_consumer.consume():
                if not self.running:
                    break
                
                if max_events and self.events_processed >= max_events:
                    logger.info(f"Reached max events ({max_events}), stopping...")
                    break
                
                try:
                    # event_dict is already deserialized by consume()
                    batch.append(event_dict)
                    
                    # Check if batch is full or timeout reached
                    batch_full = len(batch) >= self.batch_size
                    batch_timeout = (time.time() - last_batch_time) >= self.batch_timeout_seconds
                    
                    if batch_full or batch_timeout:
                        # Process batch
                        success_count = 0
                        for evt_dict in batch:
                            # Convert dict to EventEnvelope
                            event_envelope = EventEnvelope.model_validate(evt_dict)
                            if self.process_event(event_envelope):
                                success_count += 1
                                self.events_processed += 1
                            else:
                                self.events_failed += 1
                        
                        self.batches_written += 1
                        
                        logger.info(
                            f"📦 Batch {self.batches_written}: "
                            f"{success_count}/{len(batch)} events written to Neo4j "
                            f"(total: {self.events_processed} processed, {self.events_failed} failed)"
                        )
                        
                        # Reset batch
                        batch = []
                        last_batch_time = time.time()
                
                except Exception as e:
                    logger.error(f"❌ Error processing message: {e}")
                    self.events_failed += 1
        
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        
        finally:
            # Process remaining events in batch
            if batch:
                logger.info(f"Processing final batch of {len(batch)} events...")
                for evt in batch:
                    if self.process_event(evt):
                        self.events_processed += 1
                    else:
                        self.events_failed += 1
                self.batches_written += 1
            
            self._print_summary()
    
    def _print_summary(self):
        """Print processing summary."""
        logger.info("")
        logger.info("=" * 60)
        logger.info("📊 CONSUMER SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Events Processed: {self.events_processed}")
        logger.info(f"Events Failed: {self.events_failed}")
        logger.info(f"Batches Written: {self.batches_written}")
        logger.info(f"Success Rate: {self.events_processed / (self.events_processed + self.events_failed) * 100:.1f}%")
        logger.info("=" * 60)
        
        # Get Neo4j stats
        try:
            nodes = self.neo4j_writer.get_node_count()
            rels = self.neo4j_writer.get_relationship_count()
            logger.info(f"Neo4j Nodes: {nodes}")
            logger.info(f"Neo4j Relationships: {rels}")
            logger.info("=" * 60)
        except Exception as e:
            logger.warning(f"Could not get Neo4j stats: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False


def main():
    """Main entry point for consumer app."""
    parser = argparse.ArgumentParser(description="Fraud Ring Consumer: Kafka → Neo4j")
    
    # Kafka configuration
    parser.add_argument(
        "--kafka",
        type=str,
        default="localhost:9092",
        help="Kafka bootstrap servers (default: localhost:9092)"
    )
    parser.add_argument(
        "--topic",
        type=str,
        default="synthetic.events",
        help="Kafka topic to consume (default: synthetic.events)"
    )
    parser.add_argument(
        "--group",
        type=str,
        default="fraud-ring-consumer",
        help="Consumer group ID (default: fraud-ring-consumer)"
    )
    
    # Neo4j configuration
    parser.add_argument(
        "--neo4j-uri",
        type=str,
        default="bolt://localhost:7687",
        help="Neo4j URI (default: bolt://localhost:7687)"
    )
    parser.add_argument(
        "--neo4j-user",
        type=str,
        default="neo4j",
        help="Neo4j username (default: neo4j)"
    )
    parser.add_argument(
        "--neo4j-password",
        type=str,
        default="fraudpassword",
        help="Neo4j password (default: fraudpassword)"
    )
    
    # Processing configuration
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Batch size for Neo4j writes (default: 10)"
    )
    parser.add_argument(
        "--batch-timeout",
        type=float,
        default=5.0,
        help="Batch timeout in seconds (default: 5.0)"
    )
    parser.add_argument(
        "--max-events",
        type=int,
        default=None,
        help="Maximum events to process (default: infinite)"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🎯 FRAUD RING CONSUMER")
    print("=" * 60)
    print(f"Kafka: {args.kafka}")
    print(f"Topic: {args.topic}")
    print(f"Neo4j: {args.neo4j_uri}")
    print(f"Batch Size: {args.batch_size}")
    print("=" * 60)
    
    consumer = FraudRingConsumer(
        kafka_bootstrap_servers=args.kafka,
        kafka_topic=args.topic,
        kafka_group_id=args.group,
        neo4j_uri=args.neo4j_uri,
        neo4j_username=args.neo4j_user,
        neo4j_password=args.neo4j_password,
        batch_size=args.batch_size,
        batch_timeout_seconds=args.batch_timeout
    )
    
    try:
        consumer.connect()
        consumer.run(max_events=args.max_events)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        consumer.close()
    
    print("\n" + "=" * 60)
    print("✅ CONSUMER STOPPED")
    print("=" * 60)


if __name__ == "__main__":
    main()