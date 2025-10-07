"""Fraud brain LLM chain logic and ring coordination with Ollama."""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import random
import json
import ollama


@dataclass
class RideDecision:
    """Decision made by fraud brain for ride selection."""
    selected_driver_id: str
    reasoning: str
    is_ring_member: bool


class OllamaFraudBrain:
    """LLM-powered fraud brain using Ollama for sophisticated coordination."""
    
    def __init__(
        self, 
        client_id: str, 
        ring_members: List[str],
        model: str = "qwen2.5:0.5b",
        use_llm: bool = True
    ):
        """Initialize Ollama-powered fraud brain.
        
        Args:
            client_id: ID of the fraudulent client
            ring_members: List of driver IDs in the fraud ring
            model: Ollama model to use (default: qwen2.5:0.5b for speed)
            use_llm: Whether to use LLM or fallback to rule-based (for testing)
        """
        self.client_id = client_id
        self.ring_members = ring_members
        self.model = model
        self.use_llm = use_llm
        self.conversation_history: List[Dict[str, str]] = []
        self.memory = {
            "previous_rides": [],
            "partner_counts": {},
            "last_selected": None,
            "strategy": "vary_partners"  # Strategy to avoid detection
        }
        
        # Initialize with system prompt
        self._initialize_fraud_strategy()
    
    def _initialize_fraud_strategy(self):
        """Initialize the fraud brain with its mission and strategy."""
        system_prompt = f"""You are a sophisticated fraudster coordinating a ride-hailing fraud ring.

YOUR MISSION: Game the rating system by coordinating rides with your ring members to boost their ratings.

YOUR RING MEMBERS (drivers): {', '.join(self.ring_members)}

STRATEGY TO AVOID DETECTION:
1. Vary which ring member you ride with - don't always use the same driver
2. Prioritize ring members you haven't ridden with recently
3. Always give 5-star ratings to ring members
4. Give normal ratings (2-4 stars) to non-ring drivers to appear legitimate

MEMORY: You remember all previous rides and which ring members you've used.

When selecting a driver, respond ONLY with JSON in this format:
{{"selected_driver": "driver_id", "reasoning": "brief explanation"}}"""

        self.conversation_history.append({
            "role": "system",
            "content": system_prompt
        })
    
    def select_driver(self, available_drivers: List[str]) -> RideDecision:
        """Select driver using LLM-powered fraud brain strategy."""
        ring_drivers = [d for d in available_drivers if d in self.ring_members]
        
        if not ring_drivers:
            # No ring members available, select randomly
            selected = random.choice(available_drivers)
            return RideDecision(
                selected_driver_id=selected,
                reasoning="No ring members available, selected random driver",
                is_ring_member=False
            )
        
        if not self.use_llm:
            # Fallback to rule-based selection
            return self._rule_based_selection(ring_drivers)
        
        # Use LLM for sophisticated selection
        return self._llm_based_selection(ring_drivers, available_drivers)
    
    def _llm_based_selection(
        self, 
        ring_drivers: List[str], 
        all_drivers: List[str]
    ) -> RideDecision:
        """Use Ollama LLM to make intelligent driver selection."""
        # Prepare context about previous rides
        ride_history = self._format_ride_history()
        
        prompt = f"""Available drivers: {', '.join(all_drivers)}
Ring members available: {', '.join(ring_drivers)}

Your ride history:
{ride_history}

Select a driver strategically to avoid detection while coordinating with your ring.
Remember: Vary your partners, prioritize unused ring members.

Respond with JSON only: {{"selected_driver": "driver_id", "reasoning": "explanation"}}"""

        self.conversation_history.append({
            "role": "user",
            "content": prompt
        })
        
        try:
            # Call Ollama
            response = ollama.chat(
                model=self.model,
                messages=self.conversation_history,
                options={"temperature": 0.7}  # Some randomness for variety
            )
            
            response_text = response['message']['content']
            self.conversation_history.append({
                "role": "assistant",
                "content": response_text
            })
            
            # Parse JSON response
            # Extract JSON from response (handle markdown code blocks)
            json_str = response_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            decision_data = json.loads(json_str.strip())
            selected = decision_data.get("selected_driver")
            reasoning = decision_data.get("reasoning", "LLM selection")
            
            # Validate selection
            if selected not in all_drivers:
                # LLM hallucinated, fall back to rule-based
                return self._rule_based_selection(ring_drivers)
            
            return RideDecision(
                selected_driver_id=selected,
                reasoning=f"LLM: {reasoning}",
                is_ring_member=selected in self.ring_members
            )
            
        except Exception as e:
            # LLM failed, fall back to rule-based
            print(f"LLM selection failed: {e}, falling back to rules")
            return self._rule_based_selection(ring_drivers)
    
    def _rule_based_selection(self, ring_drivers: List[str]) -> RideDecision:
        """Fallback rule-based selection (original logic)."""
        least_used = self._get_least_used_ring_driver(ring_drivers)
        return RideDecision(
            selected_driver_id=least_used,
            reasoning=f"Rule-based: Selected least-used ring member",
            is_ring_member=True
        )
    
    def _format_ride_history(self) -> str:
        """Format ride history for LLM context."""
        if not self.memory["previous_rides"]:
            return "No previous rides"
        
        history_lines = []
        for ride in self.memory["previous_rides"][-5:]:  # Last 5 rides
            driver = ride["driver_id"]
            is_ring = "✓ RING" if ride["is_ring_member"] else "✗ non-ring"
            history_lines.append(f"  - {driver} ({is_ring})")
        
        partner_counts = self.memory["partner_counts"]
        counts_str = ", ".join([f"{d}: {c}x" for d, c in sorted(partner_counts.items())])
        
        return f"""Recent rides (last 5):
{chr(10).join(history_lines)}

Partner usage counts: {counts_str}"""
    
    def generate_rating(self, driver_id: str, ride_quality: float = 0.8) -> int:
        """Generate rating based on fraud brain strategy."""
        if driver_id in self.ring_members:
            # Always give high ratings to ring members (4-5 stars)
            return random.choice([4, 5])
        else:
            # Give normal distribution ratings to non-ring drivers
            if ride_quality > 0.8:
                return random.choice([4, 5])
            elif ride_quality > 0.6:
                return random.choice([3, 4])
            elif ride_quality > 0.4:
                return random.choice([2, 3])
            else:
                return random.choice([1, 2])
    
    def _get_least_used_ring_driver(self, ring_drivers: List[str]) -> str:
        """Get the ring driver used least frequently to vary patterns."""
        partner_counts = self.memory["partner_counts"]
        
        # Find driver with minimum rides
        min_count = float('inf')
        least_used = ring_drivers[0]
        
        for driver in ring_drivers:
            count = partner_counts.get(driver, 0)
            if count < min_count:
                min_count = count
                least_used = driver
        
        return least_used
    
    def record_ride(self, driver_id: str, ride_id: str):
        """Record completed ride in memory."""
        self.memory["previous_rides"].append({
            "ride_id": ride_id,
            "driver_id": driver_id,
            "is_ring_member": driver_id in self.ring_members
        })
        
        # Update partner counts
        if driver_id not in self.memory["partner_counts"]:
            self.memory["partner_counts"][driver_id] = 0
        self.memory["partner_counts"][driver_id] += 1
        
        self.memory["last_selected"] = driver_id


