"""
Visualization and testing utility for the multi-stop bus route finder.
"""
import matplotlib.pyplot as plt
import folium
import time
import sys
import random
from data_structures import parse_time_to_seconds, seconds_to_time_str
from graph_utils import get_graph
from tabu_search import solve_multi_stop_route, TabuSearch

def visualize_route_map(connections, stops, route_result):
    """
    Create a Folium map visualization of the route.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        route_result: Route result dictionary from solve_multi_stop_route
        
    Returns:
        Folium map object
    """
    if not route_result or not route_result['detailed_path']:
        print("No route to visualize.")
        return None
    
    # Extract coordinates for all stops in the route
    path = route_result['detailed_path']
    visited_stops = set()
    stop_coords = []
    
    for _, _, edge in path:
        origin = edge[3]
        destination = edge[4]
        
        if origin not in visited_stops and origin in stops:
            visited_stops.add(origin)
            if stops[origin].lat and stops[origin].lon:
                stop_coords.append((origin, stops[origin].lat, stops[origin].lon))
        
        if destination not in visited_stops and destination in stops:
            visited_stops.add(destination)
            if stops[destination].lat and stops[destination].lon:
                stop_coords.append((destination, stops[destination].lat, stops[destination].lon))
    
    if not stop_coords:
        print("No coordinates available for the stops in the route.")
        return None
    
    # Create a map centered on the first stop
    center_lat = stop_coords[0][1]
    center_lon = stop_coords[0][2]
    route_map = folium.Map(location=[center_lat, center_lon], zoom_start=13)
    
    # Add markers for each stop
    for i, (name, lat, lon) in enumerate(stop_coords):
        tooltip = f"{i+1}. {name}"
        color = 'green' if i == 0 else 'red' if i == len(stop_coords) - 1 else 'blue'
        folium.Marker(
            location=[lat, lon],
            popup=name,
            tooltip=tooltip,
            icon=folium.Icon(color=color)
        ).add_to(route_map)
    
    # Add lines connecting the stops (for different transportation lines)
    lines = {}
    
    for _, _, edge in path:
        line, _, _, origin, destination, _ = edge
        
        if origin in stops and destination in stops:
            origin_stop = stops[origin]
            dest_stop = stops[destination]
            
            if (origin_stop.lat and origin_stop.lon and 
                dest_stop.lat and dest_stop.lon):
                
                if line not in lines:
                    # Assign a random color for this line
                    r = random.randint(0, 255)
                    g = random.randint(0, 255)
                    b = random.randint(0, 255)
                    color = f'#{r:02x}{g:02x}{b:02x}'
                    lines[line] = {'color': color, 'segments': []}
                
                lines[line]['segments'].append([
                    (origin_stop.lat, origin_stop.lon),
                    (dest_stop.lat, dest_stop.lon)
                ])
    
    # Draw each line with its unique color
    for line_name, line_data in lines.items():
        for segment in line_data['segments']:
            folium.PolyLine(
                segment,
                color=line_data['color'],
                weight=3,
                opacity=0.7,
                tooltip=line_name
            ).add_to(route_map)
    
    return route_map

