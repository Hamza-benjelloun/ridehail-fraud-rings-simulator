#!/bin/bash
# Create Kafka topics for fraud ring event streaming

set -e

echo "Waiting for Kafka to be ready..."
sleep 10

echo "Creating Kafka topics..."

# Main event topic - partitioned for scalability
kafka-topics --bootstrap-server localhost:9092 \
  --create --if-not-exists \
  --topic synthetic.events \
  --partitions 3 \
  --replication-factor 1 \
  --config retention.ms=604800000 \
  --config segment.ms=3600000

# Fraud detection results topic
kafka-topics --bootstrap-server localhost:9092 \
  --create --if-not-exists \
  --topic fraud.detections \
  --partitions 1 \
  --replication-factor 1 \
  --config retention.ms=604800000

# Dead letter queue for failed events
kafka-topics --bootstrap-server localhost:9092 \
  --create --if-not-exists \
  --topic dlq.events \
  --partitions 1 \
  --replication-factor 1

echo "Topics created successfully!"
echo "Listing all topics:"
kafka-topics --bootstrap-server localhost:9092 --list

echo ""
echo "Topic details:"
kafka-topics --bootstrap-server localhost:9092 --describe --topic synthetic.events
kafka-topics --bootstrap-server localhost:9092 --describe --topic fraud.detections