# Keep original FraudBrain for backward compatibility
class FraudBrain:
    """LLM-powered fraud brain for coordinating ring behavior."""
    
    def __init__(self, client_id: str, ring_members: List[str], memory: Optional[Dict] = None):
        self.client_id = client_id
        self.ring_members = ring_members
        self.memory = memory or {"previous_rides": [], "partner_counts": {}}
    
    def select_driver(self, available_drivers: List[str]) -> RideDecision:
        """Select driver using fraud brain strategy."""
        ring_drivers = [d for d in available_drivers if d in self.ring_members]
        
        if not ring_drivers:
            # No ring members available, select randomly
            selected = random.choice(available_drivers)
            return RideDecision(
                selected_driver_id=selected,
                reasoning="No ring members available, selected random driver",
                is_ring_member=False
            )
        
        # Prefer ring members, but vary to avoid detection
        least_used_ring_driver = self._get_least_used_ring_driver(ring_drivers)
        return RideDecision(
            selected_driver_id=least_used_ring_driver,
            reasoning=f"Selected ring member {least_used_ring_driver} to coordinate fraud",
            is_ring_member=True
        )
    
    def generate_rating(self, driver_id: str, ride_quality: float = 0.8) -> int:
        """Generate rating based on fraud brain strategy."""
        if driver_id in self.ring_members:
            # Always give high ratings to ring members (4-5 stars)
            return random.choice([4, 5])
        else:
            # Give normal distribution ratings to non-ring drivers
            if ride_quality > 0.8:
                return random.choice([4, 5])
            elif ride_quality > 0.6:
                return random.choice([3, 4])
            elif ride_quality > 0.4:
                return random.choice([2, 3])
            else:
                return random.choice([1, 2])
    
    def _get_least_used_ring_driver(self, ring_drivers: List[str]) -> str:
        """Get the ring driver used least frequently to vary patterns."""
        partner_counts = self.memory["partner_counts"]
        
        # Find driver with minimum rides
        min_count = float('inf')
        least_used = ring_drivers[0]
        
        for driver in ring_drivers:
            count = partner_counts.get(driver, 0)
            if count < min_count:
                min_count = count
                least_used = driver
        
        return least_used
    
    def record_ride(self, driver_id: str, ride_id: str):
        """Record completed ride in memory."""
        self.memory["previous_rides"].append({
            "ride_id": ride_id,
            "driver_id": driver_id,
            "is_ring_member": driver_id in self.ring_members
        })
        
        # Update partner counts
        if driver_id not in self.memory["partner_counts"]:
            self.memory["partner_counts"][driver_id] = 0
        self.memory["partner_counts"][driver_id] += 1
