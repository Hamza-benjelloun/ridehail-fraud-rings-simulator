"""Rating schemas for fraud detection patterns."""
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any
from datetime import datetime
from enum import Enum


class Rating(BaseModel):
    """Rating between actors after ride completion."""
    ride_id: str = Field(..., description="Ride this rating belongs to")
    from_actor_id: str = Field(..., description="Actor giving the rating")
    to_actor_id: str = Field(..., description="Actor receiving the rating")
    score: int = Field(..., ge=1, le=5, description="Rating score 1-5 stars")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Rating timestamp")
    comment: str = Field("", description="Optional rating comment")


class RatingPattern(BaseModel):
    """Statistical pattern of ratings between actor pairs."""
    actor_pair: tuple[str, str] = Field(..., description="Pair of actor IDs")
    avg_score: float = Field(..., description="Average rating score")
    count: int = Field(..., description="Number of ratings")
    std_deviation: float = Field(..., description="Standard deviation of scores")
    is_suspicious: bool = Field(False, description="Whether pattern is suspicious")
    
    @validator('avg_score')
    def validate_avg_score(cls, v):
        if not 1.0 <= v <= 5.0:
            raise ValueError("Average score must be between 1.0 and 5.0")
        return v


class FraudSignalType(str, Enum):
    """Types of fraud signals."""
    HIGH_RATING_CLUSTER = "HIGH_RATING_CLUSTER"
    BIPARTITE_DENSITY = "BIPARTITE_DENSITY"
    TEMPORAL_COORDINATION = "TEMPORAL_COORDINATION"
    FREQUENCY_ANOMALY = "FREQUENCY_ANOMALY"


class FraudSignal(BaseModel):
    """Signal indicating potential fraud behavior."""
    pattern_type: FraudSignalType = Field(..., description="Type of fraud pattern detected")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0.0-1.0")
    evidence: Dict[str, Any] = Field(..., description="Supporting evidence for the signal")
    actor_ids: List[str] = Field(..., description="Actors involved in the suspicious pattern")
    detected_at: datetime = Field(default_factory=datetime.utcnow, description="Detection timestamp")