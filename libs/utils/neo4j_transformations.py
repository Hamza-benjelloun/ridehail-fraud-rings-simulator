"""Transform events into Neo4j Cypher queries for graph persistence.

This module converts streaming events (CLIENT_BOOK_RIDE, DRIVER_ACCEPT_REQUEST, etc.)
into Cypher queries that create nodes and relationships in Neo4j.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from libs.contracts.events import (
    EventEnvelope, EventType,
    ClientBookRidePayload, DriverAcceptRequestPayload,
    DriverRatingPayload
)


@dataclass
class CypherQuery:
    """Represents a Cypher query with parameters."""
    cypher: str
    parameters: Dict[str, Any]


@dataclass
class NodeCreation:
    """Represents a node creation operation."""
    label: str
    properties: Dict[str, Any]


@dataclass
class RelationshipCreation:
    """Represents a relationship creation operation."""
    from_node: str
    to_node: str
    rel_type: str
    properties: Dict[str, Any]


class EventToGraphTransformer:
    """Transform events into Neo4j Cypher queries."""
    
    def __init__(self):
        """Initialize transformer."""
        pass
    
    def transform(self, event: EventEnvelope) -> List[CypherQuery]:
        """Transform an event into a list of Cypher queries.
        
        Args:
            event: Event envelope containing event type and payload
            
        Returns:
            List of Cypher queries to execute in Neo4j
        """
        if event.event_type == EventType.CLIENT_BOOK_RIDE:
            return self._transform_client_book_ride(event)
        elif event.event_type == EventType.DRIVER_ACCEPT_REQUEST:
            return self._transform_driver_accept_request(event)
        elif event.event_type == EventType.DRIVER_RATING:
            return self._transform_driver_rating(event)
        else:
            return []
    
    def _transform_client_book_ride(self, event: EventEnvelope) -> List[CypherQuery]:
        """Transform CLIENT_BOOK_RIDE event into Cypher queries."""
        payload: ClientBookRidePayload = event.payload
        metadata = event.metadata or {}
        
        queries = []
        
        # 1. Create/merge Client node
        client_query = self.create_client_node(
            client_id=payload.client_id,
            device_id=None,  # Not in payload, would come from actor factory
            metadata=metadata
        )
        queries.append(client_query)
        
        # 2. Create Ride node
        ride_query = self.create_ride_node(
            ride_id=payload.ride_id,
            start_lat=payload.start_lat,
            start_lng=payload.start_lng,
            end_lat=payload.end_lat,
            end_lng=payload.end_lng,
            timestamp=event.timestamp
        )
        queries.append(ride_query)
        
        # 3. Create REQUESTED relationship
        requested_query = self.create_requested_relationship(
            client_id=payload.client_id,
            ride_id=payload.ride_id,
            timestamp=event.timestamp
        )
        queries.append(requested_query)
        
        return queries
    
    def _transform_driver_accept_request(self, event: EventEnvelope) -> List[CypherQuery]:
        """Transform DRIVER_ACCEPT_REQUEST event into Cypher queries."""
        payload: DriverAcceptRequestPayload = event.payload
        metadata = event.metadata or {}
        
        queries = []
        
        # 1. Create/merge Driver node
        driver_query = self.create_driver_node(
            driver_id=payload.driver_id,
            device_id=None,
            metadata=metadata
        )
        queries.append(driver_query)
        
        # 2. Create ACCEPTED relationship
        accepted_query = self.create_accepted_relationship(
            driver_id=payload.driver_id,
            ride_id=payload.ride_id,
            estimated_arrival=payload.estimated_arrival_minutes,
            timestamp=event.timestamp
        )
        queries.append(accepted_query)
        
        return queries
    
    def _transform_driver_rating(self, event: EventEnvelope) -> List[CypherQuery]:
        """Transform DRIVER_RATING event into Cypher queries."""
        payload: DriverRatingPayload = event.payload
        metadata = event.metadata or {}
        
        queries = []
        
        # Create RATED relationship
        rated_query = self.create_rated_relationship(
            client_id=payload.client_id,
            driver_id=payload.driver_id,
            ride_id=payload.ride_id,
            rating_score=payload.rating_score,
            timestamp=event.timestamp,
            is_fraud_rating=metadata.get("is_fraud_rating", False)
        )
        queries.append(rated_query)
        
        return queries
    
    def create_client_node(
        self,
        client_id: str,
        device_id: Optional[str],
        metadata: Dict[str, Any]
    ) -> CypherQuery:
        """Generate Cypher to create/merge a Client node."""
        cypher = """
        MERGE (c:Client {id: $client_id})
        ON CREATE SET
            c.name = $name,
            c.created_at = datetime($timestamp),
            c.ring_id = $ring_id
        ON MATCH SET
            c.updated_at = datetime($timestamp),
            c.ring_id = coalesce(c.ring_id, $ring_id)
        RETURN c
        """
        
        # Generate a name from client_id if not provided
        client_name = metadata.get("name", f"Client-{client_id[-8:]}")
        
        parameters = {
            "client_id": client_id,
            "name": client_name,
            "timestamp": datetime.now().isoformat(),
            "ring_id": metadata.get("ring_id")
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
    
    def create_driver_node(
        self,
        driver_id: str,
        device_id: Optional[str],
        metadata: Dict[str, Any]
    ) -> CypherQuery:
        """Generate Cypher to create/merge a Driver node."""
        cypher = """
        MERGE (d:Driver {id: $driver_id})
        ON CREATE SET
            d.name = $name,
            d.created_at = datetime($timestamp),
            d.ring_id = $ring_id
        ON MATCH SET
            d.updated_at = datetime($timestamp),
            d.ring_id = coalesce(d.ring_id, $ring_id)
        RETURN d
        """
        
        # Generate a name from driver_id if not provided
        driver_name = metadata.get("name", f"Driver-{driver_id[-8:]}")
        
        parameters = {
            "driver_id": driver_id,
            "name": driver_name,
            "timestamp": datetime.now().isoformat(),
            "ring_id": metadata.get("ring_id")
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
    
    def create_ride_node(
        self,
        ride_id: str,
        start_lat: float,
        start_lng: float,
        end_lat: float,
        end_lng: float,
        timestamp: datetime
    ) -> CypherQuery:
        """Generate Cypher to create a Ride node."""
        cypher = """
        CREATE (r:Ride {
            id: $ride_id,
            start_lat: $start_lat,
            start_lng: $start_lng,
            end_lat: $end_lat,
            end_lng: $end_lng,
            timestamp: datetime($timestamp),
            created_at: datetime($timestamp)
        })
        RETURN r
        """
        
        parameters = {
            "ride_id": ride_id,
            "start_lat": start_lat,
            "start_lng": start_lng,
            "end_lat": end_lat,
            "end_lng": end_lng,
            "timestamp": timestamp.isoformat()
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
    
    def create_requested_relationship(
        self,
        client_id: str,
        ride_id: str,
        timestamp: datetime
    ) -> CypherQuery:
        """Generate Cypher to create REQUESTED relationship."""
        cypher = """
        MATCH (c:Client {id: $client_id})
        MATCH (r:Ride {id: $ride_id})
        CREATE (c)-[req:REQUESTED {
            timestamp: datetime($timestamp)
        }]->(r)
        RETURN req
        """
        
        parameters = {
            "client_id": client_id,
            "ride_id": ride_id,
            "timestamp": timestamp.isoformat()
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
    
    def create_accepted_relationship(
        self,
        driver_id: str,
        ride_id: str,
        estimated_arrival: int,
        timestamp: datetime
    ) -> CypherQuery:
        """Generate Cypher to create ACCEPTED relationship."""
        cypher = """
        MATCH (d:Driver {id: $driver_id})
        MATCH (r:Ride {id: $ride_id})
        CREATE (d)-[acc:ACCEPTED {
            timestamp: datetime($timestamp),
            estimated_arrival_minutes: $estimated_arrival
        }]->(r)
        RETURN acc
        """
        
        parameters = {
            "driver_id": driver_id,
            "ride_id": ride_id,
            "estimated_arrival": estimated_arrival,
            "timestamp": timestamp.isoformat()
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
    
    def create_rated_relationship(
        self,
        client_id: str,
        driver_id: str,
        ride_id: str,
        rating_score: int,
        timestamp: datetime,
        is_fraud_rating: bool = False
    ) -> CypherQuery:
        """Generate Cypher to create RATED relationship."""
        cypher = """
        MATCH (c:Client {id: $client_id})
        MATCH (d:Driver {id: $driver_id})
        MATCH (r:Ride {id: $ride_id})
        CREATE (c)-[rated:RATED {
            timestamp: datetime($timestamp),
            rating_score: $rating_score,
            is_fraud_rating: $is_fraud_rating
        }]->(d)
        RETURN rated
        """
        
        parameters = {
            "client_id": client_id,
            "driver_id": driver_id,
            "ride_id": ride_id,
            "rating_score": rating_score,
            "timestamp": timestamp.isoformat(),
            "is_fraud_rating": is_fraud_rating
        }
        
        return CypherQuery(cypher=cypher, parameters=parameters)
