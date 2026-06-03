"""
Path-finding algorithms for the bus route finder.
Includes Dijkstra's and A* algorithms with robust path reconstruction.
"""
import heapq
import time
import sys
from data_structures import seconds_to_time_str

def dijkstra_shortest_path(connections, stops, start_stop, end_stop, start_time, optimize_for_time=True, transfer_delay=120):
    """
    Find the shortest path from start_stop to end_stop using Dijkstra's algorithm.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        start_stop: Name of the starting stop
        end_stop: Name of the destination stop
        start_time: Start time in seconds from beginning of day
        optimize_for_time: If True, optimize for minimum travel time; otherwise optimize for minimum transfers
        transfer_delay: Time in seconds needed for changing lines (default: 120 seconds)
        
    Returns:
        Dictionary with path information, travel time, transfer count, and calculation time
    """
    # Start timing the algorithm
    calculation_start = time.time()
    
    # Import get_next_connections from graph_utils here to avoid circular imports
    from graph_utils import get_next_connections
    
    # Priority queue for Dijkstra's algorithm
    # Format: (priority, unique_id, current_stop, current_time, current_line, path)
    # The path is a list of tuples (from_stop, to_stop, edge)
    unique_counter = 0
    priority_queue = [(0, unique_counter, start_stop, start_time, None, [])]
    unique_counter += 1
    
    # Track visited states to avoid cycles
    # Key is (stop, line)
    visited = {}
    
    # Add a max iterations guard to prevent infinite loops
    max_iterations = 50000
    iteration_count = 0
    
    while priority_queue and iteration_count < max_iterations:
        iteration_count += 1
        
        # Get the node with the lowest priority (cost)
        priority, _, current_stop, current_time, current_line, path = heapq.heappop(priority_queue)
        
        # If we've reached the destination, return the path
        if current_stop == end_stop:
            # Calculate total travel time and transfers
            total_time = 0
            previous_line = None
            total_transfers = 0
            
            if path:
                # Add initial waiting time
                first_edge = path[0][2]
                line, dep_time, arr_time, origin, destination, _ = first_edge
                waiting_time = dep_time - start_time
                total_time += waiting_time
                
                # Process all segments
                for prev_stop, curr_stop, edge in path:
                    line, dep_time, arr_time, origin, destination, _ = edge
                    
                    # Add travel time
                    travel_time = arr_time - dep_time
                    total_time += travel_time
                    
                    # Count transfers (when line changes)
                    if previous_line is not None and previous_line != line:
                        total_transfers += 1
                    
                    previous_line = line
            
            # Return the results
            calculation_time = time.time() - calculation_start
            
            return {
                'path': path,
                'total_time': total_time,
                'total_transfers': total_transfers,
                'calculation_time': calculation_time
            }
        
        # Create a state key that includes stop and line
        state_key = (current_stop, current_line)
        
        # Skip if we've already processed this state with a better cost
        if state_key in visited and priority >= visited[state_key]:
            continue
        
        # Mark this state as visited with its cost
        visited[state_key] = priority
        
        # Get valid edges from the current node - only earliest departure for each line/destination
        valid_connections = get_next_connections(
            connections, stops, current_stop, current_time, current_line, transfer_delay
        )
        
        for next_stop, edge_cost, _, arrival_time, edge in valid_connections:
            line, dep_time, arr_time, origin, destination, company = edge
            
            # Determine if this is a transfer
            is_transfer = current_line is not None and current_line != line
            
            # Calculate transfer count
            transfers_so_far = 0
            prev_line = None
            for _, _, prev_edge in path:
                if prev_line is not None and prev_edge[0] != prev_line:
                    transfers_so_far += 1
                prev_line = prev_edge[0]
            
            # Add this transfer if needed
            new_transfers = transfers_so_far + (1 if is_transfer else 0)
            
            # Calculate cost based on optimization criteria
            if optimize_for_time:
                # For time optimization, calculate the full travel time from start to arrival
                # This properly includes waiting time for the first bus/tram
                full_travel_time = arrival_time - start_time
                cost = full_travel_time
            else:
                # For transfer optimization, cost is primarily the number of transfers
                # with time as a secondary factor
                cost = new_transfers * 100000 + (arrival_time - start_time) / 100
            
            # Create a new path with this edge
            new_path = path + [(current_stop, next_stop, edge)]
            
            # Create a key for the new state
            new_state_key = (next_stop, line)
            
            # Check if this is a better path to the next stop
            if new_state_key not in visited or cost < visited[new_state_key]:
                # Add to priority queue with appropriate priority
                heapq.heappush(priority_queue, (cost, unique_counter, next_stop, arrival_time, line, new_path))
                unique_counter += 1
    
    # If we get here, no path was found, or we hit max iterations
    if iteration_count >= max_iterations:
        print(f"Warning: Reached maximum iterations ({max_iterations})", file=sys.stderr)
        
    calculation_time = time.time() - calculation_start
    return {
        'path': None,
        'total_time': None,
        'total_transfers': None,
        'calculation_time': calculation_time
    }