def compare_tabu_parameters(connections, stops, start_stop, stops_to_visit, start_time, 
                           optimize_for_time=True):
    """
    Compare different Tabu Search parameters and their effect on the solution.
    
    Args:
        connections: Dictionary mapping stop names to connection dictionaries
        stops: Dictionary mapping stop names to Stop objects
        start_stop: Name of the starting stop
        stops_to_visit: List of stop names to visit
        start_time: Start time in seconds from beginning of day
        optimize_for_time: If True, optimize for time; otherwise optimize for transfers
        
    Returns:
        Dictionary with test results
    """
    # Test different tabu list sizes
    tabu_sizes = [5, 10, 15, 20, int(len(stops_to_visit) * 0.8)]
    
    # Test with and without aspiration
    aspirations = [True, False]
    
    # Test different neighborhood strategies
    strategies = ['swap', '2opt', 'insert', 'mixed']
    
    results = []
    
    # Test tabu list sizes
    print("Testing different tabu list sizes...")
    for size in tabu_sizes:
        tabu_search = TabuSearch(connections, stops, tabu_list_size=size)
        result = tabu_search.solve(start_stop, stops_to_visit, start_time, optimize_for_time)
        
        results.append({
            'parameter': 'tabu_size',
            'value': size,
            'total_time': result['total_time'],
            'total_transfers': result['total_transfers'],
            'calculation_time': result['calculation_time'],
            'iterations': result['iterations']
        })
        print(f"Tabu size {size}: Time={result['total_time']}, Transfers={result['total_transfers']}, " 
              f"Calc time={result['calculation_time']:.4f}s, Iterations={result['iterations']}")
    
    # Test aspiration
    print("\nTesting with and without aspiration...")
    for aspiration in aspirations:
        tabu_search = TabuSearch(connections, stops, aspiration=aspiration)
        result = tabu_search.solve(start_stop, stops_to_visit, start_time, optimize_for_time)
        
        results.append({
            'parameter': 'aspiration',
            'value': aspiration,
            'total_time': result['total_time'],
            'total_transfers': result['total_transfers'],
            'calculation_time': result['calculation_time'],
            'iterations': result['iterations']
        })
        print(f"Aspiration {aspiration}: Time={result['total_time']}, Transfers={result['total_transfers']}, " 
              f"Calc time={result['calculation_time']:.4f}s, Iterations={result['iterations']}")
    
    # Create a custom TabuSearch to test different neighborhood strategies
    print("\nTesting different neighborhood strategies...")
    for strategy in strategies:
        # Create a custom TabuSearch with fixed strategy
        tabu_search = TabuSearch(connections, stops)
        
        # Override the _get_neighborhood method to use a specific strategy
        original_get_neighborhood = tabu_search._get_neighborhood
        tabu_search._get_neighborhood = lambda current_solution, _: original_get_neighborhood(current_solution, strategy)
        
        result = tabu_search.solve(start_stop, stops_to_visit, start_time, optimize_for_time)
        
        results.append({
            'parameter': 'strategy',
            'value': strategy,
            'total_time': result['total_time'],
            'total_transfers': result['total_transfers'],
            'calculation_time': result['calculation_time'],
            'iterations': result['iterations']
        })
        print(f"Strategy {strategy}: Time={result['total_time']}, Transfers={result['total_transfers']}, " 
              f"Calc time={result['calculation_time']:.4f}s, Iterations={result['iterations']}")
    
    # Visualize results
    plt.figure(figsize=(15, 10))
    
    # Plot for tabu list size
    plt.subplot(3, 1, 1)
    tabu_size_results = [r for r in results if r['parameter'] == 'tabu_size']
    sizes = [r['value'] for r in tabu_size_results]
    times = [r['total_time'] for r in tabu_size_results]
    calc_times = [r['calculation_time'] for r in tabu_size_results]
    
    plt.plot(sizes, times, 'b-o', label='Total Time (s)')
    plt.plot(sizes, calc_times, 'r-o', label='Calculation Time (s)')
    plt.title('Effect of Tabu List Size')
    plt.xlabel('Tabu List Size')
    plt.ylabel('Time (s)')
    plt.legend()
    plt.grid(True)
    
    # Plot for aspiration
    plt.subplot(3, 1, 2)
    aspiration_results = [r for r in results if r['parameter'] == 'aspiration']
    labels = ['With Aspiration' if r['value'] else 'Without Aspiration' for r in aspiration_results]
    times = [r['total_time'] for r in aspiration_results]
    transfers = [r['total_transfers'] for r in aspiration_results]
    
    x = range(len(labels))
    width = 0.35
    
    plt.bar(x, times, width, label='Total Time (s)')
    plt.bar([i + width for i in x], transfers, width, label='Total Transfers')
    plt.xticks([i + width/2 for i in x], labels)
    plt.title('Effect of Aspiration Criteria')
    plt.ylabel('Value')
    plt.legend()
    plt.grid(True)
    
    # Plot for strategy
    plt.subplot(3, 1, 3)
    strategy_results = [r for r in results if r['parameter'] == 'strategy']
    strategies = [r['value'] for r in strategy_results]
    times = [r['total_time'] for r in strategy_results]
    calc_times = [r['calculation_time'] for r in strategy_results]
    
    x = range(len(strategies))
    width = 0.35
    
    plt.bar(x, times, width, label='Total Time (s)')
    plt.bar([i + width for i in x], calc_times, width, label='Calculation Time (s)')
    plt.xticks([i + width/2 for i in x], strategies)
    plt.title('Effect of Neighborhood Strategy')
    plt.ylabel('Time (s)')
    plt.legend()
    plt.grid(True)
    
    plt.tight_layout()
    
    return {
        'results': results,
        'best_params': {
            'tabu_size': min(tabu_size_results, key=lambda x: x['total_time'])['value'],
            'aspiration': min(aspiration_results, key=lambda x: x['total_time'])['value'],
            'strategy': min(strategy_results, key=lambda x: x['total_time'])['value']
        }
    }

