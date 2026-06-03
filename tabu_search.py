import sys
import time
import heapq
import random
from itertools import permutations
from data_structures import parse_time_to_seconds, seconds_to_time_str
from graph_utils import get_graph, get_next_connections
from algorithms import dijkstra_shortest_path, a_star_shortest_path

class TabuSearch:
    def __init__(self, connections, stops, tabu_list_size=7, aspiration=True, 
                 max_iterations=100, max_no_improvement=30, transfer_delay=120, epsilon=120, min_wait=120):
        self.connections = connections
        self.stops = stops
        self.tabu_list = []
        self.tabu_list_size = tabu_list_size if tabu_list_size else 7
        self.aspiration = aspiration
        self.max_iterations = max_iterations
        self.max_no_improvement = max_no_improvement
        self.transfer_delay = transfer_delay
        self.epsilon = epsilon
        self.min_wait = min_wait
        self.best_solution = None
        self.best_cost = float('inf')
        self.best_detailed_path = None
        self.iteration_count = 0
        self.cost_cache = {}
        self.search_algorithm = a_star_shortest_path

    def _calculate_route_cost(self, solution_indices, stops_to_visit, start_stop, start_time, optimize_for_time=True):
        """
        Calculates the cost of a route represented as a permutation of station indices.
        The route always starts and ends at start_stop.
        """
        # Convert indices to station names
        ordered_stops = []
        for idx in solution_indices:
            ordered_stops.append(stops_to_visit[idx])
        
        # Full route: start_stop -> ordered_stops -> start_stop
        route = [start_stop] + ordered_stops + [start_stop]
        route_tuple = tuple(route)
        
        # Check cache
        if route_tuple in self.cost_cache:
            return self.cost_cache[route_tuple]
        
        total_time = 0
        total_transfers = 0
        detailed_path = []
        last_arrival_time = start_time
        
        # Calculate cost for each segment
        for i in range(len(route) - 1):
            from_stop = route[i]
            to_stop = route[i + 1]
            
            # For the first segment, we don't add minimum transfer time
            earliest_departure_time = last_arrival_time
            if i > 0:  # For subsequent segments, add minimum transfer time
                earliest_departure_time = last_arrival_time + self.min_wait
            
            # Find the shortest path
            path_result = self.search_algorithm(
                self.connections,
                self.stops,
                from_stop,
                to_stop,
                earliest_departure_time,
                optimize_for_time,
                self.transfer_delay
            )
            
            # Check if a path was found
            if not path_result['path']:
                return {
                    'total_time': float('inf'),
                    'total_transfers': float('inf'),
                    'detailed_path': None,
                    'route': route
                }
            
            # Update the last arrival time
            if path_result['path']:
                last_edge = path_result['path'][-1]
                _, _, edge_data = last_edge
                _, _, arrival_time, _, _, _ = edge_data
                last_arrival_time = arrival_time
            
            # Add time and transfers for this segment
            total_time += path_result['total_time']
            total_transfers += path_result.get('transfers', 0)
            detailed_path.extend(path_result['path'])
        
        # Total journey time is the difference between the last arrival and start time
        total_journey_time = last_arrival_time - start_time
        
        result = {
            'total_time': total_journey_time,
            'total_transfers': total_transfers,
            'detailed_path': detailed_path,
            'route': route
        }
        
        # Add to cache
        self.cost_cache[route_tuple] = result
        return result
    
    def _get_neighbors_tabu_slice(self, solution, slice_size=10):
        """
        Generate neighborhood by swapping pairs of positions.
        """
        neighbors = []
        n = len(solution)
        
        # Generate all possible swaps
        for i in range(n - 1):
            for j in range(i + 1, n):
                neighbor = solution.copy()
                neighbor[i], neighbor[j] = neighbor[j], neighbor[i]
                move = (i, j)
                neighbors.append((move, neighbor))
        
        # If we have too many neighbors, randomly select a subset
        if slice_size < len(neighbors):
            neighbors = random.sample(neighbors, slice_size)
            
        return neighbors
    
    def _solve_exhaustive(self, stops_to_visit, start_stop, start_time, optimize_for_time=True):
        """
        For small number of stops (<=4), use exhaustive search to find the optimal solution.
        """
        calculation_start = time.time()
        
        # Generate all possible permutations of stops
        n = len(stops_to_visit)
        all_permutations = list(permutations(range(n)))
        
        best_solution = None
        best_cost = float('inf')
        best_detailed_path = None
        best_route = None
        
        print(f"Evaluating all {len(all_permutations)} permutations...")
        
        # Evaluate each permutation
        for perm in all_permutations:
            solution = list(perm)
            cost_data = self._calculate_route_cost(solution, stops_to_visit, start_stop, start_time, optimize_for_time)
            cost = cost_data['total_time'] if optimize_for_time else cost_data['total_transfers']
            
            if cost < best_cost:
                best_solution = solution
                best_cost = cost
                best_detailed_path = cost_data['detailed_path']
                best_route = cost_data['route']
        
        self.best_solution = best_solution
        self.best_cost = best_cost
        self.best_detailed_path = best_detailed_path
        self.best_route = best_route
        self.iteration_count = len(all_permutations)
        
        # Prepare result similar to tabu search
        best_ordered_stops = []
        for idx in self.best_solution:
            best_ordered_stops.append(stops_to_visit[idx])
        
        best_route = [start_stop] + best_ordered_stops + [start_stop]
        
        # Prepare detailed information about the route
        route_details = []
        if self.best_detailed_path:
            current_line = None
            previous_arrival = None
            
            for i, edge in enumerate(self.best_detailed_path):
                from_stop, to_stop, edge_data = edge
                line, dep_time, arr_time, duration, is_transfer, transfer_time = edge_data
                
                # Calculate waiting time
                wait_time = 0
                if previous_arrival is not None:
                    wait_time = dep_time - previous_arrival
                    # Check minimum transfer time for transfers
                    if wait_time < self.min_wait and line != current_line and i > 0:
                        print(f"Warning: Transfer at {from_stop} has only {wait_time} seconds between lines {current_line} and {line}.")
                
                route_details.append({
                    'line': line,
                    'from_stop': from_stop,
                    'to_stop': to_stop,
                    'departure': dep_time,
                    'arrival': arr_time,
                    'duration': duration,
                    'is_transfer': is_transfer,
                    'transfer_time': wait_time if line != current_line and i > 0 else 0,
                    'wait_time': wait_time,
                    'departure_str': seconds_to_time_str(dep_time),
                    'arrival_str': seconds_to_time_str(arr_time)
                })
                
                current_line = line
                previous_arrival = arr_time
        
        calculation_time = time.time() - calculation_start
        
        # Calculate the actual number of transfers
        real_transfers = 0
        prev_line = None
        for detail in route_details:
            if prev_line and detail['line'] != prev_line:
                real_transfers += 1
            prev_line = detail['line']
        
        return {
            'route': best_route,
            'solution_indices': self.best_solution,
            'detailed_path': self.best_detailed_path,
            'route_details': route_details,
            'total_time': self.best_cost,
            'total_transfers': real_transfers,
            'calculation_time': calculation_time,
            'iterations': self.iteration_count,
            'method': 'exhaustive'
        }
    
    def solve(self, start_stop, stops_to_visit, start_time, optimize_for_time=True):
        """
        Solves the shortest route problem visiting all stations.
        The solution is represented as a permutation of station indices in stops_to_visit.
        """
        # For small number of stops, use exhaustive search
        n = len(stops_to_visit)
        if n <= 4:  # Threshold for exhaustive search
            print(f"Small problem with {n} stops detected. Using exhaustive search.")
            return self._solve_exhaustive(stops_to_visit, start_stop, start_time, optimize_for_time)
        
        calculation_start = time.time()
        
        # Prepare the list of indices
        initial_solution = list(range(n))
        random.shuffle(initial_solution)
        
        # Set current and best solution
        current_solution = initial_solution.copy()
        current_cost_data = self._calculate_route_cost(current_solution, stops_to_visit, start_stop, start_time, optimize_for_time)
        
        # Check if we have a valid initial solution
        if current_cost_data['total_time'] == float('inf'):
            print("Looking for a feasible initial solution...")
            for _ in range(20):
                random.shuffle(initial_solution)
                trial_solution = initial_solution.copy()
                trial_cost_data = self._calculate_route_cost(trial_solution, stops_to_visit, start_stop, start_time, optimize_for_time)
                if trial_cost_data['total_time'] < float('inf'):
                    current_solution = trial_solution
                    current_cost_data = trial_cost_data
                    break
        
        current_cost = current_cost_data['total_time'] if optimize_for_time else current_cost_data['total_transfers']
        
        self.best_solution = current_solution.copy()
        self.best_cost = current_cost
        self.best_detailed_path = current_cost_data['detailed_path']
        self.best_route = current_cost_data['route']
        
        # Adjust tabu list size
        self.tabu_list_size = self.tabu_list_size if self.tabu_list_size else (10 * n)
        
        # Main tabu search loop - adjust parameters based on problem size
        if n <= 5:  # Small problem
            step_limit = 50  # Reduced step limit for small problems
            op_limit = 15
            slice_size = 20  # Larger neighborhood slice for small problems
        else:  # Larger problem
            step_limit = 100
            op_limit = 30
            slice_size = 10
            
        # Add early stopping mechanism
        no_improvement_counter = 0
        max_no_improvement = min(30, n * 5)  # Adjust based on problem size
        
        k = 0  # Step counter
        while k < step_limit and no_improvement_counter < max_no_improvement:
            i = 0  # Inner operation counter
            improvement_found = False
            
            while i < op_limit and no_improvement_counter < max_no_improvement:
                # Generate neighborhood
                neighborhood = self._get_neighbors_tabu_slice(current_solution, slice_size=slice_size)
                
                best_candidate = None
                best_candidate_move = None
                best_candidate_cost = float('inf')
                best_candidate_data = None
                
                current_cost_data = self._calculate_route_cost(current_solution, stops_to_visit, start_stop, start_time, optimize_for_time)
                current_cost = current_cost_data['total_time'] if optimize_for_time else current_cost_data['total_transfers']
                
                # Evaluate each neighbor
                for move, neighbor in neighborhood:
                    neighbor_cost_data = self._calculate_route_cost(neighbor, stops_to_visit, start_stop, start_time, optimize_for_time)
                    if neighbor_cost_data['total_time'] == float('inf'):
                        continue
                        
                    neighbor_cost = neighbor_cost_data['total_time'] if optimize_for_time else neighbor_cost_data['total_transfers']
                    
                    # Check if the move is on the tabu list
                    is_tabu = move in self.tabu_list
                    
                    # Aspiration criterion
                    satisfies_aspiration = neighbor_cost < current_cost - self.epsilon
                    
                    # Move acceptance
                    if (not is_tabu or satisfies_aspiration) and neighbor_cost < best_candidate_cost:
                        best_candidate = neighbor
                        best_candidate_move = move
                        best_candidate_cost = neighbor_cost
                        best_candidate_data = neighbor_cost_data
                
                # If no acceptable neighbor was found
                if best_candidate is None:
                    break
                
                # Update tabu list
                self.tabu_list.append(best_candidate_move)
                if len(self.tabu_list) > self.tabu_list_size:
                    self.tabu_list.pop(0)
                
                # Update current solution
                current_solution = best_candidate
                
                # Update counters
                i += 1
                k += 1
                
                # Check if a better global solution was found
                if best_candidate_cost < self.best_cost:
                    self.best_solution = best_candidate.copy()
                    self.best_cost = best_candidate_cost
                    self.best_detailed_path = best_candidate_data['detailed_path']
                    self.best_route = best_candidate_data['route']
                    improvement_found = True
                    no_improvement_counter = 0
                
            # Increment no improvement counter if no improvement found in inner loop
            if not improvement_found:
                no_improvement_counter += 1
        
        self.iteration_count = k
        
        # Convert the best solution (indices) to a list of stops
        best_ordered_stops = []
        for idx in self.best_solution:
            best_ordered_stops.append(stops_to_visit[idx])
        
        best_route = [start_stop] + best_ordered_stops + [start_stop]
        
        # Prepare detailed information about the route
        route_details = []
        if self.best_detailed_path:
            current_line = None
            previous_arrival = None
            
            for i, edge in enumerate(self.best_detailed_path):
                from_stop, to_stop, edge_data = edge
                line, dep_time, arr_time, duration, is_transfer, transfer_time = edge_data
                
                # Calculate waiting time
                wait_time = 0
                if previous_arrival is not None:
                    wait_time = dep_time - previous_arrival
                    # Check minimum transfer time for transfers
                    if wait_time < self.min_wait and line != current_line and i > 0:
                        print(f"Warning: Transfer at {from_stop} has only {wait_time} seconds between lines {current_line} and {line}.")
                
                route_details.append({
                    'line': line,
                    'from_stop': from_stop,
                    'to_stop': to_stop,
                    'departure': dep_time,
                    'arrival': arr_time,
                    'duration': duration,
                    'is_transfer': is_transfer,
                    'transfer_time': wait_time if line != current_line and i > 0 else 0,
                    'wait_time': wait_time,
                    'departure_str': seconds_to_time_str(dep_time),
                    'arrival_str': seconds_to_time_str(arr_time)
                })
                
                current_line = line
                previous_arrival = arr_time
        
        calculation_time = time.time() - calculation_start
        
        # Calculate the actual number of transfers
        real_transfers = 0
        prev_line = None
        for detail in route_details:
            if prev_line and detail['line'] != prev_line:
                real_transfers += 1
            prev_line = detail['line']
        
        return {
            'route': best_route,
            'solution_indices': self.best_solution,
            'detailed_path': self.best_detailed_path,
            'route_details': route_details,
            'total_time': self.best_cost,
            'total_transfers': real_transfers,
            'calculation_time': calculation_time,
            'iterations': self.iteration_count,
            'method': 'tabu'
        }

