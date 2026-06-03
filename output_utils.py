"""
Utilities for formatting and printing output.
"""
import sys
from data_structures import seconds_to_time_str

def print_route(result, start_stop, start_time_str, transfer_delay=120):
    """
    Print the route information in the required format.
    
    Args:
        result: Dictionary containing the path and other information
        start_stop: Name of the starting stop
        start_time_str: Starting time as a string in format HH:MM:SS
        transfer_delay: Time in seconds needed for changing lines (default: 120 seconds)
    """
    if result['path'] is None:
        print("No route found.")
        return
    
    path = result['path']
    
    # Initialize current line and segment
    current_line = None
    current_segment = None
    
    # Initialize route segments
    route_segments = []
    
    for prev_stop, curr_stop, edge in path:
        # Check if this is a new line (or the first line)
        if current_line != edge.line:
            # If we had a previous segment, add it to route segments
            if current_segment is not None:
                route_segments.append(current_segment)
            
            # Start a new segment
            current_segment = {
                'line': edge.line,
                'company': edge.company,
                'boarding_stop': prev_stop,
                'boarding_time': edge.departure_time,
                'alighting_stop': curr_stop,
                'alighting_time': edge.arrival_time
            }
        else:
            # Update the alighting information of the current segment
            current_segment['alighting_stop'] = curr_stop
            current_segment['alighting_time'] = edge.arrival_time
        
        # Update current line
        current_line = edge.line
    
    # Add the last segment
    if current_segment is not None:
        route_segments.append(current_segment)
    
    # Print the route segments
    for segment in route_segments:
        boarding_time_str = seconds_to_time_str(segment['boarding_time'])
        alighting_time_str = seconds_to_time_str(segment['alighting_time'])
        
        print(f"{segment['line']}, {boarding_time_str}, {segment['boarding_stop']}, "
              f"{alighting_time_str}, {segment['alighting_stop']}")
    
    # Print cost and calculation time on stderr
    total_time_min = result['total_time'] // 60
    print(f"Total travel time: {total_time_min} minutes", file=sys.stderr)
    print(f"Total transfers: {result['total_transfers']}", file=sys.stderr)
    print(f"Calculation time: {result['calculation_time']:.4f} seconds", file=sys.stderr)