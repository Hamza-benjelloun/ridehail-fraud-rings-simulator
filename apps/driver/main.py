"""Why: Emit NORMAL and FRAUD_RING ride events to Kafka synthetic.events topic.

Event Generator with Ollama-powered fraud brain for sophisticated ring coordination.
"""
import argparse
import time
import random
from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from faker import Faker

from libs.contracts.actors import Client, Driver
from libs.contracts.rides import Ride, Position, RideStatus
from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload,
    DriverRatingPayload
)
from libs.utils.actor_factory import ActorFactory
from libs.utils.kafka_io import KafkaProducerWrapper

fake = Faker()


class RideEventGenerator:
    """Generate synthetic ride events with fraud ring coordination."""
    
    def __init__(
        self,
        kafka_bootstrap_servers: str = "localhost:9092",
        kafka_topic: str = "synthetic.events",
        use_llm: bool = True,
        llm_model: str = "gpt-oss:20b"
    ):
        """Initialize event generator.
        
        Args:
            kafka_bootstrap_servers: Kafka bootstrap servers
            kafka_topic: Topic to publish events to
            use_llm: Whether to use LLM for fraud brain
            llm_model: Ollama model to use
        """
        self.kafka_producer = KafkaProducerWrapper(
            bootstrap_servers=kafka_bootstrap_servers,
            topic=kafka_topic
        )
        self.actor_factory = ActorFactory(use_llm=use_llm, llm_model=llm_model)
        self.clients: List[Client] = []
        self.drivers: List[Driver] = []
        self.active_rides: dict = {}
        
    def initialize_population(
        self,
        num_clients: int = 100,
        num_drivers: int = 50,
        num_fraud_rings: int = 3
    ):
        """Initialize population of clients and drivers."""
        print(f"🎭 Creating population:")
        print(f"   - {num_clients} clients")
        print(f"   - {num_drivers} drivers")
        print(f"   - {num_fraud_rings} fraud rings (5x5 each)")
        
        self.clients, self.drivers, fraud_rings = self.actor_factory.create_population(
            total_clients=num_clients,
            total_drivers=num_drivers,
            num_fraud_rings=num_fraud_rings
        )
        
        print(f"✅ Population created:")
        print(f"   - {len(self.clients)} total clients")
        print(f"   - {len(self.drivers)} total drivers")
        print(f"   - {len(fraud_rings)} fraud rings")
        print(f"   - {sum(1 for c in self.clients if c.ring_id)} fraudulent clients")
        print(f"   - {sum(1 for d in self.drivers if d.ring_id)} fraudulent drivers")
    
    def generate_random_position(self) -> Position:
        """Generate random position (San Francisco area)."""
        return Position(
            lat=37.7749 + random.uniform(-0.1, 0.1),
            lng=-122.4194 + random.uniform(-0.1, 0.1),
            address=fake.address()
        )
    
    def generate_ride_request(self) -> Optional[EventEnvelope]:
        """Generate a ride request from a random client."""
        if not self.clients:
            return None
        
        client = random.choice(self.clients)
        ride_id = f"ride_{uuid4().hex[:12]}"
        
        start_pos = self.generate_random_position()
        end_pos = self.generate_random_position()
        
        payload = ClientBookRidePayload(
            client_id=client.id,
            ride_id=ride_id,
            start_lat=start_pos.lat,
            start_lng=start_pos.lng,
            end_lat=end_pos.lat,
            end_lng=end_pos.lng
        )
        
        # Store ride info
        self.active_rides[ride_id] = {
            "client_id": client.id,
            "start_pos": start_pos,
            "end_pos": end_pos,
            "status": "requested",
            "driver_id": None
        }
        
        return EventEnvelope(
            event_type=EventType.CLIENT_BOOK_RIDE,
            payload=payload,
            metadata={
                "scenario": "FRAUD_RING" if client.ring_id else "NORMAL",
                "ring_id": client.ring_id
            }
        )
    
    def generate_driver_accept(self, ride_id: str) -> Optional[EventEnvelope]:
        """Generate driver acceptance for a ride."""
        if ride_id not in self.active_rides:
            return None
        
        ride_info = self.active_rides[ride_id]
        client_id = ride_info["client_id"]
        
        # Check if client is fraudulent
        fraud_brain = self.actor_factory.get_fraud_brain(client_id)
        
        if fraud_brain:
            # Fraud client - use LLM to select driver
            available_drivers = [d.id for d in self.drivers]
            decision = fraud_brain.select_driver(available_drivers)
            
            # Find the selected driver
            driver = next((d for d in self.drivers if d.id == decision.selected_driver_id), None)
            if not driver:
                driver = random.choice(self.drivers)
            
            print(f"🧠 Fraud brain selected: {driver.id} - {decision.reasoning}")
        else:
            # Normal client - random driver
            driver = random.choice(self.drivers)
        
        payload = DriverAcceptRequestPayload(
            driver_id=driver.id,
            ride_id=ride_id,
            estimated_arrival_minutes=random.randint(5, 15)
        )
        
        # Update ride info
        ride_info["driver_id"] = driver.id
        ride_info["status"] = "accepted"
        
        return EventEnvelope(
            event_type=EventType.DRIVER_ACCEPT_REQUEST,
            payload=payload,
            metadata={
                "ring_id": driver.ring_id,
                "is_ring_match": driver.ring_id and driver.ring_id == self._get_client_ring(client_id)
            }
        )
    
    def generate_rating(self, ride_id: str) -> Optional[EventEnvelope]:
        """Generate rating after ride completion."""
        if ride_id not in self.active_rides:
            return None
        
        ride_info = self.active_rides[ride_id]
        client_id = ride_info["client_id"]
        driver_id = ride_info["driver_id"]
        
        if not driver_id:
            return None
        
        # Check if client is fraudulent
        fraud_brain = self.actor_factory.get_fraud_brain(client_id)
        
        if fraud_brain:
            # Fraud client - use fraud brain to generate rating
            rating_score = fraud_brain.generate_rating(driver_id)
            fraud_brain.record_ride(driver_id, ride_id)
            print(f"⭐ Fraud rating: {rating_score} stars for {driver_id}")
        else:
            # Normal client - random rating
            rating_score = random.choices([1, 2, 3, 4, 5], weights=[5, 10, 20, 35, 30])[0]
        
        payload = DriverRatingPayload(
            driver_id=driver_id,
            ride_id=ride_id,
            client_id=client_id,
            rating_score=rating_score
        )
        
        # Clean up ride
        del self.active_rides[ride_id]
        
        return EventEnvelope(
            event_type=EventType.DRIVER_RATING,
            payload=payload,
            metadata={
                "is_fraud_rating": fraud_brain is not None
            }
        )
    
    def _get_client_ring(self, client_id: str) -> Optional[str]:
        """Get ring ID for a client."""
        client = next((c for c in self.clients if c.id == client_id), None)
        return client.ring_id if client else None
    
    def run(
        self,
        num_events: int = 100,
        events_per_second: float = 2.0,
        ride_completion_probability: float = 0.8
    ):
        """Run event generation loop.
        
        Args:
            num_events: Number of events to generate
            events_per_second: Rate of event generation
            ride_completion_probability: Probability a ride completes
        """
        print(f"\n🚀 Starting event generation:")
        print(f"   - Target: {num_events} events")
        print(f"   - Rate: {events_per_second} events/second")
        print(f"   - Completion rate: {ride_completion_probability*100}%")
        print()
        
        events_generated = 0
        rides_completed = 0
        
        while events_generated < num_events:
            # Generate ride request
            event = self.generate_ride_request()
            if event:
                self.kafka_producer.publish(event)
                events_generated += 1
                ride_id = event.payload.ride_id
                
                print(f"📝 [{events_generated}/{num_events}] Ride request: {ride_id}")
                
                # Simulate some time passing
                time.sleep(1.0 / events_per_second)
                
                # Driver accepts
                accept_event = self.generate_driver_accept(ride_id)
                if accept_event:
                    self.kafka_producer.publish(accept_event)
                    events_generated += 1
                    print(f"✅ [{events_generated}/{num_events}] Driver accepted: {ride_id}")
                    
                    # Simulate ride completion
                    if random.random() < ride_completion_probability:
                        time.sleep(1.0 / events_per_second)
                        
                        rating_event = self.generate_rating(ride_id)
                        if rating_event:
                            self.kafka_producer.publish(rating_event)
                            events_generated += 1
                            rides_completed += 1
                            print(f"⭐ [{events_generated}/{num_events}] Rating given: {ride_id}")
            
            time.sleep(1.0 / events_per_second)
        
        print(f"\n✨ Event generation complete!")
        print(f"   - Total events: {events_generated}")
        print(f"   - Rides completed: {rides_completed}")
        print(f"   - Fraud rings active: {len(self.actor_factory.fraud_rings)}")


