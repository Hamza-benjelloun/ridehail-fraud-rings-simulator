# Architecture Rules

- Maintain clean separation: `/apps` (services), `/libs` (shared), `/infra` (infrastructure)
- Event-driven architecture: all communication via Kafka events
- Graph-first thinking: model relationships explicitly in Neo4j
- Real-time constraints: optimize for streaming latency over batch throughput
