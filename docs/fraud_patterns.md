# Fraud Patterns

This document describes the fraud patterns used in the simulation and how they can be detected.

## Legend 🎭

Throughout this document, we use emojis to represent different actors:

- 😊 **Normal Client** - Regular passenger using the app legitimately
- 👨‍✈️ **Normal Driver** - Regular driver providing genuine service
- 😈 **Fraudulent Client** - Client participating in a fraud ring
- 🚨 **Fraudulent Driver** - Driver participating in a fraud ring

## Ring Structure

A typical fraud ring consists of:
- **5 clients** × **5 drivers** = **25 actors per ring**
- Up to **3,125 possible ride pairings** per ring (5 × 5 × 125 rides)
- High rating exchange within ring members

```mermaid
graph TB
    subgraph "Fraud Ring Structure"
        subgraph Clients
            C1[😈 Client 1]
            C2[😈 Client 2]
            C3[😈 Client 3]
            C4[😈 Client 4]
            C5[😈 Client 5]
        end
        
        subgraph Drivers
            D1[🚨 Driver 1]
            D2[🚨 Driver 2]
            D3[🚨 Driver 3]
            D4[🚨 Driver 4]
            D5[🚨 Driver 5]
        end
        
        C1 -.->|5⭐| D1
        C1 -.->|5⭐| D2
        C2 -.->|5⭐| D2
        C2 -.->|5⭐| D3
        C3 -.->|5⭐| D3
        C3 -.->|5⭐| D4
        C4 -.->|5⭐| D4
        C4 -.->|5⭐| D5
        C5 -.->|5⭐| D5
        C5 -.->|5⭐| D1
    end
    
    style C1 fill:#ff9999
    style C2 fill:#ff9999
    style C3 fill:#ff9999
    style C4 fill:#ff9999
    style C5 fill:#ff9999
    style D1 fill:#99ccff
    style D2 fill:#99ccff
    style D3 fill:#99ccff
    style D4 fill:#99ccff
    style D5 fill:#99ccff
```

## Detection Signals

Multiple signals can indicate fraudulent behavior:

```mermaid
mindmap
  root((Fraud<br/>Detection<br/>Signals))
    Rating Patterns
      Always 5 stars
      Mutual high ratings
      No variation
      Suspiciously consistent
    Network Patterns
      Dense subgraphs
      Isolated clusters
      Bipartite structure
      High connectivity
    Temporal Patterns
      Coordinated timing
      Burst activities
      Regular intervals
      Synchronized rides
    Geographic Patterns
      Location clustering
      Short distances
      Repeated routes
      Circular patterns
    Behavioral Patterns
      Selective acceptance
      Cancellation patterns
      Avoid non-ring members
      Predictable choices
```

### 1. Rating Anomalies

Abnormally high ratings between specific actor pairs:

```mermaid
graph LR
    subgraph "Normal Rating Distribution"
        N1[😊 Client A] -->|3⭐| N2[👨‍✈️ Driver X]
        N1 -->|5⭐| N3[👨‍✈️ Driver Y]
        N1 -->|4⭐| N4[👨‍✈️ Driver Z]
        N5[😊 Client B] -->|4⭐| N2
        N5 -->|2⭐| N3
    end
    
    subgraph "Fraud Ring Rating Pattern"
        F1[😈 Client 1] -->|5⭐| F2[🚨 Driver 1]
        F1 -->|5⭐| F3[🚨 Driver 2]
        F1 -->|5⭐| F4[🚨 Driver 3]
        F5[😈 Client 2] -->|5⭐| F2
        F5 -->|5⭐| F3
        F5 -->|5⭐| F4
    end
    
    style F1 fill:#ff6b6b
    style F5 fill:#ff6b6b
    style F2 fill:#4dabf7
    style F3 fill:#4dabf7
    style F4 fill:#4dabf7
```

### 2. Temporal Clustering

Rides within fraud rings show coordinated timing:

```mermaid
gantt
    title Ride Timing Patterns
    dateFormat HH:mm
    axisFormat %H:%M
    
    section Normal Activity
    Random rides throughout day    :done, 09:00, 8h
    
    section Fraud Ring (Suspicious)
    Burst 1 - Morning coordination :crit, 09:00, 30m
    Burst 2 - Lunch coordination   :crit, 12:00, 30m
    Burst 3 - Evening coordination :crit, 18:00, 30m
```

