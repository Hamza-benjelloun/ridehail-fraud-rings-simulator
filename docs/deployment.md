# Deployment Guide

## Infrastructure Requirements
- Kafka cluster with `synthetic.events` topic
- Neo4j database with graph algorithms plugins
- Spark cluster for structured streaming processing

## Scaling Considerations
- Partition Kafka topic by actor_id for parallel processing
- Use Neo4j batch writes for high-throughput graph updates
- Configure Spark checkpointing for fault tolerance

## Monitoring
- Track event processing latency and throughput
- Monitor Neo4j query performance for fraud detection
- Alert on fraud ring detection confidence thresholds