def solve_multi_stop_route(connections, stops, start_stop, stops_to_visit, start_time, optimize_for_time=True, tabu_list_size=None, aspiration=True, transfer_delay=120, min_wait=120):
    """
    Solves the multi-stop problem using tabu search.
    
    Args:
        connections: Public transport connection graph
        stops: Dictionary of stops
        start_stop: Starting stop
        stops_to_visit: List of stops to visit
        start_time: Journey start time (in seconds)
        optimize_for_time: If True, optimizes travel time, otherwise optimizes number of transfers
        tabu_list_size: Size of the tabu list
        aspiration: Whether to use aspiration criterion
        transfer_delay: Time needed for transfer (in seconds)
        min_wait: Minimum waiting time at transfer (default 120 seconds / 2 minutes)
        
    Returns:
        Dictionary containing solution details
    """
    # Adjust tabu list size to the problem
    if tabu_list_size is None:
        tabu_list_size = len(stops_to_visit) * 10
    
    tabu_search = TabuSearch(
        connections=connections, 
        stops=stops, 
        tabu_list_size=tabu_list_size, 
        aspiration=aspiration, 
        max_iterations=100, 
        max_no_improvement=30, 
        transfer_delay=transfer_delay,
        epsilon=120,
        min_wait=min_wait
    )
    
    result = tabu_search.solve(start_stop, stops_to_visit, start_time, optimize_for_time)
    
    return result

def print_solution(solution):
    """
    Displays solution details in a readable form.
    """
    if 'route' in solution:
        print(f"Route: {' -> '.join(solution['route'])}")
    print(f"Total travel time: {solution['total_time'] // 60} minutes (includes all waiting times)")
    print(f"Total transfers: {solution['total_transfers']}")
    print(f"Calculation time: {solution['calculation_time']:.4f} seconds")
    print(f"Iterations: {solution['iterations']}")
    
    if 'method' in solution:
        print(f"Solution method: {solution['method']}")
    
    if 'route_details' in solution and solution['route_details']:
        print("\nRoute details:")
        prev_line = None
        for detail in solution['route_details']:
            line = detail['line']
            dep_time = detail['departure_str']
            arr_time = detail['arrival_str']
            from_stop = detail['from_stop']
            to_stop = detail['to_stop']
            
            print(f"{line}, {dep_time}, {from_stop}, {arr_time}, {to_stop}")