### 3. Geographic Clustering

Pickup and dropoff locations cluster in specific areas:

```mermaid
graph TB
    subgraph "Normal Rides - Dispersed"
        N1[Ride 1: A → B<br/>10 km]
        N2[Ride 2: C → D<br/>15 km]
        N3[Ride 3: E → F<br/>8 km]
    end
    
    subgraph "Fraud Ring - Clustered"
        F1[Ride 1: X → Y<br/>2 km]
        F2[Ride 2: Y → X<br/>2 km]
        F3[Ride 3: X → Z<br/>1 km]
        F4[Ride 4: Z → X<br/>1 km]
        
        F1 --> F2
        F2 --> F3
        F3 --> F4
        F4 --> F1
    end
    
    style F1 fill:#ff6b6b
    style F2 fill:#ff6b6b
    style F3 fill:#ff6b6b
    style F4 fill:#ff6b6b
```

### 4. Coordinated Cancellation Patterns

Fraud ring members avoid non-ring drivers:

```mermaid
sequenceDiagram
    participant C as 😈 Ring Client
    participant A as 📱 App
    participant D1 as 👨‍✈️ Non-Ring Driver
    participant D2 as 🚨 Ring Driver
    
    C->>A: Request ride
    A->>D1: Notify driver
    D1->>A: Accept
    C->>A: ❌ Cancel (avoid non-ring)
    
    C->>A: Request ride again
    A->>D2: Notify driver
    Note over D2: Recognizes ring member
    D2->>A: Accept
    C->>A: ✅ Proceed with ride
    
    Note over C,D2: Complete ride + 5⭐ ratings
```

## Fraud Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Formation: Ring organizes
    Formation --> Coordination: Establish communication
    Coordination --> Operation: Begin fraudulent rides
    Operation --> Escalation: Increase frequency
    Escalation --> Detection: Patterns emerge
    Detection --> Investigation: Manual review
    Investigation --> Confirmed: Evidence gathered
    Investigation --> FalseAlarm: Legitimate activity
    Confirmed --> Action: Suspend accounts
    FalseAlarm --> Operation: Continue monitoring
    Action --> [*]
    
    note right of Detection
        Multiple signals trigger alert:
        - Rating anomalies
        - Network density
        - Temporal clustering
    end note
```

## Detection Algorithms

### Algorithm 1: Bipartite Density Analysis

Identifies dense client-driver subgraphs:

```mermaid
flowchart TD
    Start[Start Analysis] --> Extract[Extract Bipartite Graph<br/>Clients ↔ Drivers]
    Extract --> Compute[Compute Edge Density<br/>density = edges / max_possible]
    Compute --> Threshold{Density > 0.6?}
    Threshold -->|Yes| Suspect[Flag as Suspicious]
    Threshold -->|No| Normal[Mark as Normal]
    Suspect --> Score[Add to Fraud Score<br/>+40 points]
    Normal --> End[Continue]
    Score --> End
    
    style Suspect fill:#ff6b6b
    style Normal fill:#51cf66
```

### Algorithm 2: Rating Anomaly Detection

Detects abnormal rating patterns:

```mermaid
flowchart TD
    Start[Start Analysis] --> GetRatings[Get All Ratings<br/>for Actor Pair]
    GetRatings --> CalcStats[Calculate Statistics<br/>Mean, StdDev, Count]
    CalcStats --> Check1{Mean > 4.8?}
    Check1 -->|No| Normal1[Normal Pattern]
    Check1 -->|Yes| Check2{StdDev < 0.2?}
    Check2 -->|No| Normal2[Normal Pattern]
    Check2 -->|Yes| Check3{Count > 5?}
    Check3 -->|No| Insufficient[Insufficient Data]
    Check3 -->|Yes| Anomaly[Rating Anomaly Detected]
    
    Anomaly --> Score[Add to Fraud Score<br/>+30 points]
    Normal1 --> End[Continue]
    Normal2 --> End
    Insufficient --> End
    Score --> End
    
    style Anomaly fill:#ff6b6b
    style Normal1 fill:#51cf66
    style Normal2 fill:#51cf66
