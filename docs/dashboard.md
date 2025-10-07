# Real-Time Dashboard

The fraud ring detection system includes a professional real-time dashboard built with Streamlit for live monitoring and visualization.

## Overview

The dashboard provides real-time insights into fraud ring activity with auto-refreshing visualizations and interactive analytics.

**Access**: http://localhost:8501 (after running `make run-dashboard`)

## Features

### 1. Overview Tab 📊

**Real-Time Metrics Bar**
- 👥 **Clients**: Total number of clients in the system
- 🚗 **Drivers**: Total number of drivers
- 🚕 **Rides**: Total completed rides
- ⭐ **Ratings**: Total ratings given
- 🚨 **Fraud Rings**: Number of active fraud rings (with alert indicator)

**Fraud Ring Table**
Displays detailed statistics for each detected fraud ring:
- Ring ID
- Number of clients
- Number of drivers
- Total rides
- Density percentage (rides / (clients × drivers))

**Density Visualization**
Interactive bar chart showing fraud ring density comparison with color-coding (red = higher density).

### 2. Network Graph Tab 🕸️

**Interactive Visualization**
- Visual representation of fraud ring connections
- Ring selector to focus on specific fraud rings or view all
- Interactive hover for node details

**Color Coding**
- 🔴 **Red nodes**: Clients
- 🔵 **Cyan nodes**: Drivers
- **Gray lines**: Ride connections

**Graph Metrics**
- Total nodes count
- Total edges count
- Graph density calculation

### 3. Analytics Tab 📈

**Rating Distribution Analysis**
- Side-by-side histogram comparing normal vs fraud ratings
- Overlay mode for easy comparison
- Statistical insights

**Key Observations**
- **Normal ratings**: Bell curve distribution around 4.0
- **Fraud ratings**: Sharp spike at 5.0 (coordinated high ratings)
- **Average comparison**: Shows clear difference between groups

### 4. Live Activity Tab 🔴

**Recent Activity Feed**
- Last 20 ride activities in real-time
- Client and driver names
- Ride IDs
- Ring membership
- Ratings (when available)

**Fraud Highlighting**
- Fraud ring rides highlighted in red background
- "Normal" label for non-fraud activities
- Real-time updates as new rides occur

## How to Run

### Prerequisites
```bash
# Ensure infrastructure is running
make infra-up

# Ensure Neo4j has data (run generator and consumer)
# Terminal 1
uv run python apps/driver/main.py --clients 20 --drivers 15 --rings 2

# Terminal 2
uv run python apps/client/main.py
```

### Start Dashboard
```bash
# From project root
make run-dashboard

# Or directly
uv run streamlit run apps/dashboard/main.py
```

The dashboard will automatically open in your browser at http://localhost:8501

## Configuration

### Auto-Refresh Settings
- **Default**: 5 seconds
- **Adjustable**: 1-30 seconds via sidebar slider
- **Manual refresh**: Press `R` key

### Connection Settings
Edit in `apps/dashboard/main.py`:
```python
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "fraudpassword"
```

## Dashboard Controls

### Sidebar
- **Refresh Rate Slider**: Adjust auto-refresh interval
- **Last Updated**: Timestamp of last data refresh
- **Refresh Count**: Number of refreshes since start
- **Quick Links**: Neo4j Browser, Documentation

### Keyboard Shortcuts
- `R` - Rerun the app (manual refresh)
- `C` - Clear cache
- `?` - Show all keyboard shortcuts

## Use Cases

### 1. Real-Time Monitoring
Watch fraud rings emerge as the system generates events:
1. Start event generator
2. Start consumer
3. Open dashboard
4. Watch Overview tab metrics increase
5. See fraud rings appear in the table

### 2. Pattern Analysis
Analyze fraud patterns using the Analytics tab:
1. Let system run for 2-3 minutes
2. Go to Analytics tab
3. Compare rating distributions
4. Note the spike in fraud ratings at 5.0

### 3. Network Exploration
Visualize fraud ring structure:
1. Go to Network Graph tab
2. Select specific ring from dropdown
3. See bipartite structure (clients ↔ drivers)
4. Identify dense connections

### 4. Activity Tracking
Monitor live system activity:
1. Go to Live Activity tab
2. Watch recent rides stream in
3. See fraud ring rides highlighted
4. Track rating patterns

## Performance

