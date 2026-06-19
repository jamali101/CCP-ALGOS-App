import streamlit as st
import networkx as nx
import time
import random
import plotly.graph_objects as go
from graph_utils import generate_building_graph, render_plotly_graph
from solver_algorithms import run_exact_solver, run_approx_solver

# Set page config
st.set_page_config(
    page_title="Security Camera Placement Optimizer",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom CSS for premium aesthetics
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');

    /* Global Streamlit overrides */
    .stApp {
        background-color: #0c0e12;
        color: #f8f9fa;
        font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #121620;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: #f8f9fa;
    }

    /* Primary headers */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
        margin-top: 0.5rem;
    }
    
    /* Accent gradients / highlights */
    .hero-title {
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 0.2rem;
        background: linear-gradient(135deg, #ffffff 30%, #ff6b00 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .hero-subtitle {
        color: #a0aab2;
        font-size: 1.1rem;
        font-weight: 300;
        margin-bottom: 1.5rem;
    }

    /* Metric Cards */
    .metric-container {
        display: flex;
        gap: 1rem;
        margin-bottom: 1.5rem;
    }
    
    .metric-card {
        flex: 1;
        background-color: #121620;
        padding: 1.2rem;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.05);
        text-align: center;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s, border-color 0.2s;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: #00b4d8;
    }
    
    .metric-val-orange {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ff6b00;
    }
    
    .metric-val-blue {
        font-size: 2.2rem;
        font-weight: 800;
        color: #00b4d8;
    }
    
    .metric-val-white {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ffffff;
    }
    
    .metric-lbl {
        font-size: 0.8rem;
        color: #8b9bb4;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-top: 0.4rem;
    }

    /* Sidebar controls customization */
    div.stSlider > div[data-baseweb="slider"] > div {
        background-color: #ff6b00;
    }

    /* Custom borders/sections */
    .section-divider {
        height: 1px;
        background: linear-gradient(90deg, rgba(255, 107, 0, 0.5) 0%, rgba(0, 180, 216, 0.5) 100%);
        margin: 1.5rem 0;
    }
    
    /* Table Styling */
    .styled-table {
        width: 100%;
        border-collapse: collapse;
        background-color: #121620;
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 8px;
        overflow: hidden;
        margin-top: 1rem;
    }
    
    .styled-table th {
        background-color: #1a1e2a;
        color: #ffffff;
        text-align: left;
        padding: 12px 16px;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .styled-table td {
        padding: 12px 16px;
        font-size: 0.95rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        color: #e2e8f0;
    }
    
    .styled-table tr:hover {
        background-color: rgba(255, 255, 255, 0.02);
    }

    /* Simulation Mode Button styling overrides */
    .stButton>button {
        background: linear-gradient(135deg, #ff6b00 0%, #cc5500 100%) !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 0.6rem 1.2rem !important;
        box-shadow: 0 4px 15px rgba(255, 107, 0, 0.2) !important;
        transition: transform 0.15s, box-shadow 0.15s !important;
    }
    .stButton>button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(255, 107, 0, 0.4) !important;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR MENU -----------------
with st.sidebar:
    st.markdown('<h2 style="color: #ff6b00; margin-bottom: 0.2rem;">🎥 CameraOptima</h2>', unsafe_allow_html=True)
    st.markdown('<p style="color: #8b9bb4; font-size: 0.85rem; margin-bottom: 1.5rem;">Security Camera Placement Optimizer</p>', unsafe_allow_html=True)
    
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    
    st.markdown('### ⚙️ Graph Configuration')
    
    # Inputs for intersections (nodes)
    num_nodes = st.slider(
        "Intersections (Nodes)",
        min_value=5,
        max_value=80,
        value=20,
        step=1,
        help="The number of intersections/points of interest in the building."
    )
    
    # Inputs for graph density (edge probability)
    edge_prob = st.slider(
        "Corridor Density (Edge Prob)",
        min_value=0.05,
        max_value=1.00,
        value=0.15,
        step=0.01,
        help="Probability that a corridor exists between any two intersections."
    )
    
    # Random seed to toggle topologies
    seed = st.number_input(
        "Layout Topology Seed",
        min_value=1,
        max_value=9999,
        value=42,
        step=1,
        help="Modify this seed to generate a different layout structure."
    )
    
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    
    st.markdown('### 🚧 Stakeholder Constraints')
    
    # Checkboxes to toggle constraints
    enable_compulsory = st.checkbox(
        "Forced Cameras (Compulsory)",
        value=True,
        help="Randomly selects 1-2 intersections where a camera MUST be installed."
    )
    
    enable_inaccessible = st.checkbox(
        "No-Camera Zones (Inaccessible)",
        value=True,
        help="Randomly selects 1-2 intersections where a camera CANNOT be installed."
    )
    
    camera_budget = st.slider(
        "Camera Budget Limit",
        min_value=1,
        max_value=num_nodes,
        value=max(1, num_nodes // 2),
        step=1,
        help="The maximum number of security cameras allowed under budget."
    )
    
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    
    st.markdown('### 🔬 Algorithm Selector')
    
    # Selection of solver
    selected_alg = st.selectbox(
        "Optimization Solver",
        options=["Exact (Minimum Cover)", "Approximate (Greedy Heuristic)", "Both (Compare)"],
        index=2,
        help="Select solver model to place the security cameras."
    )
    
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    
    # Active solver indicators
    exact_active = "● Enabled" if num_nodes <= 25 else "○ Disabled (Size > 25)"
    exact_color = "#00b4d8" if num_nodes <= 25 else "#8b9bb4"
    
    st.markdown(f"""
    <div style="background-color: rgba(255, 255, 255, 0.02); padding: 1rem; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.05); margin-bottom: 1rem;">
        <p style="font-size: 0.8rem; color: #8b9bb4; margin: 0; line-height: 1.5;">
            <b>System Engine Status:</b><br>
            <span style="color: {exact_color};">■ Exact Solver: {exact_active}</span><br>
            <span style="color: #ff6b00;">■ Approximate Solver: ● Enabled</span>
        </p>
    </div>
    """, unsafe_allow_html=True)

# ----------------- MAIN PANEL -----------------
# Header
st.markdown('<h1 class="hero-title">Security Camera Placement System</h1>', unsafe_allow_html=True)
st.markdown('<p class="hero-subtitle">Optimize security camera configurations with compulsory entrance rules and construction node restrictions.</p>', unsafe_allow_html=True)

# Generate Graph
G = generate_building_graph(num_nodes, edge_prob, seed)

# Calculate Basic Stats
num_edges = G.number_of_edges()
avg_degree = sum(dict(G.degree()).values()) / num_nodes if num_nodes > 0 else 0

# Select deterministic constraint nodes based on Layout seed
compulsory_set = set()
inaccessible_set = set()
nodes_list = sorted(list(G.nodes()))

if len(nodes_list) >= 4:
    rng = random.Random(seed)
    cand_comp = rng.sample(nodes_list, 2)
    rem_nodes = [n for n in nodes_list if n not in cand_comp]
    cand_inacc = rng.sample(rem_nodes, 2)
    
    if enable_compulsory:
        compulsory_set = set(cand_comp)
    if enable_inaccessible:
        inaccessible_set = set(cand_inacc)

# Render constraint node ids in the sidebar for visibility
with st.sidebar:
    if enable_compulsory and compulsory_set:
        st.markdown(f"📌 **Compulsory Nodes:** `{sorted(list(compulsory_set))}`")
    if enable_inaccessible and inaccessible_set:
        st.markdown(f"🚫 **Inaccessible Nodes:** `{sorted(list(inaccessible_set))}`")

# Run Solvers based on selected options
exact_cover = None
exact_time = 0.0
exact_error = None

approx_cover = None
approx_time = 0.0
approx_error = None

# Execute Exact if chosen or Both
if selected_alg in ["Exact (Minimum Cover)", "Both (Compare)"]:
    if num_nodes <= 25:
        exact_cover, exact_time, exact_error = run_exact_solver(G, max_nodes=25, compulsory=compulsory_set, inaccessible=inaccessible_set)
    else:
        exact_error = "Graph exceeds 25 node limit for Exact Solver."

# Execute Approximate if chosen or Both
if selected_alg in ["Approximate (Greedy Heuristic)", "Both (Compare)"]:
    approx_cover, approx_time, approx_error = run_approx_solver(G, compulsory=compulsory_set, inaccessible=inaccessible_set)

# Determine what to display as primary KPI cards
cams_placed = 0
primary_solver_time = 0.0
solver_label = ""
has_infeasible = exact_error and ("Infeasible" in exact_error) or (approx_error and "Infeasible" in approx_error)

if has_infeasible:
    solver_label = "System Infeasible"
else:
    if selected_alg == "Exact (Minimum Cover)":
        if exact_cover is not None:
            cams_placed = len(exact_cover)
            primary_solver_time = exact_time
            solver_label = "Optimal Cameras"
        else:
            solver_label = "Exact Solver (Error)"
    elif selected_alg == "Approximate (Greedy Heuristic)":
        if approx_cover is not None:
            cams_placed = len(approx_cover)
            primary_solver_time = approx_time
            solver_label = "Greedy Cameras"
        else:
            solver_label = "Approx Solver (Error)"
    else: # Both
        if exact_cover is not None:
            cams_placed = len(exact_cover)
            primary_solver_time = exact_time
            solver_label = "Optimal Cameras (Exact)"
        elif approx_cover is not None:
            cams_placed = len(approx_cover)
            primary_solver_time = approx_time
            solver_label = "Greedy Cameras (Approx)"

# Check budget status for exact and approx covers
exact_budget_exceeded = False
approx_budget_exceeded = False

if exact_cover is not None and len(exact_cover) > camera_budget:
    exact_budget_exceeded = True
if approx_cover is not None and len(approx_cover) > camera_budget:
    approx_budget_exceeded = True

# Display Layout Stats
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val-blue">{num_nodes}</div>
        <div class="metric-lbl">Intersections</div>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val-orange">{num_edges}</div>
        <div class="metric-lbl">Corridors</div>
    </div>
    """, unsafe_allow_html=True)
with col3:
    if has_infeasible:
        st.markdown(f"""
        <div class="metric-card" style="border-color: #ff3333;">
            <div class="metric-val-orange" style="color: #ff3333;">INFEASIBLE</div>
            <div class="metric-lbl">Solve Status</div>
        </div>
        """, unsafe_allow_html=True)
    elif exact_error and selected_alg == "Exact (Minimum Cover)":
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-val-white" style="font-size: 1.4rem; color: #ff6b00; padding: 0.4rem 0;">LIMIT EXCEEDED</div>
            <div class="metric-lbl">Solver Status</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-val-white">{cams_placed} <span style="font-size: 0.85rem; color: #8b9bb4;">({primary_solver_time:.1f} ms)</span></div>
            <div class="metric-lbl">Cameras Placed</div>
        </div>
        """, unsafe_allow_html=True)
with col4:
    if has_infeasible:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-val-white">-</div>
            <div class="metric-lbl">Budget Status</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        is_over = (selected_alg == "Exact (Minimum Cover)" and exact_budget_exceeded) or \
                  (selected_alg == "Approximate (Greedy Heuristic)" and approx_budget_exceeded) or \
                  (selected_alg == "Both (Compare)" and (exact_budget_exceeded or approx_budget_exceeded))
        
        status_color = "#ff3333" if is_over else "#00b4d8"
        status_lbl = "OVER BUDGET" if is_over else "WITHIN BUDGET"
        st.markdown(f"""
        <div class="metric-card" style="border-color: {status_color};">
            <div class="metric-val-white" style="color: {status_color}; font-size: 1.6rem; padding: 0.3rem 0;">{cams_placed} / {camera_budget}</div>
            <div class="metric-lbl">{status_lbl}</div>
        </div>
        """, unsafe_allow_html=True)

# Display budget warning banners
if selected_alg == "Exact (Minimum Cover)":
    if exact_budget_exceeded:
        st.warning(f"⚠️ **Budget Constraint Exceeded!** The Exact Solver requires **{len(exact_cover)}** cameras, but your budget is limited to **{camera_budget}**. A full vertex cover is **impossible** under this budget limit.")
elif selected_alg == "Approximate (Greedy Heuristic)":
    if approx_budget_exceeded:
        st.warning(f"⚠️ **Budget Constraint Exceeded!** The Greedy Solver requires **{len(approx_cover)}** cameras, but your budget is limited to **{camera_budget}**. A full vertex cover is **impossible** under this budget limit.")
else: # Both
    if exact_budget_exceeded or approx_budget_exceeded:
        warn_msg = "⚠️ **Budget Constraint Exceeded!** "
        if exact_budget_exceeded:
            warn_msg += f"Exact Solver requires **{len(exact_cover)}** cameras (Budget: **{camera_budget}**). "
        if approx_budget_exceeded:
            warn_msg += f"Greedy Solver requires **{len(approx_cover)}** cameras (Budget: **{camera_budget}**). "
        warn_msg += "A full vertex cover is **impossible** under this budget limit."
        st.warning(warn_msg)

# ----------------- MAP VISUALIZATION PANEL -----------------
st.markdown('<h3 style="margin-top: 1.5rem; margin-bottom: 0.5rem;">🏢 Building Layout & Camera Placement Maps</h3>', unsafe_allow_html=True)

# Format list representations
c_list = list(compulsory_set)
i_list = list(inaccessible_set)

if selected_alg == "Exact (Minimum Cover)":
    if exact_error:
        st.error(f"⚠️ {exact_error}")
        # Render graph without coverage highlights
        fig = render_plotly_graph(G, None, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig, width='stretch', theme=None)
    else:
        fig = render_plotly_graph(G, exact_cover, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig, width='stretch', theme=None)

elif selected_alg == "Approximate (Greedy Heuristic)":
    if approx_error:
        st.error(f"⚠️ {approx_error}")
        fig = render_plotly_graph(G, None, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig, width='stretch', theme=None)
    else:
        fig = render_plotly_graph(G, approx_cover, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig, width='stretch', theme=None)

else: # Both (Compare)
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.markdown("##### ⚙️ Exact Optimal Cover (Minimum Cameras)")
        if exact_error:
            st.warning(f"Exact Solver Error: {exact_error}")
            fig_exact = render_plotly_graph(G, None, seed, compulsory=c_list, inaccessible=i_list)
        else:
            fig_exact = render_plotly_graph(G, exact_cover, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig_exact, width='stretch', theme=None)
        
    with col_right:
        st.markdown("##### ⚡ Greedy 2-Approximation Cover")
        if approx_error:
            st.warning(f"Approximate Solver Error: {approx_error}")
            fig_approx = render_plotly_graph(G, None, seed, compulsory=c_list, inaccessible=i_list)
        else:
            fig_approx = render_plotly_graph(G, approx_cover, seed, compulsory=c_list, inaccessible=i_list)
        st.plotly_chart(fig_approx, width='stretch', theme=None)

# ----------------- ANALYTICS & PERFORMANCE DASHBOARD -----------------
st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.markdown('### 📊 Analytics & Performance Dashboard', unsafe_allow_html=True)

# Comparison Table Data
exact_row_cams = f"{len(exact_cover)}" if exact_cover is not None else ("Infeasible" if has_infeasible else ("Disabled" if exact_error else "N/A"))
exact_row_time = f"{exact_time:.4f} ms" if exact_cover is not None else "N/A"
exact_row_opt = "100.0% (Optimal)" if exact_cover is not None else "N/A"

approx_row_cams = f"{len(approx_cover)}" if approx_cover is not None else ("Infeasible" if has_infeasible else "N/A")
approx_row_time = f"{approx_time:.4f} ms" if approx_cover is not None else "N/A"

# Calculate accuracy/optimality ratio of Approximate compared to Exact
if exact_cover is not None and approx_cover is not None:
    if len(approx_cover) > 0:
        accuracy = (len(exact_cover) / len(approx_cover)) * 100.0
        approx_row_opt = f"{accuracy:.1f}% (Ratio of Optimal)"
    else:
        approx_row_opt = "100.0% (Empty Graph)"
else:
    approx_row_opt = "N/A (Exact solver disabled/error)"

table_html = f"""
<table class="styled-table">
    <thead>
        <tr>
            <th>Algorithm Name</th>
            <th style="color: #ff6b00;">Cameras Placed (Cover Size)</th>
            <th style="color: #00b4d8;">Execution Time</th>
            <th>Optimality/Accuracy Rating</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><b>Exact Solver</b> (Branch & Bound Backtracking)</td>
            <td style="color: #ff6b00; font-weight: bold;">{exact_row_cams}</td>
            <td style="color: #00b4d8;">{exact_row_time}</td>
            <td><span style="color: #00b4d8;">{exact_row_opt}</span></td>
        </tr>
        <tr>
            <td><b>Approximate Solver</b> (Greedy 2-Approximation)</td>
            <td style="color: #ff6b00; font-weight: bold;">{approx_row_cams}</td>
            <td style="color: #00b4d8;">{approx_row_time}</td>
            <td><span style="color: #ff6b00;">{approx_row_opt}</span></td>
        </tr>
    </tbody>
</table>
"""
st.markdown(table_html, unsafe_allow_html=True)

# ----------------- SIMULATION MODE -----------------
st.markdown('<h4 style="margin-top: 2rem;">⚡ Performance Benchmark (Scaling Simulation)</h4>', unsafe_allow_html=True)
st.markdown('<p style="color: #8b9bb4; font-size: 0.9rem; margin-top: -0.5rem;">Benchmark the execution speeds with dynamic stakeholder constraints enabled across multiple network sizes.</p>', unsafe_allow_html=True)

if st.button("🚀 Run Scaling Performance Simulation"):
    with st.spinner("Running performance benchmarks across 5 graph sizes..."):
        sizes = [5, 10, 15, 20, 25]
        exact_sim_times = []
        approx_sim_times = []
        
        # Benchmark loop
        for s in sizes:
            # Generate test graph with current edge probability
            G_test = generate_building_graph(s, edge_prob, seed=42)
            
            # Deterministically select constraints for this size
            test_comp = set()
            test_inacc = set()
            test_nodes = sorted(list(G_test.nodes()))
            if len(test_nodes) >= 4:
                test_rng = random.Random(42)
                cand_comp = test_rng.sample(test_nodes, 2)
                rem_nodes = [n for n in test_nodes if n not in cand_comp]
                cand_inacc = test_rng.sample(rem_nodes, 2)
                
                if enable_compulsory:
                    test_comp = set(cand_comp)
                if enable_inaccessible:
                    test_inacc = set(cand_inacc)
            
            # Measure Exact
            _, t_exact, err = run_exact_solver(G_test, max_nodes=30, compulsory=test_comp, inaccessible=test_inacc)
            if err:
                t_exact = None
            exact_sim_times.append(t_exact)
            
            # Measure Approx
            _, t_approx, err = run_approx_solver(G_test, compulsory=test_comp, inaccessible=test_inacc)
            if err:
                t_approx = None
            approx_sim_times.append(t_approx)
            
        # Create Plotly Comparison Line Chart
        sim_fig = go.Figure()
        
        # Add Exact times trace
        sim_fig.add_trace(go.Scatter(
            x=sizes,
            y=exact_sim_times,
            mode='lines+markers',
            name='Exact Solver (Branch & Bound)',
            line=dict(color='#ff6b00', width=3),
            marker=dict(size=8, line=dict(color='#ffffff', width=1))
        ))
        
        # Add Approx times trace
        sim_fig.add_trace(go.Scatter(
            x=sizes,
            y=approx_sim_times,
            mode='lines+markers',
            name='Approximate Solver (Greedy 2-Approx)',
            line=dict(color='#00b4d8', width=3),
            marker=dict(size=8, line=dict(color='#ffffff', width=1))
        ))
        
        # Update layout
        sim_fig.update_layout(
            title=dict(
                text="Constraint-based Execution Time vs. Graph Size (Intersections)",
                font=dict(color="#ffffff", size=14)
            ),
            xaxis=dict(
                title=dict(
                    text="Number of Intersections (Nodes)",
                    font=dict(color="#ffffff")
                ),
                tickfont=dict(color="#a0aab2"),
                gridcolor="rgba(255, 255, 255, 0.05)",
                showgrid=True
            ),
            yaxis=dict(
                title=dict(
                    text="Execution Time (milliseconds)",
                    font=dict(color="#ffffff")
                ),
                tickfont=dict(color="#a0aab2"),
                gridcolor="rgba(255, 255, 255, 0.05)",
                showgrid=True,
                type="linear"
            ),
            paper_bgcolor='#121620',
            plot_bgcolor='#121620',
            legend=dict(
                font=dict(color="#ffffff"),
                bgcolor='rgba(0,0,0,0)'
            ),
            margin=dict(t=50, b=50, l=60, r=30)
        )
        
        # Display chart
        st.plotly_chart(sim_fig, width='stretch', theme=None)
        
        # Success message
        st.success("✅ Scaling simulation benchmark complete!")
