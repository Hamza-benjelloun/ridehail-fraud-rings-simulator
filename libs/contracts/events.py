"""Event envelope schemas for Kafka streaming."""
from pydantic import BaseModel, Field
from typing import Any, Dict, Union
from datetime import datetime
from enum import Enum
from uuid import uuid4


class EventType(str, Enum):
    """Event type enumeration."""
    CLIENT_BOOK_RIDE = "CLIENT_BOOK_RIDE"
    CLIENT_CANCEL_RIDE = "CLIENT_CANCEL_RIDE"
    DRIVER_ACCEPT_REQUEST = "DRIVER_ACCEPT_REQUEST"
    DRIVER_CANCEL_REQUEST = "DRIVER_CANCEL_REQUEST"
    DRIVER_RATING = "DRIVER_RATING"


class ClientBookRidePayload(BaseModel):
    """Payload for client book ride action."""
    client_id: str
    ride_id: str
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float


class ClientCancelRidePayload(BaseModel):
    """Payload for client cancel ride action."""
    client_id: str
    ride_id: str
    reason: str


class DriverAcceptRequestPayload(BaseModel):
    """Payload for driver accept request action."""
    driver_id: str
    ride_id: str
    estimated_arrival_minutes: int


class DriverCancelRequestPayload(BaseModel):
    """Payload for driver cancel request action."""
    driver_id: str
    ride_id: str
    reason: str


class DriverRatingPayload(BaseModel):
    """Payload for driver rating action."""
    driver_id: str
    ride_id: str
    client_id: str
    rating_score: int = Field(..., ge=1, le=5, description="Rating from 1-5 stars")


EventPayload = Union[
    ClientBookRidePayload,
    ClientCancelRidePayload,
    DriverAcceptRequestPayload,
    DriverCancelRequestPayload,
    DriverRatingPayload
]


class EventEnvelope(BaseModel):
    """Event envelope for Kafka streaming."""
    event_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique event identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    event_type: EventType = Field(..., description="Type of event")
    payload: EventPayload = Field(..., description="Event payload data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")