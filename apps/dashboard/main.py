"""Real-time fraud ring visualization dashboard.

Why: Provide live monitoring and visualization of fraud rings as they emerge
     in the Neo4j graph database.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
import time

from neo4j import GraphDatabase
from streamlit_autorefresh import st_autorefresh

# Page configuration
st.set_page_config(
    page_title="Fraud Ring Detection Dashboard",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Neo4j connection settings
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "fraudpassword"


class Neo4jDashboard:
    """Dashboard for visualizing fraud rings from Neo4j."""
    
    def __init__(self, uri: str, user: str, password: str):
        """Initialize Neo4j connection."""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        """Close Neo4j connection."""
        self.driver.close()
    
    def get_stats(self) -> Dict[str, int]:
        """Get overall statistics."""
        with self.driver.session() as session:
            # Count nodes
            result = session.run("MATCH (c:Client) RETURN count(c) as count").single()
            clients = result["count"] if result and result["count"] is not None else 0
            
            result = session.run("MATCH (d:Driver) RETURN count(d) as count").single()
            drivers = result["count"] if result and result["count"] is not None else 0
            
            result = session.run("MATCH (r:Ride) RETURN count(r) as count").single()
            rides = result["count"] if result and result["count"] is not None else 0
            
            result = session.run("MATCH ()-[r:RATED]->() RETURN count(r) as count").single()
            ratings = result["count"] if result and result["count"] is not None else 0
            
            # Count fraud rings
            result = session.run("""
                MATCH (n)
                WHERE n.ring_id IS NOT NULL
                RETURN count(DISTINCT n.ring_id) as count
            """).single()
            fraud_rings = result["count"] if result and result["count"] is not None else 0
            
            return {
                "clients": clients,
                "drivers": drivers,
                "rides": rides,
                "ratings": ratings,
                "fraud_rings": fraud_rings
            }
    
    def get_fraud_rings(self) -> List[Dict[str, Any]]:
        """Get fraud ring statistics."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
                WHERE c.ring_id IS NOT NULL AND d.ring_id IS NOT NULL
                WITH c.ring_id as ring_id,
                     COUNT(DISTINCT c) as num_clients,
                     COUNT(DISTINCT d) as num_drivers,
                     COUNT(ride) as num_rides
                RETURN ring_id, num_clients, num_drivers, num_rides,
                       toFloat(num_rides) / (num_clients * num_drivers) as density
                ORDER BY density DESC
            """)
            
            rings = []
            for record in result:
                rings.append({
                    "ring_id": record["ring_id"] or "unknown",
                    "clients": record["num_clients"] or 0,
                    "drivers": record["num_drivers"] or 0,
                    "rides": record["num_rides"] or 0,
                    "density": record["density"] or 0.0
                })
            
            return rings
    
    def get_rating_distribution(self) -> Dict[str, List[float]]:
        """Get rating distributions for normal vs fraud."""
        with self.driver.session() as session:
            # Normal ratings
            result = session.run("""
                MATCH (c:Client)-[r:RATED]->(d:Driver)
                WHERE c.ring_id IS NULL
                RETURN r.score as score
            """)
            normal_ratings = [record["score"] for record in result if record["score"] is not None]
            
            # Fraud ratings
            result = session.run("""
                MATCH (c:Client)-[r:RATED]->(d:Driver)
                WHERE c.ring_id IS NOT NULL
                RETURN r.score as score
            """)
            fraud_ratings = [record["score"] for record in result if record["score"] is not None]
            
            return {
                "normal": normal_ratings,
                "fraud": fraud_ratings
            }
    
    def get_network_data(self, ring_id: str = None) -> Dict[str, List]:
        """Get network graph data for visualization."""
        with self.driver.session() as session:
            if ring_id:
                # Show specific fraud ring
                query = """
                    MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
                    WHERE c.ring_id = $ring_id AND d.ring_id = $ring_id
                    RETURN DISTINCT
                           c.id as client_id, 
                           coalesce(c.name, c.id) as client_name,
                           c.ring_id as client_ring_id,
                           d.id as driver_id, 
                           coalesce(d.name, d.id) as driver_name,
                           d.ring_id as driver_ring_id
                    LIMIT 100
                """
                result = session.run(query, ring_id=ring_id)
            else:
                # Show all rides (fraud + normal)
                query = """
                    MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
                    RETURN DISTINCT
                           c.id as client_id, 
                           coalesce(c.name, c.id) as client_name,
                           c.ring_id as client_ring_id,
                           d.id as driver_id, 
                           coalesce(d.name, d.id) as driver_name,
                           d.ring_id as driver_ring_id
                    LIMIT 200
                """
                result = session.run(query)
            
            nodes = {}
            edges = []
            
            for record in result:
                client_id = record["client_id"]
                driver_id = record["driver_id"]
                client_ring = record["client_ring_id"]
                driver_ring = record["driver_ring_id"]
                
                # Add client node (only once)
                if client_id not in nodes:
                    nodes[client_id] = {
                        "id": client_id,
                        "name": record["client_name"] or client_id[:8],
                        "type": "Client",
                        "ring_id": client_ring,
                        "is_fraud": client_ring is not None
                    }
                
                # Add driver node (only once)
                if driver_id not in nodes:
                    nodes[driver_id] = {
                        "id": driver_id,
                        "name": record["driver_name"] or driver_id[:8],
                        "type": "Driver",
                        "ring_id": driver_ring,
                        "is_fraud": driver_ring is not None
                    }
                
                # Add edge (avoid duplicates)
                edge_key = f"{client_id}-{driver_id}"
                if not any(e.get("key") == edge_key for e in edges):
                    edges.append({
                        "source": client_id,
                        "target": driver_id,
                        "key": edge_key,
                        "is_fraud": client_ring is not None and driver_ring is not None
                    })
            
            return {
                "nodes": list(nodes.values()),
                "edges": edges
            }
    
    def get_recent_activity(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent ride activity."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (c:Client)-[:REQUESTED]->(ride:Ride)<-[:ACCEPTED]-(d:Driver)
                OPTIONAL MATCH (c)-[r:RATED]->(d)
                RETURN c.name as client, d.name as driver, 
                       ride.id as ride_id, c.ring_id as ring_id,
                       r.score as rating
                ORDER BY ride.timestamp DESC
                LIMIT $limit
            """, limit=limit)
            
            activities = []
            for record in result:
                activities.append({
                    "client": record["client"],
                    "driver": record["driver"],
                    "ride_id": record["ride_id"][:12],
                    "ring_id": record["ring_id"] or "Normal",
                    "rating": record["rating"]
                })
            
            return activities