```

### Algorithm 3: Temporal Clustering

Identifies coordinated timing patterns:

```mermaid
flowchart TD
    Start[Start Analysis] --> GetTimes[Get Ride Timestamps<br/>for Actor Group]
    GetTimes --> Window[Apply Time Windows<br/>1-hour buckets]
    Window --> Count[Count Rides per Window]
    Count --> Stats[Calculate Statistics<br/>Mean, Max, StdDev]
    Stats --> Check{Max > 3× Mean?}
    Check -->|Yes| Cluster[Temporal Clustering<br/>Detected]
    Check -->|No| Normal[Normal Distribution]
    
    Cluster --> Score[Add to Fraud Score<br/>+30 points]
    Normal --> End[Continue]
    Score --> End
    
    style Cluster fill:#ff6b6b
    style Normal fill:#51cf66
```

## Combined Detection Score

```mermaid
graph TD
    subgraph "Signal Collection"
        S1[Bipartite Density<br/>0-40 points]
        S2[Rating Anomaly<br/>0-30 points]
        S3[Temporal Clustering<br/>0-30 points]
    end
    
    subgraph "Score Calculation"
        Sum[Sum All Signals<br/>Max: 100 points]
    end
    
    subgraph "Classification"
        T1{Score ≥ 80?}
        T2{Score ≥ 60?}
        T3{Score ≥ 40?}
    end
    
    S1 --> Sum
    S2 --> Sum
    S3 --> Sum
    
    Sum --> T1
    T1 -->|Yes| High[🚨 High Risk<br/>Immediate Action]
    T1 -->|No| T2
    T2 -->|Yes| Medium[⚠️ Medium Risk<br/>Investigation]
    T2 -->|No| T3
    T3 -->|Yes| Low[⚡ Low Risk<br/>Monitor]
    T3 -->|No| Clean[✅ Clean<br/>No Action]
    
    style High fill:#ff6b6b
    style Medium fill:#ffd43b
    style Low fill:#74c0fc
    style Clean fill:#51cf66
```

## Real-World Patterns

### Pattern 1: The Commuter Ring

Members simulate daily commutes:

```mermaid
graph LR
    subgraph "Morning"
        M1[Home] -->|8:00 AM| M2[Work]
    end
    
    subgraph "Evening"
        E1[Work] -->|6:00 PM| E2[Home]
    end
    
    M2 -.->|Same route| E1
    
    Note[Repeated daily<br/>Same client-driver pairs<br/>Always 5⭐]
    
    style Note fill:#ffd43b
```

### Pattern 2: The Burst Ring

Concentrated activity in short periods:

```mermaid
gantt
    title Activity Pattern - Burst Ring
    dateFormat YYYY-MM-DD
    axisFormat %m/%d
    
    section Week 1
    Low activity     :done, 2025-01-01, 7d
    
    section Week 2
    Burst activity   :crit, 2025-01-08, 2d
    Low activity     :done, 2025-01-10, 5d
    
    section Week 3
    Burst activity   :crit, 2025-01-15, 2d
    Low activity     :done, 2025-01-17, 5d
```

### Pattern 3: The Circular Ring

Members rotate through each other:

```mermaid
graph TD
    C1[😈 Client 1] -->|Day 1| D1[🚨 Driver 1]
    C1 -->|Day 2| D2[🚨 Driver 2]
    C1 -->|Day 3| D3[🚨 Driver 3]
    
    C2[😈 Client 2] -->|Day 1| D2
    C2 -->|Day 2| D3
    C2 -->|Day 3| D1
    
    C3[😈 Client 3] -->|Day 1| D3
    C3 -->|Day 2| D1
    C3 -->|Day 3| D2
    
    style C1 fill:#ff9999
    style C2 fill:#ff9999
    style C3 fill:#ff9999
    style D1 fill:#99ccff
    style D2 fill:#99ccff
    style D3 fill:#99ccff
```

## Prevention Strategies

```mermaid
mindmap
  root((Fraud<br/>Prevention))
    Detection
      Real-time monitoring
      Multi-algorithm approach
      Confidence scoring
      Automated alerts
    Investigation
      Manual review
      Evidence collection
      Pattern analysis
      Cross-reference data
    Action
      Account suspension
      Fund recovery
      Legal action
      System improvements
    Prevention
      Better onboarding
      Identity verification
      Behavioral analysis
      Education
```
