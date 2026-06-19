import networkx as nx
import time

def apply_stakeholder_reduction(G: nx.Graph, compulsory: set, inaccessible: set):
    """
    Reduces the graph based on compulsory and inaccessible camera node constraints.
    
    Args:
        G: Original undirected Graph.
        compulsory: Nodes that MUST have a camera.
        inaccessible: Nodes that CANNOT have a camera.
        
    Returns:
        C_force: Expanded set of forced nodes (compulsory + neighbors of inaccessible).
        G_rem: Remaining subgraph containing only edges not yet covered.
        
    Raises:
        ValueError: If constraints make a vertex cover impossible (infeasible).
    """
    comp = set(compulsory) if compulsory is not None else set()
    inacc = set(inaccessible) if inaccessible is not None else set()
    
    # 1. Check if any corridor (edge) connects two inaccessible intersections
    for u, v in G.edges():
        if u in inacc and v in inacc:
            raise ValueError(f"Infeasible: Corridor exists directly between two inaccessible intersections ({u} and {v}). No camera can monitor it.")
            
    # 2. Neighbors of inaccessible intersections must have cameras (forced compulsory)
    forced = set()
    for u in inacc:
        for v in G.neighbors(u):
            forced.add(v)
            
    C_force = comp | forced
    
    # 3. Check for conflict: a forced camera node is marked inaccessible
    conflict = C_force & inacc
    if conflict:
        raise ValueError(f"Infeasible: Intersections {conflict} are forced to have cameras (either compulsory or neighbor of inaccessible) but are marked inaccessible.")
        
    # 4. Construct reduced graph of remaining uncovered corridors
    G_rem = nx.Graph()
    for u, v in G.edges():
        if u not in C_force and v not in C_force:
            G_rem.add_edge(u, v)
            
    return C_force, G_rem

def exact_vertex_cover(G: nx.Graph, max_nodes: int = 25, compulsory: set = None, inaccessible: set = None) -> list:
    """
    Finds the absolute minimum vertex cover of G subject to stakeholder constraints
    using branch-and-bound backtracking on the reduced subgraph.
    """
    if G.number_of_nodes() > max_nodes:
        raise ValueError(f"Graph size ({G.number_of_nodes()} nodes) exceeds the safety limit of {max_nodes} nodes for Exact Solver.")
        
    # Apply mathematical reduction
    C_force, G_rem = apply_stakeholder_reduction(G, compulsory, inaccessible)
    
    # Filter active nodes in remaining graph
    active_nodes = [node for node in G_rem.nodes() if G_rem.degree(node) > 0]
    if not active_nodes:
        return list(C_force)
        
    best_cover = set(active_nodes)
    adj = {node: set(G_rem.neighbors(node)) for node in active_nodes}
    
    def search(cover):
        nonlocal best_cover
        
        # Bounding
        if len(cover) >= len(best_cover):
            return
            
        # Find node with maximum degree in remaining graph
        max_deg = 0
        pivot = None
        for node in adj:
            if node not in cover:
                deg = sum(1 for nbr in adj[node] if nbr not in cover)
                if deg > max_deg:
                    max_deg = deg
                    pivot = node
                    
        # Base case
        if pivot is None or max_deg == 0:
            if len(cover) < len(best_cover):
                best_cover = cover.copy()
            return
            
        # Branch 1: Add pivot to cover
        cover.add(pivot)
        search(cover)
        cover.remove(pivot)
        
        # Branch 2: Exclude pivot (add all its neighbors)
        neighbors = [nbr for nbr in adj[pivot] if nbr not in cover]
        if len(cover) + len(neighbors) < len(best_cover):
            cover.update(neighbors)
            search(cover)
            for nbr in neighbors:
                cover.remove(nbr)

    search(set())
    return list(best_cover | C_force)

def approximate_vertex_cover(G: nx.Graph, compulsory: set = None, inaccessible: set = None) -> list:
    """
    Computes a vertex cover subject to stakeholder constraints using the
    greedy 2-approximation algorithm on the reduced subgraph.
    """
    C_force, G_rem = apply_stakeholder_reduction(G, compulsory, inaccessible)
    
    cover = set()
    edges = set(G_rem.edges())
    
    while edges:
        u, v = next(iter(edges))
        cover.add(u)
        cover.add(v)
        edges = {e for e in edges if e[0] != u and e[0] != v and e[1] != u and e[1] != v}
        
    return list(cover | C_force)

def run_exact_solver(G: nx.Graph, max_nodes: int = 25, compulsory: set = None, inaccessible: set = None):
    """
    Runs the exact solver and measures execution time.
    """
    t0 = time.perf_counter()
    try:
        cover = exact_vertex_cover(G, max_nodes, compulsory, inaccessible)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return cover, elapsed_ms, None
    except Exception as e:
        return None, 0.0, str(e)

def run_approx_solver(G: nx.Graph, compulsory: set = None, inaccessible: set = None):
    """
    Runs the approximate solver and measures execution time.
    """
    t0 = time.perf_counter()
    try:
        cover = approximate_vertex_cover(G, compulsory, inaccessible)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return cover, elapsed_ms, None
    except Exception as e:
        return None, 0.0, str(e)
