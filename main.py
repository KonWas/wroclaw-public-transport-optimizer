"""
Main entry point for the bus route finder application.
Improved version with optimized graph structure and algorithms.
"""
import sys
import time
from data_structures import parse_time_to_seconds, seconds_to_time_str
from graph_utils import get_graph
from algorithms import a_star_shortest_path, dijkstra_shortest_path

def format_route(path, start_time):
    """
    Format and print the route according to assignment requirements.
    
    Args:
        path: List of path segments [(from_stop, to_stop, edge), ...]
        start_time: Starting time in seconds
    """
    if not path:
        print("No route found.")
        return
    
    current_line = None
    segment_start = None
    
    for i, (from_stop, to_stop, edge) in enumerate(path):
        line, dep_time, arr_time, origin, destination, company = edge
        
        # Check if this is a new line segment
        if line != current_line:
            # Print previous segment if exists
            if current_line is not None:
                prev_edge = path[i-1][2]
                print(f"{current_line}, {seconds_to_time_str(segment_start[1])}, "
                      f"{segment_start[0]}, {seconds_to_time_str(prev_edge[2])}, "
                      f"{prev_edge[4]}")
            
            # Start new segment
            current_line = line
            segment_start = (origin, dep_time)
    
    # Print the last segment
    if current_line is not None:
        last_edge = path[-1][2]
        print(f"{current_line}, {seconds_to_time_str(segment_start[1])}, "
              f"{segment_start[0]}, {seconds_to_time_str(last_edge[2])}, "
              f"{last_edge[4]}")

def main():
    """
    Main function for the bus route finder.
    Parses command line arguments, loads the graph, and finds the shortest path.
    """
    # Check if the correct number of arguments are provided
    if len(sys.argv) != 5:
        print("Usage: python main.py <start_stop> <end_stop> <optimization_criterion> <start_time>")
        print("optimization_criterion: 't' for time, 'p' for transfers")
        sys.exit(1)
    
    # Parse arguments
    start_stop = sys.argv[1]
    end_stop = sys.argv[2]
    optimization_criterion = sys.argv[3].lower()
    start_time_str = sys.argv[4]
    
    # Validate optimization criterion
    if optimization_criterion not in ['t', 'p']:
        print("Invalid optimization criterion. Use 't' for time or 'p' for transfers.")
        sys.exit(1)
    
    # Validate and parse start time
    try:
        start_time_sec = parse_time_to_seconds(start_time_str)
    except ValueError as e:
        print(f"Invalid start time format: {e}")
        sys.exit(1)
    
    # Load the graph
    csv_filename = "lista1/connection_graph.csv"
    try:
        connections, stops = get_graph(csv_file=csv_filename, recalculate=False)
    except Exception as e:
        print(f"Error loading graph: {e}")
        sys.exit(1)
    
    # Check if the stops exist in the graph
    if start_stop not in stops:
        print(f"Error: Start stop '{start_stop}' not found in the graph.")
        sys.exit(1)
    if end_stop not in stops:
        print(f"Error: End stop '{end_stop}' not found in the graph.")
        sys.exit(1)
    
    # Determine optimization flag
    optimize_for_time = optimization_criterion == 't'
    
    # Define transfer delay (time needed to change lines)
    transfer_delay = 120  # 2 minutes in seconds
    
    # Find the shortest path using A* algorithm
    result = a_star_shortest_path(
        connections,
        stops,
        start_stop, 
        end_stop, 
        start_time_sec, 
        optimize_for_time,
        transfer_delay
    )
    
    # If A* fails, try Dijkstra's algorithm
    if result is None or result['path'] is None:
        print("A* algorithm failed to find a path. Trying Dijkstra's algorithm...", file=sys.stderr)
        result = dijkstra_shortest_path(
            connections,
            stops,
            start_stop, 
            end_stop, 
            start_time_sec, 
            optimize_for_time,
            transfer_delay
        )
    
    # Print the route
    if result and result['path']:
        format_route(result['path'], start_time_sec)
        
        # Calculate total travel time from start time to arrival at final destination
        if result['path']:
            final_edge = result['path'][-1][2]
            _, _, arr_time, _, _, _ = final_edge
            total_travel_time = arr_time - start_time_sec
            
            # Print statistics to stderr
            print(f"Total travel time: {total_travel_time // 60} minutes", file=sys.stderr)
            print(f"Total transfers: {result['total_transfers']}", file=sys.stderr)
            print(f"Calculation time: {result['calculation_time']:.4f} seconds", file=sys.stderr)
        else:
            print(f"Total travel time: {result['total_time'] // 60} minutes", file=sys.stderr)
            print(f"Total transfers: {result['total_transfers']}", file=sys.stderr)
            print(f"Calculation time: {result['calculation_time']:.4f} seconds", file=sys.stderr)
    else:
        print("No route found.")

if __name__ == "__main__":
    main()