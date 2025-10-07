"""Factory for creating clients and drivers with fraud rings."""
from typing import List, Tuple, Dict, Optional
from faker import Faker
import random
from uuid import uuid4

from libs.contracts.actors import Client, Driver, FraudRing, ActorMetadata
from libs.utils.fraud_brain import OllamaFraudBrain

fake = Faker()


class ActorFactory:
    """Factory for generating clients and drivers with fraud ring assignments."""
    
    def __init__(self, use_llm: bool = True, llm_model: str = "gpt-oss:20b"):
        """Initialize actor factory.
        
        Args:
            use_llm: Whether to use LLM for fraud brain (vs rule-based)
            llm_model: Ollama model to use for fraud brain (default: gpt-oss:20b)
        """
        self.use_llm = use_llm
        self.llm_model = llm_model
        self.fraud_rings: List[FraudRing] = []
        self.fraud_brains: Dict[str, OllamaFraudBrain] = {}
    
    def create_normal_client(self) -> Client:
        """Create a normal (non-fraudulent) client."""
        return Client(
            id=f"c_{uuid4().hex[:8]}",
            device_id=f"dev_{uuid4().hex[:12]}",
            metadata=ActorMetadata(name=fake.name())
        )
    
    def create_normal_driver(self) -> Driver:
        """Create a normal (non-fraudulent) driver."""
        return Driver(
            id=f"dr_{uuid4().hex[:8]}",
            device_id=f"dev_{uuid4().hex[:12]}",
            metadata=ActorMetadata(name=fake.name())
        )
    
    def create_fraud_ring(
        self, 
        ring_id: str = None,
        clients_per_ring: int = 5,
        drivers_per_ring: int = 5
    ) -> Tuple[List[Client], List[Driver], FraudRing]:
        """Create a complete fraud ring with clients and drivers.
        
        Args:
            ring_id: Optional ring ID (generated if not provided)
            clients_per_ring: Number of clients in ring (default 5)
            drivers_per_ring: Number of drivers in ring (default 5)
            
        Returns:
            Tuple of (clients, drivers, fraud_ring)
        """
        if ring_id is None:
            ring_id = f"ring_{uuid4().hex[:8]}"
        
        # Create drivers first
        drivers = []
        driver_ids = []
        for _ in range(drivers_per_ring):
            driver = Driver(
                id=f"dr_{uuid4().hex[:8]}",
                device_id=f"dev_{uuid4().hex[:12]}",
                metadata=ActorMetadata(name=fake.name()),
                ring_id=ring_id
            )
            drivers.append(driver)
            driver_ids.append(driver.id)
        
        # Create clients with fraud brains
        clients = []
        client_ids = []
        for _ in range(clients_per_ring):
            client_id = f"c_{uuid4().hex[:8]}"
            
            # Create fraud brain for this client
            fraud_brain = OllamaFraudBrain(
                client_id=client_id,
                ring_members=driver_ids,
                model=self.llm_model,
                use_llm=self.use_llm
            )
            
            # Store fraud brain for later use
            self.fraud_brains[client_id] = fraud_brain
            
            client = Client(
                id=client_id,
                device_id=f"dev_{uuid4().hex[:12]}",
                metadata=ActorMetadata(name=fake.name()),
                fraud_brain={
                    "model": self.llm_model,
                    "ring_members": driver_ids,
                    "strategy": "coordinate_ratings"
                },
                ring_id=ring_id
            )
            clients.append(client)
            client_ids.append(client.id)
        
        # Create fraud ring record
        fraud_ring = FraudRing(
            ring_id=ring_id,
            client_ids=client_ids,
            driver_ids=driver_ids
        )
        
        self.fraud_rings.append(fraud_ring)
        
        return clients, drivers, fraud_ring
    
    def create_population(
        self,
        total_clients: int = 100,
        total_drivers: int = 50,
        num_fraud_rings: int = 3
    ) -> Tuple[List[Client], List[Driver], List[FraudRing]]:
        """Create a complete population of clients and drivers with fraud rings.
        
        Args:
            total_clients: Total number of clients to create
            total_drivers: Total number of drivers to create
            num_fraud_rings: Number of fraud rings to create
            
        Returns:
            Tuple of (all_clients, all_drivers, fraud_rings)
        """
        all_clients = []
        all_drivers = []
        all_rings = []
        
        # Create fraud rings first
        fraud_clients_needed = num_fraud_rings * 5
        fraud_drivers_needed = num_fraud_rings * 5
        
        for i in range(num_fraud_rings):
            clients, drivers, ring = self.create_fraud_ring(
                ring_id=f"ring_{i+1:03d}"
            )
            all_clients.extend(clients)
            all_drivers.extend(drivers)
            all_rings.append(ring)
        
        # Create remaining normal clients
        normal_clients_needed = total_clients - fraud_clients_needed
        for _ in range(max(0, normal_clients_needed)):
            all_clients.append(self.create_normal_client())
        
        # Create remaining normal drivers
        normal_drivers_needed = total_drivers - fraud_drivers_needed
        for _ in range(max(0, normal_drivers_needed)):
            all_drivers.append(self.create_normal_driver())
        
        return all_clients, all_drivers, all_rings
    
    def get_fraud_brain(self, client_id: str) -> Optional[OllamaFraudBrain]:
        """Get fraud brain for a client if they have one.
        
        Args:
            client_id: Client ID to look up
            
        Returns:
            OllamaFraudBrain if client is fraudulent, None otherwise
        """
        return self.fraud_brains.get(client_id)
    
    def is_fraudulent_client(self, client_id: str) -> bool:
        """Check if a client is part of a fraud ring.
        
        Args:
            client_id: Client ID to check
            
        Returns:
            True if client is fraudulent, False otherwise
        """
        return client_id in self.fraud_brains


from typing import Optional