def main():
    """Main entry point for event generator."""
    parser = argparse.ArgumentParser(description="Fraud Ring Event Generator")
    parser.add_argument(
        "--clients",
        type=int,
        default=1000,
        help="Number of clients to create (default: 100)"
    )
    parser.add_argument(
        "--drivers",
        type=int,
        default=1000,
        help="Number of drivers to create (default: 50)"
    )
    parser.add_argument(
        "--rings",
        type=int,
        default=3,
        help="Number of fraud rings to create (default: 3)"
    )
    parser.add_argument(
        "--events",
        type=int,
        default=1000,
        help="Number of events to generate (default: 100)"
    )
    parser.add_argument(
        "--rate",
        type=float,
        default=2.0,
        help="Events per second (default: 2.0)"
    )
    parser.add_argument(
        "--kafka",
        type=str,
        default="localhost:9092",
        help="Kafka bootstrap servers (default: localhost:9092)"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Disable LLM and use rule-based fraud brain"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-oss:20b",
        help="Ollama model to use (default: gpt-oss:20b)"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🎯 FRAUD RING EVENT GENERATOR")
    print("=" * 60)
    print(f"LLM Model: {args.model if not args.no_llm else 'Disabled (rule-based)'}")
    print(f"Kafka: {args.kafka}")
    print("=" * 60)
    
    generator = RideEventGenerator(
        kafka_bootstrap_servers=args.kafka,
        use_llm=not args.no_llm,
        llm_model=args.model
    )
    
    generator.initialize_population(
        num_clients=args.clients,
        num_drivers=args.drivers,
        num_fraud_rings=args.rings
    )
    
    generator.run(
        num_events=args.events,
        events_per_second=args.rate
    )
    
    print("\n" + "=" * 60)
    print("✅ GENERATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
