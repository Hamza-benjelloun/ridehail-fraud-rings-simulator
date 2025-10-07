"""Actor schemas: Client and Driver with fraud brain capabilities."""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from uuid import UUID


class ActorMetadata(BaseModel):
    """Metadata for actors (name, etc.)."""
    name: str
    

class Client(BaseModel):
    """Client actor with optional fraud brain."""
    id: str = Field(..., description="Unique client identifier")
    device_id: str = Field(..., description="Device identifier")
    metadata: ActorMetadata
    fraud_brain: Optional[Dict[str, Any]] = Field(None, description="LLM chain config for fraud coordination")
    ring_id: Optional[str] = Field(None, description="Fraud ring membership")
    
    @validator('id')
    def validate_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("Client ID cannot be empty")
        return v


class Driver(BaseModel):
    """Driver actor."""
    id: str = Field(..., description="Unique driver identifier")
    device_id: str = Field(..., description="Device identifier")
    metadata: ActorMetadata
    ring_id: Optional[str] = Field(None, description="Fraud ring membership")
    
    @validator('id')
    def validate_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("Driver ID cannot be empty")
        return v


class FraudRing(BaseModel):
    """Fraud ring with 5x5 structure."""
    ring_id: str = Field(..., description="Unique ring identifier")
    client_ids: List[str] = Field(..., description="List of client IDs in ring")
    driver_ids: List[str] = Field(..., description="List of driver IDs in ring")
    
    @validator('client_ids')
    def validate_client_count(cls, v):
        if len(v) != 5:
            raise ValueError("Fraud ring must have exactly 5 clients")
        return v
    
    @validator('driver_ids')
    def validate_driver_count(cls, v):
        if len(v) != 5:
            raise ValueError("Fraud ring must have exactly 5 drivers")
        return v