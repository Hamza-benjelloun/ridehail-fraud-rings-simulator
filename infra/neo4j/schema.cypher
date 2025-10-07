// Neo4j Graph Schema for Fraud Ring Detection
// This script initializes constraints, indexes, and sample data

// ============================================
// CONSTRAINTS - Ensure data integrity
// ============================================

// Client node constraints
CREATE CONSTRAINT client_id_unique IF NOT EXISTS
FOR (c:Client) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT client_device_unique IF NOT EXISTS
FOR (c:Client) REQUIRE c.device_id IS UNIQUE;

// Driver node constraints
CREATE CONSTRAINT driver_id_unique IF NOT EXISTS
FOR (d:Driver) REQUIRE d.id IS UNIQUE;

CREATE CONSTRAINT driver_device_unique IF NOT EXISTS
FOR (d:Driver) REQUIRE d.device_id IS UNIQUE;

// Ride node constraints
CREATE CONSTRAINT ride_id_unique IF NOT EXISTS
FOR (r:Ride) REQUIRE r.ride_id IS UNIQUE;

// FraudRing node constraints
CREATE CONSTRAINT ring_id_unique IF NOT EXISTS
FOR (fr:FraudRing) REQUIRE fr.ring_id IS UNIQUE;

// ============================================
// INDEXES - Optimize query performance
// ============================================

// Index on client properties for fast lookups
CREATE INDEX client_name_idx IF NOT EXISTS
FOR (c:Client) ON (c.name);

CREATE INDEX client_ring_idx IF NOT EXISTS
FOR (c:Client) ON (c.ring_id);

// Index on driver properties
CREATE INDEX driver_name_idx IF NOT EXISTS
FOR (d:Driver) ON (d.name);

CREATE INDEX driver_ring_idx IF NOT EXISTS
FOR (d:Driver) ON (c.ring_id);

// Index on ride properties
CREATE INDEX ride_timestamp_idx IF NOT EXISTS
FOR (r:Ride) ON (r.created_at);

CREATE INDEX ride_status_idx IF NOT EXISTS
FOR (r:Ride) ON (r.status);

// Index on rating properties
CREATE INDEX rating_timestamp_idx IF NOT EXISTS
FOR (rt:Rating) ON (rt.timestamp);

CREATE INDEX rating_score_idx IF NOT EXISTS
FOR (rt:Rating) ON (rt.score);

// ============================================
// FULL-TEXT INDEXES - For text search
// ============================================

CREATE FULLTEXT INDEX client_search_idx IF NOT EXISTS
FOR (c:Client) ON EACH [c.name, c.device_id];

CREATE FULLTEXT INDEX driver_search_idx IF NOT EXISTS
FOR (d:Driver) ON EACH [d.name, d.device_id];

// ============================================
// SAMPLE QUERY PATTERNS (commented out)
// ============================================

// Find all rides for a client
// MATCH (c:Client {id: 'c1'})-[:BOOKED]->(r:Ride)<-[:ACCEPTED]-(d:Driver)
// RETURN c, r, d;

// Find fraud ring patterns (dense bipartite graph)
// MATCH (c:Client)-[:BOOKED]->(r:Ride)<-[:ACCEPTED]-(d:Driver)
// WITH c, d, count(r) as ride_count
// WHERE ride_count > 3
// RETURN c, d, ride_count
// ORDER BY ride_count DESC;

// Find high-rating clusters
// MATCH (c:Client)-[rating:RATED]->(d:Driver)
// WHERE rating.score >= 4
// WITH c, d, avg(rating.score) as avg_score, count(rating) as rating_count
// WHERE rating_count >= 3 AND avg_score >= 4.5
// RETURN c, d, avg_score, rating_count;