def test_multistop_route_finder():
    """
    Test the multi-stop route finder with different parameters.
    """
    # Load the graph
    csv_filename = "lista1/connection_graph.csv"
    connections, stops = get_graph(csv_file=csv_filename, recalculate=False)
    
    # Test parameters
    # start_stop = "Kliniki - Politechnika Wrocławska"
    # stops_to_visit = ["GALERIA DOMINIKAŃSKA", "Arkady (Capitol)", "Rondo", "PL. GRUNWALDZKI"]
    # start_time_str = "08:00:00"
    # start_time_sec = parse_time_to_seconds(start_time_str)
    # optimize_for_time = True

    start_stop = "Nyska"
    stops_to_visit = ["KRZYKI", "TARNOGAJ", "Kochanowskiego", "PL. GRUNWALDZKI", "Bajana"]
    start_time_str = "17:00:00"
    start_time_sec = parse_time_to_seconds(start_time_str)
    optimize_for_time = True
    
    print(f"Testing multi-stop route from {start_stop}")
    print(f"Stops to visit: {stops_to_visit}")
    print(f"Start time: {start_time_str}")
    print(f"Optimize for: {'time' if optimize_for_time else 'transfers'}")
    print("=" * 80)
    
    # Run the test
    result = solve_multi_stop_route(
        connections,
        stops,
        start_stop, 
        stops_to_visit,
        start_time_sec, 
        optimize_for_time
    )
    
    # Print results
    print("\nResults:")
    print(f"Route: {' -> '.join(result['route'])}")
    print(f"Total travel time: {result['total_time']} seconds ({result['total_time'] // 60} minutes)")
    print(f"Total transfers: {result['total_transfers']}")
    print(f"Calculation time: {result['calculation_time']:.4f} seconds")
    print(f"Iterations: {result['iterations']}")
    
    # Print the detailed route
    print("\nDetailed route:")
    current_line = None
    segment_start = None
    
    for i, (from_stop, to_stop, edge) in enumerate(result['detailed_path']):
        line, dep_time, arr_time, origin, destination, company = edge
        
        # Check if this is a new line segment
        if line != current_line:
            # Print previous segment if exists
            if current_line is not None:
                prev_edge = result['detailed_path'][i-1][2]
                print(f"{current_line}: {segment_start[0]} ({seconds_to_time_str(segment_start[1])}) -> "
                      f"{prev_edge[4]} ({seconds_to_time_str(prev_edge[2])})")
            
            # Start new segment
            current_line = line
            segment_start = (origin, dep_time)
    
    # Print the last segment
    if current_line is not None and result['detailed_path']:
        last_edge = result['detailed_path'][-1][2]
        print(f"{current_line}: {segment_start[0]} ({seconds_to_time_str(segment_start[1])}) -> "
              f"{last_edge[4]} ({seconds_to_time_str(last_edge[2])})")
    
    print("=" * 80)
    print("Testing different Tabu Search parameters...")
    param_results = compare_tabu_parameters(
        connections, stops, start_stop, stops_to_visit, start_time_sec, optimize_for_time
    )
    
    print("\nBest parameters:")
    for param, value in param_results['best_params'].items():
        print(f"{param}: {value}")
    
    # Create a map visualization
    print("\nCreating map visualization...")
    route_map = visualize_route_map(connections, stops, result)
    if route_map:
        route_map.save('list1/visualizations/route_map.html')
        print("Map saved to route_map.html")

if __name__ == "__main__":
    test_multistop_route_finder()