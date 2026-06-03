"""
Main entry point for the multi-stop bus route finder application.
This program finds the optimal route that starts at a specified stop,
visits all requested stops, and returns to the starting point.
"""
import sys
import time
from data_structures import parse_time_to_seconds, seconds_to_time_str
from graph_utils import get_graph
from tabu_search import solve_multi_stop_route, print_solution

def format_multi_stop_route(result, start_time):
    """
    Format and print the multi-stop route according to assignment requirements.
    Also validates that all transfers respect the minimum transfer time.
    
    Args:
        result: Dictionary containing the detailed path and other information
        start_time: Starting time in seconds
    """
    if not result or not result['detailed_path']:
        print("No route found.")
        return
    
    path = result['detailed_path']
    
    # Initialize variables to track segments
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

def check_transfer_times(path, transfer_delay=120):
    """
    Verify that all transfers in the path respect the minimum transfer time.
    Prints warnings for any violations.
    
    Args:
        path: List of path segments [(from_stop, to_stop, edge), ...]
        transfer_delay: Minimum transfer time in seconds
        
    Returns:
        True if all transfers are valid, False otherwise
    """
    current_line = None
    previous_arrival_time = None
    previous_stop = None
    all_valid = True
    
    for i, (from_stop, to_stop, edge) in enumerate(path):
        line, dep_time, arr_time, origin, destination, company = edge
        
        # Check if this is a new line segment (transfer)
        if current_line is not None and line != current_line:
            # Check if transfer time is respected
            if previous_arrival_time is not None and dep_time - previous_arrival_time < transfer_delay:
                print(f"Warning: Transfer at {origin} has only {dep_time - previous_arrival_time} seconds between lines {current_line} and {line}.", 
                      file=sys.stderr)
                all_valid = False
        
        # Update tracking variables
        current_line = line
        previous_arrival_time = arr_time
        previous_stop = destination
    
    return all_valid

def main():
    """
    Main function for the multi-stop bus route finder.
    Reads inputs, loads the graph, and finds the optimal route visiting all stops.
    """
    try:
        # Read inputs (4 lines as specified in the assignment)
        start_stop = input().strip()
        stops_to_visit_str = input().strip()
        optimization_criterion = input().strip().lower()
        start_time_str = input().strip()
        
        # Parse stops to visit (semicolon-separated)
        stops_to_visit = [stop.strip() for stop in stops_to_visit_str.split(';') if stop.strip()]
        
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
        
        # Check if all stops exist in the graph
        all_stops = [start_stop] + stops_to_visit
        for stop in all_stops:
            if stop not in stops:
                print(f"Error: Stop '{stop}' not found in the graph.")
                sys.exit(1)
        
        # Determine optimization flag
        optimize_for_time = optimization_criterion == 't'
        
        # Define parameters
        tabu_list_size = min(20, max(5, len(stops_to_visit)))
        transfer_delay = 120  # 2 minutes in seconds
        
        # Find the optimal route
        result = solve_multi_stop_route(
            connections,
            stops,
            start_stop, 
            stops_to_visit,
            start_time_sec, 
            optimize_for_time,
            tabu_list_size=tabu_list_size,
            aspiration=True,
            transfer_delay=transfer_delay
        )
        
        # Print the route
        if result and result['detailed_path']:
            # Verify transfer times
            valid_transfers = check_transfer_times(result['detailed_path'], transfer_delay)
            
            # Format and print the route
            format_multi_stop_route(result, start_time_sec)
            
            # Print statistics to stderr
            print(f"Total travel time: {result['total_time'] // 60} minutes (includes all waiting times)", file=sys.stderr)
            print(f"Total transfers: {result['total_transfers']}", file=sys.stderr)
            print(f"Calculation time: {result['calculation_time']:.4f} seconds", file=sys.stderr)
            print(f"Iterations: {result['iterations']}", file=sys.stderr)
        
            print_solution(result)
        else:
            print("No route found.")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()