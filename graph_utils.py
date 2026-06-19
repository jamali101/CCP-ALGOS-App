import networkx as nx
import plotly.graph_objects as go
import random

def generate_building_graph(num_nodes: int, edge_prob: float, seed: int = 42) -> nx.Graph:
    """
    Generates an undirected random graph representing building layouts.
    Nodes represent intersections, and edges represent corridors.
    
    Args:
        num_nodes: Number of intersections (nodes).
        edge_prob: Probability of an edge existing between any two nodes.
        seed: Random seed for reproducibility.
        
    Returns:
        nx.Graph: The generated undirected graph.
    """
    # Generate Erdős-Rényi random graph
    G = nx.gnp_random_graph(n=num_nodes, p=edge_prob, seed=seed)
    
    # Ensure there are no node index mismatches
    # G might have isolated nodes, which is fine for generic graphs,
    # but we want to make sure it contains all node IDs from 0 to num_nodes - 1.
    return G

def render_plotly_graph(G: nx.Graph, cover_nodes: list = None, seed: int = 42, compulsory: list = None, inaccessible: list = None) -> go.Figure:
    """
    Renders the NetworkX graph using Plotly with a premium dark theme
    adhering to the Black, White, Orange, and Sky Blue color palette.
    Highlights camera placements (vertex cover nodes) and handles
    stakeholder constraints (compulsory & inaccessible nodes).
    
    Args:
        G: The NetworkX graph to render.
        cover_nodes: List of node IDs selected as camera placements.
        seed: Seed for the spring layout alignment.
        compulsory: List of nodes that must contain a camera.
        inaccessible: List of nodes that cannot contain a camera.
        
    Returns:
        go.Figure: The Plotly figure object.
    """
    # If the graph is empty, return an empty figure
    if G.number_of_nodes() == 0:
        fig = go.Figure()
        fig.update_layout(
            paper_bgcolor='#0f1115',
            plot_bgcolor='#0f1115',
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            annotations=[dict(
                text="No nodes to display.",
                xref="paper", yref="paper",
                showarrow=False,
                font=dict(color="#ffffff", size=16)
            )]
        )
        return fig

    # Calculate layout coordinates using Spring Layout
    pos = nx.spring_layout(G, seed=seed)

    cover_set = set(cover_nodes) if cover_nodes is not None else set()
    comp_set = set(compulsory) if compulsory is not None else set()
    inacc_set = set(inaccessible) if inaccessible is not None else set()

    # Extract edge coordinates, separating covered vs uncovered corridors
    cov_edge_x = []
    cov_edge_y = []
    uncov_edge_x = []
    uncov_edge_y = []
    
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        if edge[0] in cover_set or edge[1] in cover_set:
            cov_edge_x.extend([x0, x1, None])
            cov_edge_y.extend([y0, y1, None])
        else:
            uncov_edge_x.extend([x0, x1, None])
            uncov_edge_y.extend([y0, y1, None])

    # Covered Corridors Trace - Semi-transparent Sky Blue
    cov_edge_trace = go.Scatter(
        x=cov_edge_x, y=cov_edge_y,
        line=dict(width=1.8, color='rgba(0, 180, 216, 0.5)'),
        hoverinfo='none',
        mode='lines',
        name='Covered Corridors'
    )

    # Uncovered Corridors Trace - Low Opacity Muted White/Grey (warning state)
    uncov_edge_trace = go.Scatter(
        x=uncov_edge_x, y=uncov_edge_y,
        line=dict(width=1.2, color='rgba(255, 255, 255, 0.15)'),
        hoverinfo='none',
        mode='lines',
        name='Uncovered Corridors'
    )

    # Extract node coordinates and properties
    node_x = []
    node_y = []
    node_text = []
    node_colors = []
    node_sizes = []
    node_line_colors = []
    node_line_widths = []
    
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        degree = G.degree(node)
        
        if node in inacc_set:
            # Inaccessible Node: Dark grey fill, bright Red border
            node_colors.append('#22252e')
            node_sizes.append(13)
            node_line_colors.append('#ff3333')
            node_line_widths.append(2.5)
            node_text.append(f"<b>🚫 Inaccessible Node {node}</b><br>Incident Corridors: {degree}<br>(Cameras CANNOT be placed here)")
        elif node in comp_set:
            if node in cover_set:
                # Placed Camera (Orange) with special Compulsory highlight (Sky Blue border)
                node_colors.append('#ff6b00')
                node_sizes.append(20)
                node_line_colors.append('#00b4d8')
                node_line_widths.append(3.0)
                node_text.append(f"<b>📌🎥 Compulsory Camera {node}</b><br>Incident Corridors: {degree}<br>(Required Camera Installed)")
            else:
                # Compulsory Node not solved yet (Yellow/Orange border)
                node_colors.append('#ffd1a4')
                node_sizes.append(17)
                node_line_colors.append('#ff6b00')
                node_line_widths.append(2.5)
                node_text.append(f"<b>📌 Compulsory Node {node}</b><br>Incident Corridors: {degree}<br>(Camera REQUIRED here)")
        elif node in cover_set:
            # Normal Camera Node: Solid Orange, white border
            node_colors.append('#ff6b00')
            node_sizes.append(18)
            node_line_colors.append('#ffffff')
            node_line_widths.append(2.0)
            node_text.append(f"<b>🎥 Camera Node {node}</b><br>Incident Corridors: {degree}<br>(Camera Installed)")
        else:
            # Regular Node: Sky Blue
            node_colors.append('#00b4d8')
            node_sizes.append(13)
            node_line_colors.append('rgba(255, 255, 255, 0.6)')
            node_line_widths.append(1.5)
            node_text.append(f"<b>○ Intersection {node}</b><br>Incident Corridors: {degree}")

    # Node Trace
    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers',
        hoverinfo='text',
        text=node_text,
        marker=dict(
            showscale=False,
            color=node_colors,
            size=node_sizes,
            line=dict(color=node_line_colors, width=node_line_widths)
        )
    )

    # Build the figure
    fig = go.Figure(
        data=[uncov_edge_trace, cov_edge_trace, node_trace],
        layout=go.Layout(
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20, l=20, r=20, t=20),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, visible=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, visible=False),
            paper_bgcolor='#0f1115', # Rich Black/Dark grey
            plot_bgcolor='#0f1115',
            dragmode='pan',
            annotations=[
                dict(
                    text="Use scroll wheel to zoom, drag to pan.",
                    xref="paper", yref="paper",
                    x=0.01, y=0.01,
                    showarrow=False,
                    font=dict(color="rgba(255, 255, 255, 0.4)", size=10)
                )
            ]
        )
    )

    return fig