def a_star_shortest_path(connections, stops, start_stop, end_stop, start_time, optimize_for_time=True, transfer_delay=120):
    """
    Find the shortest path from start_stop to end_stop using A* algorithm.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        start_stop: Name of the starting stop
        end_stop: Name of the destination stop
        start_time: Start time in seconds from beginning of day
        optimize_for_time: If True, optimize for minimum travel time; otherwise optimize for minimum transfers
        transfer_delay: Time in seconds needed for changing lines (default: 120 seconds)
        
    Returns:
        Dictionary with path information, travel time, transfer count, and calculation time
    """
    # Start timing the algorithm
    calculation_start = time.time()
    
    # Check if both stops exist
    if start_stop not in stops or end_stop not in stops:
        print(f"Error: One of the stops not found in the graph.", file=sys.stderr)
        return None
    
    # Get coordinates for heuristic calculation
    end_lat = stops[end_stop].lat
    end_lon = stops[end_stop].lon
    
    if end_lat is None or end_lon is None:
        print("Warning: Destination coordinates missing, using Dijkstra's algorithm instead.", file=sys.stderr)
        return dijkstra_shortest_path(connections, stops, start_stop, end_stop, start_time, optimize_for_time, transfer_delay)
    
    # Import get_next_connections and estimate_travel_time from graph_utils here to avoid circular imports
    from graph_utils import get_next_connections, estimate_travel_time
    
    # Priority queue for A* algorithm
    # Format: (f_score, unique_id, current_stop, current_time, current_line, path)
    # The path is a list of tuples (from_stop, to_stop, edge)
    unique_counter = 0
    priority_queue = [(0, unique_counter, start_stop, start_time, None, [])]
    unique_counter += 1
    
    # Track visited states to avoid cycles
    # Key is (stop, line)
    visited = {}
    
    # Track actual cost (g_score) from start to each state
    g_scores = {(start_stop, None): 0}
    
    # Add a max iterations guard to prevent infinite loops
    max_iterations = 50000
    iteration_count = 0
    
    while priority_queue and iteration_count < max_iterations:
        iteration_count += 1
        
        # Get the node with the lowest f_score
        f_score, _, current_stop, current_time, current_line, path = heapq.heappop(priority_queue)
        
        # If we've reached the destination, return the path
        if current_stop == end_stop:
            # Calculate total travel time and transfers
            total_time = 0
            previous_line = None
            total_transfers = 0
            
            if path:
                # Add initial waiting time
                first_edge = path[0][2]
                line, dep_time, arr_time, origin, destination, _ = first_edge
                waiting_time = dep_time - start_time
                total_time += waiting_time
                
                # Process all segments
                for prev_stop, curr_stop, edge in path:
                    line, dep_time, arr_time, origin, destination, _ = edge
                    
                    # Add travel time
                    travel_time = arr_time - dep_time
                    total_time += travel_time
                    
                    # Count transfers (when line changes)
                    if previous_line is not None and previous_line != line:
                        total_transfers += 1
                    
                    previous_line = line
            
            # Return the results
            calculation_time = time.time() - calculation_start
            
            return {
                'path': path,
                'total_time': total_time,
                'total_transfers': total_transfers,
                'calculation_time': calculation_time
            }
        
        # Create a state key that includes stop and line
        state_key = (current_stop, current_line)
        
        # Skip if we don't have a g_score for this state (should never happen, but just in case)
        if state_key not in g_scores:
            continue
            
        # Get g_score (actual cost from start to current node)
        g_score = g_scores[state_key]
        
        # Skip if we've already processed this state with a better cost
        if state_key in visited and g_score >= visited[state_key]:
            continue
        
        # Mark this state as visited with its cost
        visited[state_key] = g_score
        
        # Get valid edges from the current node - only earliest departure for each line/destination
        valid_connections = get_next_connections(
            connections, stops, current_stop, current_time, current_line, transfer_delay
        )
        
        for next_stop, edge_cost, _, arrival_time, edge in valid_connections:
            line, dep_time, arr_time, origin, destination, company = edge
            
            # Skip if the neighbor has no coordinates for heuristic
            if next_stop not in stops or stops[next_stop].lat is None or stops[next_stop].lon is None:
                continue
                
            # Determine if this is a transfer
            is_transfer = current_line is not None and current_line != line
            
            # Calculate transfer count
            transfers_so_far = 0
            prev_line = None
            for _, _, prev_edge in path:
                if prev_line is not None and prev_edge[0] != prev_line:
                    transfers_so_far += 1
                prev_line = prev_edge[0]
            
            # Add this transfer if needed
            new_transfers = transfers_so_far + (1 if is_transfer else 0)
            
            # Calculate the actual cost to reach the neighbor (g_score)
            if optimize_for_time:
                # For time optimization, g_score is the total travel time from start
                # This includes the waiting time for the initial bus/tram
                tentative_g_score = arrival_time - start_time
            else:
                # For transfer optimization, g_score is primarily the number of transfers
                # with time as a secondary factor
                tentative_g_score = new_transfers * 100000 + (arrival_time - start_time) / 100
            
            # Create a new path with this edge
            new_path = path + [(current_stop, next_stop, edge)]
            
            # Create a key for the new state
            new_state_key = (next_stop, line)
            
            # Check if this path is better than any previously found path to this state
            if new_state_key not in g_scores or tentative_g_score < g_scores[new_state_key]:
                # Update the best path to this state
                g_scores[new_state_key] = tentative_g_score
                
                # Calculate heuristic (h_score)
                if optimize_for_time:
                    # Use distance-based heuristic
                    h_score = estimate_travel_time(stops, next_stop, end_stop)
                else:
                    # For transfer optimization, check if we can reach destination directly
                    can_reach_directly = False
                    if next_stop in connections:
                        for key in connections[next_stop]:
                            if key[0] == line and key[1] == end_stop:
                                can_reach_directly = True
                                break
                    
                    if can_reach_directly:
                        # Direct line available - no more transfers needed
                        h_score = 0
                    else:
                        # If no direct line, set a minimum of 1 more transfer
                        h_score = 100000  # One more transfer
                
                # Calculate f_score = g_score + h_score
                f = tentative_g_score + h_score
                
                # Add to priority queue with f_score as priority
                heapq.heappush(priority_queue, (f, unique_counter, next_stop, arrival_time, line, new_path))
                unique_counter += 1
    
    # If we get here, no path was found, or we hit max iterations
    if iteration_count >= max_iterations:
        print(f"Warning: Reached maximum iterations ({max_iterations})", file=sys.stderr)
    
    calculation_time = time.time() - calculation_start
    return {
        'path': None,
        'total_time': None,
        'total_transfers': None,
        'calculation_time': calculation_time
    }