def create_network_graph(network_data: Dict[str, List]) -> go.Figure:
    """Create network visualization using Plotly."""
    nodes = network_data["nodes"]
    edges = network_data["edges"]
    
    if not nodes:
        fig = go.Figure()
        fig.add_annotation(
            text="No data available yet. Start the event generator!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16)
        )
        return fig
    
    # Create node positions (simple circular layout by ring)
    import math
    ring_positions = {}
    for node in nodes:
        ring_id = node.get("ring_id", "normal")
        if ring_id not in ring_positions:
            ring_positions[ring_id] = []
        ring_positions[ring_id].append(node)
    
    # Assign positions
    node_positions = {}
    ring_offset = 0
    for ring_id, ring_nodes in ring_positions.items():
        n = len(ring_nodes)
        for i, node in enumerate(ring_nodes):
            angle = 2 * math.pi * i / n
            x = math.cos(angle) + ring_offset
            y = math.sin(angle)
            node_positions[node["id"]] = (x, y)
        ring_offset += 3
    
    # Create edge traces
    edge_trace = go.Scatter(
        x=[], y=[],
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines'
    )
    
    for edge in edges:
        x0, y0 = node_positions.get(edge["source"], (0, 0))
        x1, y1 = node_positions.get(edge["target"], (0, 0))
        edge_trace['x'] += (x0, x1, None)
        edge_trace['y'] += (y0, y1, None)
    
    # Create node traces (separate by type and fraud status)
    fraud_client_x, fraud_client_y, fraud_client_text = [], [], []
    normal_client_x, normal_client_y, normal_client_text = [], [], []
    fraud_driver_x, fraud_driver_y, fraud_driver_text = [], [], []
    normal_driver_x, normal_driver_y, normal_driver_text = [], [], []
    
    for node in nodes:
        x, y = node_positions.get(node["id"], (0, 0))
        ring_label = node.get('ring_id') or 'Normal'
        text = f"{node['name']}<br>Type: {node['type']}<br>Ring: {ring_label}"
        
        is_fraud = node.get('is_fraud', False)
        
        if node["type"] == "Client":
            if is_fraud:
                fraud_client_x.append(x)
                fraud_client_y.append(y)
                fraud_client_text.append(text)
            else:
                normal_client_x.append(x)
                normal_client_y.append(y)
                normal_client_text.append(text)
        else:  # Driver
            if is_fraud:
                fraud_driver_x.append(x)
                fraud_driver_y.append(y)
                fraud_driver_text.append(text)
            else:
                normal_driver_x.append(x)
                normal_driver_y.append(y)
                normal_driver_text.append(text)
    
    # Create traces
    traces = []
    
    # Fraud clients (red, larger)
    if fraud_client_x:
        traces.append(go.Scatter(
            x=fraud_client_x, y=fraud_client_y,
            mode='markers',
            hoverinfo='text',
            text=fraud_client_text,
            marker=dict(
                size=18,
                color='#FF0000',
                symbol='circle',
                line=dict(width=3, color='white')
            ),
            name='Fraud Clients'
        ))
    
    # Normal clients (light red)
    if normal_client_x:
        traces.append(go.Scatter(
            x=normal_client_x, y=normal_client_y,
            mode='markers',
            hoverinfo='text',
            text=normal_client_text,
            marker=dict(
                size=15,
                color='#FFB6B6',
                symbol='circle',
                line=dict(width=2, color='white')
            ),
            name='Normal Clients'
        ))
    
    # Fraud drivers (dark cyan, larger)
    if fraud_driver_x:
        traces.append(go.Scatter(
            x=fraud_driver_x, y=fraud_driver_y,
            mode='markers',
            hoverinfo='text',
            text=fraud_driver_text,
            marker=dict(
                size=18,
                color='#00CED1',
                symbol='square',
                line=dict(width=3, color='white')
            ),
            name='Fraud Drivers'
        ))
    
    # Normal drivers (light cyan)
    if normal_driver_x:
        traces.append(go.Scatter(
            x=normal_driver_x, y=normal_driver_y,
            mode='markers',
            hoverinfo='text',
            text=normal_driver_text,
            marker=dict(
                size=15,
                color='#B0E0E6',
                symbol='square',
                line=dict(width=2, color='white')
            ),
            name='Normal Drivers'
        ))
    
    # Create figure
    fig = go.Figure(data=[edge_trace] + traces)
    fig.update_layout(
        title="Fraud Ring Network Visualization",
        showlegend=True,
        hovermode='closest',
        margin=dict(b=0, l=0, r=0, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=600,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)'
    )
    
    return fig


