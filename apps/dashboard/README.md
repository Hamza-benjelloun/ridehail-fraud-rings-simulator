# 📊 Real-Time Fraud Ring Dashboard

A Streamlit-based dashboard for real-time visualization and monitoring of fraud ring detection.

## Features

- ✅ **Real-Time Updates**: Auto-refreshes every 5 seconds
- ✅ **Network Visualization**: Interactive graph of fraud rings
- ✅ **Rating Analytics**: Compare normal vs fraud rating distributions
- ✅ **Live Activity Feed**: Monitor recent rides and ratings
- ✅ **Fraud Ring Metrics**: Track density and activity of each ring
- ✅ **Beautiful UI**: Modern, responsive design with Plotly charts

## Prerequisites

- Neo4j running with data (`make infra-up`)
- Event generator and consumer running (or historical data in Neo4j)

## How to Run

### Quick Start
```bash
# From project root
make run-dashboard

# Or directly
cd apps/dashboard
uv run streamlit run main.py
```

The dashboard will open automatically in your browser at `http://localhost:8501`

### Custom Configuration
```bash
# Run on different port
uv run streamlit run main.py --server.port 8502

# Disable auto-open browser
uv run streamlit run main.py --server.headless true
```

## Dashboard Tabs

### 📊 Overview
- **Fraud Ring Table**: Lists all detected rings with statistics
- **Density Chart**: Visual comparison of ring densities
- **Key Metrics**: Clients, drivers, rides, ratings counts

### 🕸️ Network Graph
- **Interactive Visualization**: See connections between clients and drivers
- **Ring Selector**: Focus on specific fraud rings
- **Color Coding**: 
  - 🔴 Red nodes = Clients
  - 🔵 Cyan nodes = Drivers
  - Lines = Ride connections

### 📈 Analytics
- **Rating Distribution**: Histogram comparing normal vs fraud ratings
- **Statistical Comparison**: Average ratings for each group
- **Pattern Detection**: Visual identification of rating anomalies

### 🔴 Live Activity
- **Recent Rides**: Last 20 ride activities
- **Fraud Highlighting**: Fraud ring rides highlighted in red
- **Rating Tracking**: See ratings as they're given

## Screenshots

### Overview Tab
Shows fraud ring statistics and density analysis.

### Network Graph
Interactive visualization of fraud ring connections.

### Analytics
Rating distribution comparison between normal and fraudulent behavior.

## Configuration

Edit connection settings in `main.py`:
```python
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "fraudpassword"
```

## Keyboard Shortcuts

- `R` - Rerun the app
- `C` - Clear cache
- `?` - Show keyboard shortcuts

## Troubleshooting

### Dashboard Won't Connect to Neo4j
```bash
# Check Neo4j is running
docker ps | grep neo4j

# Test connection
make neo4j-shell
```

### No Data Showing
```bash
# Make sure event generator and consumer are running
# Terminal 1
uv run python apps/driver/main.py --clients 20 --drivers 15 --rings 2

# Terminal 2
uv run python apps/client/main.py
```

### Dashboard is Slow
- Reduce refresh rate in sidebar
- Limit network graph to specific rings
- Clear Neo4j database and start fresh: `make neo4j-clear`

## Development

### Run in Development Mode
```bash
# With auto-reload
uv run streamlit run main.py --server.runOnSave true
```

### Add New Visualizations
1. Add query method to `Neo4jDashboard` class
2. Create visualization function
3. Add new tab or section in `main()`

## Features to Add

Potential enhancements:
- [ ] Fraud detection algorithm integration
- [ ] Alert system for new fraud rings
- [ ] Historical trend analysis
- [ ] Export reports (PDF/CSV)
- [ ] User authentication
- [ ] Multi-database support

## Performance

- Auto-refresh: 5 seconds (configurable)
- Query optimization: Limits results to prevent slowdown
- Caching: Streamlit caching for expensive operations

## Tech Stack

- **Streamlit**: Web framework
- **Plotly**: Interactive charts
- **Pandas**: Data manipulation
- **Neo4j Driver**: Database connection
- **streamlit-autorefresh**: Auto-refresh functionality

## Next Steps

1. Start the complete system:
   ```bash
   # Terminal 1: Event Generator
   uv run python apps/driver/main.py --clients 20 --drivers 15 --rings 2
   
   # Terminal 2: Consumer
   uv run python apps/client/main.py
   
   # Terminal 3: Dashboard
   make run-dashboard
   ```

2. Watch fraud rings emerge in real-time!

3. Explore different visualizations and analytics

## Support

- **Documentation**: See project `docs/` directory
- **Issues**: Check `docs/troubleshooting.md`
- **Neo4j Queries**: See `WORKING_DEMO.md`