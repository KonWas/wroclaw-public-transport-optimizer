"""
Improved utilities for loading, saving, and manipulating the transport graph.
"""
import csv
import pickle
import math
from data_structures import Stop, parse_time_to_seconds

# Default filename for saving/loading the graph
GRAPH_FILENAME = "list1/graph.pkl"

def load_graph_from_csv(csv_file):
    """
    Loads a CSV file and builds a graph represented as a dictionary with optimized structure:
    {stop_name: {(line, destination): [(departure_time, arrival_time), ...]}
    
    Args:
        csv_file: Path to the CSV file containing transport data
        
    Returns:
        Tuple of (connections, stops) where:
        - connections: Dictionary mapping stop names to dict of (line, dest) -> [(dep, arr), ...]
        - stops: Dictionary mapping stop names to Stop objects with coordinates
    """
    # Create dictionaries to store data
    connections = {}
    stops = {}
    
    with open(csv_file, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            start = row['start_stop']
            end = row['end_stop']
            line = row['line']
            company = row['company']
            
            # Parse times to seconds
            dep_time = parse_time_to_seconds(row['departure_time'])
            arr_time = parse_time_to_seconds(row['arrival_time'])
            
            # Create stop objects if they don't exist
            if start not in stops:
                stops[start] = Stop(start, lat=row['start_stop_lat'], lon=row['start_stop_lon'])
            if end not in stops:
                stops[end] = Stop(end, lat=row['end_stop_lat'], lon=row['end_stop_lon'])
            
            # Add connection to the graph
            if start not in connections:
                connections[start] = {}
            
            # Key for the connection is (line, destination)
            key = (line, end)
            
            # Initialize list if this key doesn't exist yet
            if key not in connections[start]:
                connections[start][key] = []
            
            # Add departure and arrival time
            connections[start][key].append((dep_time, arr_time, company))
    
    # Sort connections by departure time for each (line, destination) pair
    for start in connections:
        for key in connections[start]:
            connections[start][key].sort(key=lambda x: x[0])  # Sort by departure time
    
    return connections, stops

def save_graph(connections, stops, filename=GRAPH_FILENAME):
    """
    Save the graph to a pickle file.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        filename: Path to save the graph (default: GRAPH_FILENAME)
    """
    with open(filename, 'wb') as f:
        pickle.dump((connections, stops), f)

def load_graph(filename=GRAPH_FILENAME):
    """
    Load the graph from a pickle file.
    
    Args:
        filename: Path to load the graph from (default: GRAPH_FILENAME)
        
    Returns:
        Tuple of (connections, stops) dictionaries
    """
    with open(filename, 'rb') as f:
        return pickle.load(f)

def get_graph(csv_file, recalculate=False):
    """
    Get the transport graph, either by loading a cached version or rebuilding from CSV.
    
    Args:
        csv_file: Path to the CSV file containing transport data
        recalculate: If True, rebuild the graph from CSV even if a cached version exists
        
    Returns:
        Tuple of (connections, stops) dictionaries
    """
    if not recalculate:
        try:
            connections, stops = load_graph()
            print("Graph loaded from file.")
            return connections, stops
        except FileNotFoundError:
            print("Graph file not found. Building graph from CSV...")
    else:
        print("Recalculation flag set. Building graph from CSV...")

    # Build graph from CSV
    connections, stops = load_graph_from_csv(csv_file)
    # Save graph for future use
    save_graph(connections, stops)
    print("Graph calculated and saved to file.")
    return connections, stops

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees).
    
    Args:
        lat1: Latitude of point 1
        lon1: Longitude of point 1
        lat2: Latitude of point 2
        lon2: Longitude of point 2
        
    Returns:
        Distance in kilometers
    """
    # Convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371  # Radius of Earth in kilometers
    return c * r

def get_next_connections(connections, stops, current_stop, current_time, current_line=None, transfer_delay=120):
    """
    Get the next available connections from the current stop.
    Only returns the earliest valid departure for each unique (line, destination) pair.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        current_stop: Name of the current stop
        current_time: Current time in seconds
        current_line: Line used to reach the current stop (or None)
        transfer_delay: Time needed for transfers in seconds
        
    Returns:
        List of tuples (destination, edge_cost, total_cost, arrival_time, edge)
        where edge is a tuple (line, departure_time, arrival_time, origin, destination, company)
    """
    # Return empty list if stop not in connections
    if current_stop not in connections:
        return []
    
    result_connections = []
    
    # Check each possible (line, destination) from this stop
    for (line, destination), departures in connections[current_stop].items():
        # Determine if this is a transfer
        is_transfer = current_line is not None and current_line != line
        
        # Calculate earliest possible departure time
        earliest_time = current_time
        if is_transfer:
            earliest_time += transfer_delay
        
        # Find first valid departure
        for dep_time, arr_time, company in departures:
            if dep_time >= earliest_time:
                # Calculate travel and waiting times
                waiting_time = dep_time - current_time
                travel_time = arr_time - dep_time
                
                # For A* and Dijkstra, we need:
                # 1. Edge cost: just this segment's cost
                # 2. Arrival time: when we arrive at the destination
                
                # Create edge information tuple
                edge = (line, dep_time, arr_time, current_stop, destination, company)
                
                # Calculate edge cost (time for this segment including any waiting)
                edge_cost = waiting_time + travel_time
                
                # Calculate arrival timestamp
                arrival_time = arr_time
                
                # Add to result list
                result_connections.append((destination, edge_cost, edge_cost, arrival_time, edge))
                
                # Only take the first valid departure for each (line, destination)
                break
    
    return result_connections

def estimate_travel_time(stops, from_stop, to_stop):
    """
    Estimate travel time between stops based on geographic distance.
    
    Args:
        stops: Dictionary mapping stop names to Stop objects
        from_stop: Starting stop name
        to_stop: Destination stop name
        
    Returns:
        Estimated travel time in seconds
    """
    if from_stop not in stops or to_stop not in stops:
        return 0
    
    # Get coordinates
    from_lat = stops[from_stop].lat
    from_lon = stops[from_stop].lon
    to_lat = stops[to_stop].lat
    to_lon = stops[to_stop].lon
    
    if from_lat is None or from_lon is None or to_lat is None or to_lon is None:
        return 0
    
    # Calculate distance
    distance_km = haversine_distance(from_lat, from_lon, to_lat, to_lon)
    
    # Assume average speed of 20 km/h (5.55 m/s)
    # Convert to seconds: distance (km) / speed (km/s)
    avg_speed_km_sec = 20 / 3600  # 20 km/h in km/s
    estimated_time = distance_km / avg_speed_km_sec
    
    return int(estimated_time)