def main():
    """Main dashboard application."""
    
    # Title
    st.title("🕵️ Fraud Ring Detection Dashboard")
    st.markdown("Real-time monitoring of fraud ring activity")
    
    # Auto-refresh every second
    count = st_autorefresh(interval=1000, key="datarefresh")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        refresh_rate = st.slider(
            "Refresh Rate (seconds)",
            min_value=1,
            max_value=30,
            value=5
        )
        
        st.markdown("---")
        st.markdown("### 📊 Quick Stats")
        st.markdown(f"**Last Updated:** {datetime.now().strftime('%H:%M:%S')}")
        st.markdown(f"**Refresh Count:** {count}")
        
        st.markdown("---")
        st.markdown("### 🔗 Quick Links")
        st.markdown("[Neo4j Browser](http://localhost:7474)")
        st.markdown("[Documentation](http://localhost:8000)")
    
    # Connect to Neo4j
    try:
        dashboard = Neo4jDashboard(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        # Get statistics
        stats = dashboard.get_stats()
        
        # Display metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("👥 Clients", stats["clients"])
        with col2:
            st.metric("🚗 Drivers", stats["drivers"])
        with col3:
            st.metric("🚕 Rides", stats["rides"])
        with col4:
            st.metric("⭐ Ratings", stats["ratings"])
        with col5:
            st.metric("🚨 Fraud Rings", stats["fraud_rings"], 
                     delta="Active" if stats["fraud_rings"] > 0 else None)
        
        st.markdown("---")
        
        # Main content tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Overview",
            "🕸️ Network Graph",
            "📈 Analytics",
            "🔴 Live Activity"
        ])
        
        with tab1:
            st.header("Fraud Ring Overview")
            
            fraud_rings = dashboard.get_fraud_rings()
            
            if fraud_rings:
                # Display fraud rings table
                df_rings = pd.DataFrame(fraud_rings)
                df_rings['density'] = df_rings['density'].apply(lambda x: f"{x:.2%}")
                
                st.dataframe(
                    df_rings,
                    column_config={
                        "ring_id": "Ring ID",
                        "clients": st.column_config.NumberColumn("Clients", format="%d"),
                        "drivers": st.column_config.NumberColumn("Drivers", format="%d"),
                        "rides": st.column_config.NumberColumn("Rides", format="%d"),
                        "density": "Density"
                    },
                    hide_index=True,
                    use_container_width=True
                )
                
                # Density chart
                fig = px.bar(
                    fraud_rings,
                    x='ring_id',
                    y='density',
                    title='Fraud Ring Density',
                    labels={'ring_id': 'Ring ID', 'density': 'Density'},
                    color='density',
                    color_continuous_scale='Reds'
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No fraud rings detected yet. Start the event generator to see data!")
        
        with tab2:
            st.header("Network Visualization")
            
            # Ring selector
            fraud_rings = dashboard.get_fraud_rings()
            if fraud_rings:
                selected_ring = st.selectbox(
                    "Select Ring to Visualize",
                    options=["All Rings"] + [r["ring_id"] for r in fraud_rings]
                )
                
                ring_id = None if selected_ring == "All Rings" else selected_ring
                network_data = dashboard.get_network_data(ring_id)
                
                fig = create_network_graph(network_data)
                st.plotly_chart(fig, use_container_width=True)
                
                # Network stats
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Nodes", len(network_data["nodes"]))
                with col2:
                    st.metric("Edges", len(network_data["edges"]))
                with col3:
                    density = len(network_data["edges"]) / max(len(network_data["nodes"]), 1)
                    st.metric("Graph Density", f"{density:.2f}")
            else:
                st.info("No network data available yet.")
        
        with tab3:
            st.header("Rating Analytics")
            
            ratings = dashboard.get_rating_distribution()
            
            if ratings["normal"] or ratings["fraud"]:
                # Create comparison histogram
                fig = go.Figure()
                
                if ratings["normal"]:
                    fig.add_trace(go.Histogram(
                        x=ratings["normal"],
                        name="Normal",
                        opacity=0.7,
                        marker_color='#4ECDC4'
                    ))
                
                if ratings["fraud"]:
                    fig.add_trace(go.Histogram(
                        x=ratings["fraud"],
                        name="Fraud",
                        opacity=0.7,
                        marker_color='#FF6B6B'
                    ))
                
                fig.update_layout(
                    title="Rating Distribution: Normal vs Fraud",
                    xaxis_title="Rating",
                    yaxis_title="Count",
                    barmode='overlay',
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Statistics
                col1, col2 = st.columns(2)
                
                with col1:
                    if ratings["normal"]:
                        avg_normal = sum(ratings["normal"]) / len(ratings["normal"])
                        st.metric("Average Normal Rating", f"{avg_normal:.2f}")
                    else:
                        st.metric("Average Normal Rating", "N/A")
                
                with col2:
                    if ratings["fraud"]:
                        avg_fraud = sum(ratings["fraud"]) / len(ratings["fraud"])
                        st.metric("Average Fraud Rating", f"{avg_fraud:.2f}")
                    else:
                        st.metric("Average Fraud Rating", "N/A")
            else:
                st.info("No rating data available yet.")
        
        with tab4:
            st.header("Recent Activity")
            
            activities = dashboard.get_recent_activity(20)
            
            if activities:
                df_activity = pd.DataFrame(activities)
                
                # Color code by ring
                def highlight_fraud(row):
                    if row['ring_id'] != 'Normal':
                        return ['background-color: #ffebee'] * len(row)
                    return [''] * len(row)
                
                st.dataframe(
                    df_activity.style.apply(highlight_fraud, axis=1),
                    column_config={
                        "client": "Client",
                        "driver": "Driver",
                        "ride_id": "Ride ID",
                        "ring_id": "Ring",
                        "rating": st.column_config.NumberColumn("Rating", format="%.1f")
                    },
                    hide_index=True,
                    use_container_width=True
                )
            else:
                st.info("No activity yet. Start the event generator!")
        
        dashboard.close()
        
    except Exception as e:
        st.error(f"❌ Error connecting to Neo4j: {e}")
        st.info("Make sure Neo4j is running: `make infra-up`")
        st.code(f"neo4j://{NEO4J_USER}@localhost:7687")


if __name__ == "__main__":
    main()