### Optimization
- **Query Limits**: Results limited to prevent slowdown
- **Batch Updates**: Efficient data fetching
- **Caching**: Streamlit caching for expensive operations
- **Lazy Loading**: Data loaded only when tabs are viewed

### Recommended Settings
- **Small dataset** (< 50 nodes): 5-second refresh
- **Medium dataset** (50-200 nodes): 10-second refresh
- **Large dataset** (> 200 nodes): 15-30 second refresh

## Troubleshooting

### Dashboard Won't Start
```bash
# Check if port 8501 is available
lsof -ti:8501 | xargs kill -9

# Try again
make run-dashboard
```

### No Data Showing
```bash
# Verify Neo4j has data
make neo4j-shell
> MATCH (n) RETURN count(n);

# If empty, start event generator and consumer
```

### Dashboard is Slow
- Increase refresh rate in sidebar (10-15 seconds)
- Select specific ring in Network Graph tab
- Clear old data: `make neo4j-clear`

### Connection Error
```bash
# Check Neo4j is running
docker ps | grep neo4j

# Restart if needed
docker restart fraud-neo4j
```

### Blank Visualizations
- Wait for data to accumulate (30-60 seconds)
- Check that consumer is processing events
- Verify Kafka has messages: `make kafka-consume`

## Technical Details

### Architecture
```
┌─────────────────────────────────────┐
│   Streamlit Dashboard (Port 8501)   │
│                                      │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌────┐│
│  │Over- │ │Net-  │ │Ana-  │ │Live││
│  │view  │ │work  │ │lytics│ │Act ││
│  └──────┘ └──────┘ └──────┘ └────┘│
│                                      │
│  Auto-refresh: 5s                   │
└──────────────┬───────────────────────┘
               │ Neo4j Driver
               ▼
      ┌─────────────────┐
      │     Neo4j       │
      │  (Port 7687)    │
      └─────────────────┘
```

### Data Flow
1. Dashboard queries Neo4j every 5 seconds
2. Data transformed into Pandas DataFrames
3. Visualizations rendered with Plotly
4. UI updates without page reload

### Dependencies
- **streamlit**: Web framework
- **plotly**: Interactive charts
- **pandas**: Data manipulation
- **neo4j**: Database driver
- **streamlit-autorefresh**: Auto-refresh functionality

## Best Practices

### For Demos
1. **Clear data first**: `make neo4j-clear`
2. **Start with small population**: 15 clients, 10 drivers, 1 ring
3. **Use slow event rate**: 1.0 events/sec
4. **Open dashboard first**: Then start generator
5. **Narrate as you go**: Explain what's happening in each tab

### For Development
1. **Use headless mode**: `--server.headless true`
2. **Enable auto-reload**: `--server.runOnSave true`
3. **Check logs**: Watch terminal for errors
4. **Test queries**: Verify in Neo4j Browser first

### For Production
1. **Increase refresh rate**: 15-30 seconds
2. **Add authentication**: Streamlit auth options
3. **Monitor performance**: Track query times
4. **Set up alerts**: For high fraud ring counts

## Future Enhancements

Potential additions:
- [ ] Fraud detection algorithm integration
- [ ] Alert notifications for new rings
- [ ] Historical trend analysis
- [ ] Export functionality (PDF/CSV)
- [ ] User authentication
- [ ] Multi-database support
- [ ] Custom query builder
- [ ] Scheduled reports

## Examples

### Query Neo4j Directly
```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j", "fraudpassword")
)

with driver.session() as session:
    result = session.run("""
        MATCH (c:Client)-[:REQUESTED]->(r:Ride)<-[:ACCEPTED]-(d:Driver)
        WHERE c.ring_id IS NOT NULL
        RETURN count(r) as rides
    """)
    print(result.single()["rides"])
```

### Custom Visualization
```python
import plotly.express as px
import pandas as pd

# Create custom chart
df = pd.DataFrame(data)
fig = px.scatter(df, x='clients', y='density', color='ring_id')
st.plotly_chart(fig)
```

## Summary

The real-time dashboard provides:
- ✅ **Live monitoring** of fraud ring activity
- ✅ **Interactive visualizations** for pattern analysis
- ✅ **Statistical insights** comparing normal vs fraud behavior
- ✅ **Network graphs** showing fraud ring structure
- ✅ **Activity feed** for real-time tracking

Perfect for demonstrations, research, and production monitoring of fraud detection systems.
