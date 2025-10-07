"""Ride object schemas and position data."""
from pydantic import BaseModel, Field, validator
from typing import Optional
from enum import Enum
from datetime import datetime


class Position(BaseModel):
    """Geographic position with coordinates."""
    lat: float = Field(..., description="Latitude coordinate")
    lng: float = Field(..., description="Longitude coordinate")
    address: Optional[str] = Field(None, description="Human readable address")
    
    @validator('lat')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v
    
    @validator('lng')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v


class RideStatus(str, Enum):
    """Ride status enumeration."""
    REQUESTED = "REQUESTED"
    ACCEPTED = "ACCEPTED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class Ride(BaseModel):
    """Ride object with positions and actor references."""
    ride_id: str = Field(..., description="Unique ride identifier")
    start_position: Position = Field(..., description="Pickup location")
    end_position: Position = Field(..., description="Dropoff location")
    client_id: str = Field(..., description="Client who booked the ride")
    driver_id: Optional[str] = Field(None, description="Driver assigned to ride")
    status: RideStatus = Field(RideStatus.REQUESTED, description="Current ride status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Ride creation timestamp")
    
    @validator('ride_id')
    def validate_ride_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("Ride ID cannot be empty")
        return v