# Bus Route Finder (LIST 1)

This application finds the optimal route between two bus/tram stops in Wrocław using public transportation data. It can optimize routes for either minimum travel time or minimum number of transfers.

## Project Structure

- `main.py`: Entry point for the application
- `data_structures.py`: Contains the Node and Edge classes representing stops and connections
- `graph_utils.py`: Utilities for loading, saving, and manipulating the transport graph
- `algorithms.py`: Implementation of Dijkstra's and A* path-finding algorithms
- `output_utils.py`: Functions for formatting and displaying the route output
- `config.py`: Configuration settings for the application

## Requirements

- Python 3.6 or higher
- CSV file with public transportation data (`connection_graph.csv`)

## Usage

```
python main.py <start_stop> <end_stop> <optimization_criterion> <start_time>
```

### Parameters:

- `start_stop`: Name of the starting bus/tram stop
- `end_stop`: Name of the destination bus/tram stop
- `optimization_criterion`: 't' for time optimization, 'p' for transfer optimization
- `start_time`: Starting time in HH:MM:SS format

### Example:

```
python main.py "Zajezdnia Obornicka" "pl. Daniłowskiego" "t" "20:45:00"
```

This will find the fastest route from "Zajezdnia Obornicka" to "pl. Daniłowskiego" at 20:45:00.

## Output

The program prints the route on standard output in the following format:
```
line, boarding_time, boarding_stop, alighting_time, alighting_stop
```

Additionally, it prints statistics to standard error:
- Total travel time in minutes
- Total number of transfers
- Calculation time in seconds

## Algorithm Description

The application uses two path-finding algorithms:

1. **A* Algorithm**: The primary algorithm that uses geographic coordinates to optimize path finding.
   - For time optimization: Uses distance-based heuristic to estimate travel time
   - For transfer optimization: Uses a specialized heuristic to prioritize routes with fewer transfers

2. **Dijkstra's Algorithm**: Used as a fallback if A* fails (e.g., if geographic coordinates are missing).

Both algorithms handle:
- Time-dependent connections (bus/tram schedules)
- Transfer penalties (120 seconds by default)
- Multiple optimization criteria (time or number of transfers)

## Configuration

You can modify the following settings in `config.py`:

- `CSV_FILENAME`: Path to the input data file
- `GRAPH_FILENAME`: Path for the cached graph file
- `RECALCULATE_GRAPH`: Set to 1 to rebuild the graph from CSV
- `TRANSFER_DELAY`: Time in seconds needed for changing lines
- `AVG_SPEED_KM_SEC`: Average speed used for heuristic calculations
