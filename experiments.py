"""
Skrypt przeprowadzający eksperymenty i generujący wykresy do sprawozdania.
Wymaga zainstalowanych bibliotek: matplotlib, pandas, seaborn.
"""

import os
import time
import csv
import random
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# Importowanie modułów z projektu
from graph_utils import get_graph, estimate_travel_time
from algorithms import dijkstra_shortest_path, a_star_shortest_path
from tabu_search import solve_multi_stop_route
from data_structures import parse_time_to_seconds

# Katalog na wyniki eksperymentów
RESULTS_DIR = "list1/experiment_results"
# Katalog na wykresy
PLOTS_DIR = "list1/plots"
# Czas początkowy dla wszystkich testów
START_TIME_STR = "08:00:00"

def ensure_dirs_exist():
    """Tworzy katalogi na wyniki i wykresy, jeśli nie istnieją."""
    for directory in [RESULTS_DIR, PLOTS_DIR]:
        if not os.path.exists(directory):
            os.makedirs(directory)

def load_data():
    """Wczytuje dane grafu."""
    print("Wczytywanie danych grafu...")
    csv_filename = "lista1/connection_graph.csv"
    connections, stops = get_graph(csv_file=csv_filename, recalculate=False)
    return connections, stops

def count_visited_nodes(algorithm_func, connections, stops, start_stop, end_stop, start_time, 
                          optimize_for_time=True, transfer_delay=120):
    """
    Modyfikuje algorytm, aby liczyć odwiedzone węzły.
    Zwraca wynik algorytmu i liczbę odwiedzonych węzłów.
    """
    visited_nodes = [0]  # Używamy listy, aby móc modyfikować wartość w funkcji

    # Oryginalna funkcja przeszukiwania
    orig_search = algorithm_func
    
    # Definiujemy funkcję wrapper
    def counting_wrapper(*args, **kwargs):
        result = orig_search(*args, **kwargs)
        # Liczba odwiedzonych węzłów to rozmiar słownika visited
        if hasattr(algorithm_func, '__closure__') and algorithm_func.__closure__:
            for cell in algorithm_func.__closure__:
                if isinstance(cell.cell_contents, dict) and 'visited' in str(cell):
                    visited_nodes[0] = len(cell.cell_contents)
                    break
        return result
    
    # Wykonujemy zmodyfikowaną funkcję
    result = counting_wrapper(connections, stops, start_stop, end_stop, start_time, 
                             optimize_for_time, transfer_delay)
    
    return result, visited_nodes[0]

def run_experiment_1():
    """
    Porównanie czasu wykonania i liczby odwiedzonych węzłów dla Dijkstry i A*.
    """
    print("Rozpoczynam eksperyment 1: Porównanie Dijkstry i A*...")
    connections, stops = load_data()
    start_time_sec = parse_time_to_seconds(START_TIME_STR)
    
    # Lista par przystanków o różnej odległości
    pairs = [
        ("BISKUPIN", "SĘPOLNO"),  # bliskie
        ("BISKUPIN", "PL. GRUNWALDZKI"),  # średnie
        ("BISKUPIN", "DWORZEC GŁÓWNY"),  # dalekie
        ("DWORZEC GŁÓWNY", "Rynek"),  # bliskie
        ("DWORZEC GŁÓWNY", "PL. GRUNWALDZKI"),  # średnie
        ("DWORZEC GŁÓWNY", "BISKUPIN"),  # dalekie
        ("Rynek", "GALERIA DOMINIKAŃSKA"),  # bliskie
        ("Rynek", "DWORZEC GŁÓWNY"),  # średnie
        ("Rynek", "BISKUPIN"),  # dalekie
        ("PL. GRUNWALDZKI", "Rynek"),  # średnie
    ]
    
    # Przygotowanie danych
    results = []
    
    for start_stop, end_stop in pairs:
        # Obliczenie odległości geograficznej
        if start_stop in stops and end_stop in stops:
            start_lat = stops[start_stop].lat
            start_lon = stops[start_stop].lon
            end_lat = stops[end_stop].lat
            end_lon = stops[end_stop].lon
            
            if None not in [start_lat, start_lon, end_lat, end_lon]:
                from graph_utils import haversine_distance
                distance = haversine_distance(float(start_lat), float(start_lon), 
                                             float(end_lat), float(end_lon))
            else:
                distance = None
        else:
            distance = None
        
        # Dla optymalizacji czasu przejazdu
        print(f"Testowanie pary: {start_stop} -> {end_stop} (optymalizacja czasu)")
        
        # Dijkstra
        dijkstra_start = time.time()
        dijkstra_result, dijkstra_nodes = count_visited_nodes(
            dijkstra_shortest_path, connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=True)
        dijkstra_time = time.time() - dijkstra_start
        
        if dijkstra_result and dijkstra_result['path']:
            dijkstra_cost = dijkstra_result['total_time']
        else:
            dijkstra_cost = None
        
        # A*
        astar_start = time.time()
        astar_result, astar_nodes = count_visited_nodes(
            a_star_shortest_path, connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=True)
        astar_time = time.time() - astar_start
        
        if astar_result and astar_result['path']:
            astar_cost = astar_result['total_time']
        else:
            astar_cost = None
        
        # Obliczenie przyspieszenia
        if dijkstra_time > 0 and astar_time > 0:
            speedup = ((dijkstra_time - astar_time) / dijkstra_time) * 100
            nodes_reduction = ((dijkstra_nodes - astar_nodes) / dijkstra_nodes) * 100 if dijkstra_nodes > 0 else 0
        else:
            speedup = None
            nodes_reduction = None
        
        # Zapisanie wyników
        results.append({
            'Start Stop': start_stop,
            'End Stop': end_stop,
            'Distance (km)': distance,
            'Optimization': 'Time',
            'Dijkstra Time (s)': dijkstra_time,
            'A* Time (s)': astar_time,
            'Speedup (%)': speedup,
            'Dijkstra Nodes': dijkstra_nodes,
            'A* Nodes': astar_nodes,
            'Nodes Reduction (%)': nodes_reduction,
            'Dijkstra Cost': dijkstra_cost,
            'A* Cost': astar_cost,
            'Cost Difference (%)': ((astar_cost - dijkstra_cost) / dijkstra_cost * 100) if dijkstra_cost and astar_cost else None
        })
        
        # Dla optymalizacji liczby przesiadek
        print(f"Testowanie pary: {start_stop} -> {end_stop} (optymalizacja przesiadek)")
        
        # Dijkstra
        dijkstra_start = time.time()
        dijkstra_result, dijkstra_nodes = count_visited_nodes(
            dijkstra_shortest_path, connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=False)
        dijkstra_time = time.time() - dijkstra_start
        
        if dijkstra_result and dijkstra_result['path']:
            dijkstra_transfers = dijkstra_result['total_transfers']
        else:
            dijkstra_transfers = None
        
        # A*
        astar_start = time.time()
        astar_result, astar_nodes = count_visited_nodes(
            a_star_shortest_path, connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=False)
        astar_time = time.time() - astar_start
        
        if astar_result and astar_result['path']:
            astar_transfers = astar_result['total_transfers']
        else:
            astar_transfers = None
        
        # Obliczenie przyspieszenia
        if dijkstra_time > 0 and astar_time > 0:
            speedup = ((dijkstra_time - astar_time) / dijkstra_time) * 100
            nodes_reduction = ((dijkstra_nodes - astar_nodes) / dijkstra_nodes) * 100 if dijkstra_nodes > 0 else 0
        else:
            speedup = None
            nodes_reduction = None
        
        # Zapisanie wyników
        results.append({
            'Start Stop': start_stop,
            'End Stop': end_stop,
            'Distance (km)': distance,
            'Optimization': 'Transfers',
            'Dijkstra Time (s)': dijkstra_time,
            'A* Time (s)': astar_time,
            'Speedup (%)': speedup,
            'Dijkstra Nodes': dijkstra_nodes,
            'A* Nodes': astar_nodes,
            'Nodes Reduction (%)': nodes_reduction,
            'Dijkstra Transfers': dijkstra_transfers,
            'A* Transfers': astar_transfers,
            'Transfers Difference': (astar_transfers - dijkstra_transfers) if dijkstra_transfers is not None and astar_transfers is not None else None
        })
    
    # Zapisanie wyników do CSV
    df = pd.DataFrame(results)
    df.to_csv(f"{RESULTS_DIR}/experiment_1_results.csv", index=False)
    
    # Generowanie wykresów
    plot_experiment_1_results(df)

def plot_experiment_1_results(df):
    """Generuje wykresy dla eksperymentu 1."""
    # 1. Wykres porównujący czas wykonania
    plt.figure(figsize=(14, 8))
    
    # Filtrowanie danych dla optymalizacji czasu
    df_time = df[df['Optimization'] == 'Time'].copy()
    df_time['Pair'] = df_time['Start Stop'] + ' -> ' + df_time['End Stop']
    
    # Sortowanie według odległości
    df_time = df_time.sort_values('Distance (km)', ascending=False)
    
    x = range(len(df_time))
    width = 0.35
    
    plt.bar(x, df_time['Dijkstra Time (s)'], width, label='Dijkstra')
    plt.bar([i + width for i in x], df_time['A* Time (s)'], width, label='A*')
    
    plt.xlabel('Para przystanków')
    plt.ylabel('Czas wykonania (s)')
    plt.title('Porównanie czasu wykonania algorytmów Dijkstry i A* (optymalizacja czasu)')
    plt.xticks([i + width/2 for i in x], df_time['Pair'], rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment1_time_comparison.png")
    plt.close()
    
    # 2. Wykres porównujący liczbę odwiedzonych węzłów
    plt.figure(figsize=(14, 8))
    
    plt.bar(x, df_time['Dijkstra Nodes'], width, label='Dijkstra')
    plt.bar([i + width for i in x], df_time['A* Nodes'], width, label='A*')
    
    plt.xlabel('Para przystanków')
    plt.ylabel('Liczba odwiedzonych węzłów')
    plt.title('Porównanie liczby odwiedzonych węzłów (optymalizacja czasu)')
    plt.xticks([i + width/2 for i in x], df_time['Pair'], rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment1_nodes_comparison.png")
    plt.close()
    
    # 3. Wykres zależności przyspieszenia od odległości
    plt.figure(figsize=(10, 6))
    plt.scatter(df_time['Distance (km)'], df_time['Speedup (%)'])
    
    plt.xlabel('Odległość (km)')
    plt.ylabel('Przyspieszenie (%)')
    plt.title('Zależność przyspieszenia A* od odległości między przystankami')
    plt.grid(True)
    plt.savefig(f"{PLOTS_DIR}/experiment1_speedup_vs_distance.png")
    plt.close()
    
    # 4. Wykres zależności redukcji węzłów od przyspieszenia
    plt.figure(figsize=(10, 6))
    plt.scatter(df_time['Nodes Reduction (%)'], df_time['Speedup (%)'])
    
    plt.xlabel('Redukcja liczby węzłów (%)')
    plt.ylabel('Przyspieszenie (%)')
    plt.title('Zależność przyspieszenia od redukcji liczby odwiedzonych węzłów')
    plt.grid(True)
    plt.savefig(f"{PLOTS_DIR}/experiment1_speedup_vs_nodes_reduction.png")
    plt.close()
    
    # 5. Wykres dla optymalizacji liczby przesiadek
    plt.figure(figsize=(14, 8))
    
    # Filtrowanie danych dla optymalizacji przesiadek
    df_transfers = df[df['Optimization'] == 'Transfers'].copy()
    df_transfers['Pair'] = df_transfers['Start Stop'] + ' -> ' + df_transfers['End Stop']
    
    # Sortowanie według odległości
    df_transfers = df_transfers.sort_values('Distance (km)', ascending=False)
    
    x = range(len(df_transfers))
    
    plt.bar(x, df_transfers['Dijkstra Time (s)'], width, label='Dijkstra')
    plt.bar([i + width for i in x], df_transfers['A* Time (s)'], width, label='A*')
    
    plt.xlabel('Para przystanków')
    plt.ylabel('Czas wykonania (s)')
    plt.title('Porównanie czasu wykonania algorytmów Dijkstry i A* (optymalizacja przesiadek)')
    plt.xticks([i + width/2 for i in x], df_transfers['Pair'], rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment1_time_comparison_transfers.png")
    plt.close()

def run_experiment_2():
    """
    Wpływ heurystyki na wydajność A*.
    """
    print("Rozpoczynam eksperyment 2: Wpływ heurystyki na wydajność A*...")
    connections, stops = load_data()
    start_time_sec = parse_time_to_seconds(START_TIME_STR)
    
    # Lista par przystanków
    pairs = [
        ("BISKUPIN", "DWORZEC GŁÓWNY"),
        ("Rynek", "BISKUPIN"),
        ("PL. GRUNWALDZKI", "GALERIA DOMINIKAŃSKA"),
        ("DWORZEC GŁÓWNY", "PL. GRUNWALDZKI"),
        ("SĘPOLNO", "GAJ")
    ]
    
    # Definiujemy różne heurystyki
    def no_heuristic(stops, from_stop, to_stop):
        return 0
    
    def manhattan_heuristic(stops, from_stop, to_stop):
        if from_stop not in stops or to_stop not in stops:
            return 0
        
        from_lat = stops[from_stop].lat
        from_lon = stops[from_stop].lon
        to_lat = stops[to_stop].lat
        to_lon = stops[to_stop].lon
        
        if from_lat is None or from_lon is None or to_lat is None or to_lon is None:
            return 0
        
        # Manhattan distance
        from_lat, from_lon = float(from_lat), float(from_lon)
        to_lat, to_lon = float(to_lat), float(to_lon)
        
        # Convert to Cartesian coordinates assuming flat surface (simplified)
        lat_diff = abs(from_lat - to_lat) * 111  # 1 degree lat ≈ 111 km
        lon_diff = abs(from_lon - to_lon) * 111 * abs(from_lat/90)  # Adjust for latitude
        
        distance_km = lat_diff + lon_diff
        
        # Same speed conversion as in original code
        avg_speed_km_sec = 20 / 3600
        estimated_time = distance_km / avg_speed_km_sec
        
        return int(estimated_time)
    
    # Original Haversine heuristic
    euclidean_heuristic = estimate_travel_time
    
    heuristics = {
        'No Heuristic': no_heuristic,
        'Manhattan': manhattan_heuristic,
        'Euclidean': euclidean_heuristic
    }
    
    # Przygotowanie danych
    results = []
    
    for start_stop, end_stop in pairs:
        print(f"Testowanie pary: {start_stop} -> {end_stop}")
        
        for heuristic_name, heuristic_func in heuristics.items():
            # Podmiana funkcji heurystycznej
            original_estimate = estimate_travel_time
            import graph_utils
            graph_utils.estimate_travel_time = heuristic_func
            
            # Pomiar czasu wykonania
            start_time = time.time()
            result, nodes = count_visited_nodes(
                a_star_shortest_path, connections, stops, start_stop, end_stop, 
                start_time_sec, optimize_for_time=True)
            execution_time = time.time() - start_time
            
            # Przywrócenie oryginalnej funkcji
            graph_utils.estimate_travel_time = original_estimate
            
            # Zapisanie wyników
            results.append({
                'Start Stop': start_stop,
                'End Stop': end_stop,
                'Heuristic': heuristic_name,
                'Execution Time (s)': execution_time,
                'Nodes Visited': nodes,
                'Found Path': result['path'] is not None if result else False,
                'Total Time': result['total_time'] if result and result['path'] else None
            })
    
    # Zapisanie wyników do CSV
    df = pd.DataFrame(results)
    df.to_csv(f"{RESULTS_DIR}/experiment_2_results.csv", index=False)
    
    # Generowanie wykresów
    plot_experiment_2_results(df)

def plot_experiment_2_results(df):
    """Generuje wykresy dla eksperymentu 2."""
    # 1. Wykres porównujący czas wykonania dla różnych heurystyk
    plt.figure(figsize=(14, 8))
    
    # Dodanie kolumny z parą przystanków
    df['Pair'] = df['Start Stop'] + ' -> ' + df['End Stop']
    
    # Przekształcenie danych dla seaborn
    df_melted = pd.melt(df, id_vars=['Pair', 'Heuristic'], 
                       value_vars=['Execution Time (s)'],
                       var_name='Metric', value_name='Value')
    
    sns.barplot(x='Pair', y='Value', hue='Heuristic', data=df_melted[df_melted['Metric'] == 'Execution Time (s)'])
    plt.xlabel('Para przystanków')
    plt.ylabel('Czas wykonania (s)')
    plt.title('Porównanie czasu wykonania dla różnych heurystyk')
    plt.xticks(rotation=45)
    plt.legend(title='Heurystyka')
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment2_time_comparison.png")
    plt.close()
    
    # 2. Wykres porównujący liczbę odwiedzonych węzłów dla różnych heurystyk
    plt.figure(figsize=(14, 8))
    
    df_melted = pd.melt(df, id_vars=['Pair', 'Heuristic'], 
                       value_vars=['Nodes Visited'],
                       var_name='Metric', value_name='Value')
    
    sns.barplot(x='Pair', y='Value', hue='Heuristic', data=df_melted[df_melted['Metric'] == 'Nodes Visited'])
    plt.xlabel('Para przystanków')
    plt.ylabel('Liczba odwiedzonych węzłów')
    plt.title('Porównanie liczby odwiedzonych węzłów dla różnych heurystyk')
    plt.xticks(rotation=45)
    plt.legend(title='Heurystyka')
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment2_nodes_comparison.png")
    plt.close()
    
    # 3. Wykres porównujący efektywność heurystyk (uśrednione wartości)
    plt.figure(figsize=(10, 6))
    
    summary = df.groupby('Heuristic').agg({
        'Execution Time (s)': 'mean',
        'Nodes Visited': 'mean'
    }).reset_index()
    
    summary_melted = pd.melt(summary, id_vars=['Heuristic'], 
                            value_vars=['Execution Time (s)', 'Nodes Visited'],
                            var_name='Metric', value_name='Value')
    
    # Normalizacja wartości
    for metric in ['Execution Time (s)', 'Nodes Visited']:
        max_val = summary_melted[summary_melted['Metric'] == metric]['Value'].max()
        summary_melted.loc[summary_melted['Metric'] == metric, 'Value'] = summary_melted[summary_melted['Metric'] == metric]['Value'] / max_val
    
    sns.barplot(x='Heuristic', y='Value', hue='Metric', data=summary_melted)
    plt.xlabel('Heurystyka')
    plt.ylabel('Znormalizowana wartość')
    plt.title('Porównanie efektywności heurystyk (znormalizowane)')
    plt.legend(title='Metryka')
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment2_heuristics_efficiency.png")
    plt.close()

def run_experiment_3():
    """
    Analiza Tabu Search (wpływ rozmiaru listy Tabu i aspiracji).
    """
    print("Rozpoczynam eksperyment 3: Analiza Tabu Search...")
    connections, stops = load_data()
    start_time_sec = parse_time_to_seconds(START_TIME_STR)
    
    # Problemy różnej wielkości
    problems = [
        {"start": "PL. GRUNWALDZKI", "stops": ["GALERIA DOMINIKAŃSKA", "Rynek", "DWORZEC GŁÓWNY"], "size": 3},
        {"start": "BISKUPIN", "stops": ["SĘPOLNO", "Stadion Olimpijski", "Zacisze", "GAJ"], "size": 4},
        {"start": "Rynek", "stops": ["GALERIA DOMINIKAŃSKA", "PL. GRUNWALDZKI", "DWORZEC GŁÓWNY", "SĘPOLNO", "BISKUPIN"], "size": 5}
    ]
    
    # Rozmiary tablic Tabu do przetestowania
    tabu_sizes = [3, 5, 7, 10, 15, 20]
    
    # Przygotowanie danych
    results_tabu_size = []
    
    # 1. Testowanie wpływu rozmiaru listy Tabu
    for problem in problems:
        print(f"Testowanie problemu o rozmiarze {problem['size']}")
        for tabu_size in tabu_sizes:
            print(f"  Rozmiar tablicy Tabu: {tabu_size}")
            
            # Pomiar czasu wykonania
            start_time = time.time()
            result = solve_multi_stop_route(
                connections, stops, problem['start'], problem['stops'],
                start_time_sec, optimize_for_time=True, tabu_list_size=tabu_size,
                aspiration=True
            )
            execution_time = time.time() - start_time
            
            # Zapisanie wyników
            results_tabu_size.append({
                'Problem Size': problem['size'],
                'Tabu List Size': tabu_size,
                'Starting Stop': problem['start'],
                'Stops to Visit': ', '.join(problem['stops']),
                'Execution Time (s)': execution_time,
                'Total Time': result['total_time'] if result else None,
                'Total Transfers': result['total_transfers'] if result else None,
                'Iterations': result['iterations'] if result else None
            })
    
    # Zapisanie wyników do CSV
    df_tabu_size = pd.DataFrame(results_tabu_size)
    df_tabu_size.to_csv(f"{RESULTS_DIR}/experiment_3_tabu_size_results.csv", index=False)
    
    # 2. Testowanie wpływu aspiracji
    results_aspiration = []
    
    for problem in problems:
        print(f"Testowanie aspiracji dla problemu o rozmiarze {problem['size']}")
        for aspiration in [True, False]:
            print(f"  Aspiracja: {aspiration}")
            
            # Pomiar czasu wykonania
            start_time = time.time()
            result = solve_multi_stop_route(
                connections, stops, problem['start'], problem['stops'],
                start_time_sec, optimize_for_time=True, 
                tabu_list_size=min(problem['size'] * 3, 15),
                aspiration=aspiration
            )
            execution_time = time.time() - start_time
            
            results_aspiration.append({
                'Problem Size': problem['size'],
                'Aspiration': 'On' if aspiration else 'Off',
                'Starting Stop': problem['start'],
                'Stops to Visit': ', '.join(problem['stops']),
                'Execution Time (s)': execution_time,
                'Total Time': result['total_time'] if result else None,
                'Total Transfers': result['total_transfers'] if result else None,
                'Iterations': result['iterations'] if result else None
            })
    
    # Zapisanie wyników do CSV
    df_aspiration = pd.DataFrame(results_aspiration)
    df_aspiration.to_csv(f"{RESULTS_DIR}/experiment_3_aspiration_results.csv", index=False)
    
    # Generowanie wykresów
    plot_experiment_3_results(df_tabu_size, df_aspiration)

def plot_experiment_3_results(df_tabu_size, df_aspiration):
    """Generuje wykresy dla eksperymentu 3."""
    # 1. Wykres wpływu rozmiaru listy Tabu na funkcję kosztu
    plt.figure(figsize=(12, 7))
    
    for size in sorted(df_tabu_size['Problem Size'].unique()):
        df_size = df_tabu_size[df_tabu_size['Problem Size'] == size]
        plt.plot(df_size['Tabu List Size'], df_size['Total Time'], 
                marker='o', label=f'Rozmiar problemu: {size}')
    
    plt.xlabel('Rozmiar listy Tabu')
    plt.ylabel('Całkowity czas przejazdu (s)')
    plt.title('Wpływ rozmiaru listy Tabu na czas przejazdu')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment3_tabu_size_vs_cost.png")
    plt.close()
    
    # 2. Wykres wpływu rozmiaru listy Tabu na czas wykonania
    plt.figure(figsize=(12, 7))
    
    for size in sorted(df_tabu_size['Problem Size'].unique()):
        df_size = df_tabu_size[df_tabu_size['Problem Size'] == size]
        plt.plot(df_size['Tabu List Size'], df_size['Execution Time (s)'], 
                marker='o', label=f'Rozmiar problemu: {size}')
    
    plt.xlabel('Rozmiar listy Tabu')
    plt.ylabel('Czas wykonania (s)')
    plt.title('Wpływ rozmiaru listy Tabu na czas wykonania')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment3_tabu_size_vs_execution_time.png")
    plt.close()
    
    # 3. Wykres wpływu aspiracji na funkcję kosztu
    plt.figure(figsize=(12, 7))
    
    # Grupowanie danych wg rozmiaru problemu i aspiracji
    aspirations = df_aspiration.groupby(['Problem Size', 'Aspiration']).agg({
        'Total Time': 'mean',
        'Execution Time (s)': 'mean',
        'Iterations': 'mean'
    }).reset_index()
    
    # Koszty
    sns.barplot(x='Problem Size', y='Total Time', hue='Aspiration', data=aspirations)
    plt.xlabel('Rozmiar problemu')
    plt.ylabel('Całkowity czas przejazdu (s)')
    plt.title('Wpływ aspiracji na czas przejazdu')
    plt.legend(title='Aspiracja')
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment3_aspiration_vs_cost.png")
    plt.close()
    
    # 4. Wykres wpływu aspiracji na liczbę iteracji
    plt.figure(figsize=(12, 7))
    

    # skip the data in the plot if the prbolem size is 4
    aspirations = df_aspiration[df_aspiration['Problem Size'] != 4]
    sns.barplot(x='Problem Size', y='Iterations', hue='Aspiration', data=aspirations)
    plt.xlabel('Rozmiar problemu')
    plt.ylabel('Liczba iteracji')
    plt.title('Wpływ aspiracji na liczbę iteracji')
    plt.legend(title='Aspiracja')
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment3_aspiration_vs_iterations.png")
    plt.close()

def run_experiment_4():
    """
    Porównanie optymalizacji według czasu i według przesiadek.
    """
    print("Rozpoczynam eksperyment 4: Porównanie optymalizacji według czasu i według przesiadek...")
    connections, stops = load_data()
    start_time_sec = parse_time_to_seconds(START_TIME_STR)
    
    # Lista par przystanków
    pairs = [
        ("BISKUPIN", "DWORZEC GŁÓWNY"),
        ("Rynek", "BISKUPIN"),
        ("PL. GRUNWALDZKI", "GALERIA DOMINIKAŃSKA"),
        ("DWORZEC GŁÓWNY", "PL. GRUNWALDZKI"),
        ("SĘPOLNO", "GAJ"),
        ("Rynek", "GAJ"),
        ("Zacisze", "BISKUPIN"),
        ("GALERIA DOMINIKAŃSKA", "Zacisze"),
        ("DWORZEC GŁÓWNY", "Stadion Olimpijski"),
        ("PL. GRUNWALDZKI", "SĘPOLNO")
    ]
    
    # Przygotowanie danych
    results = []
    
    for start_stop, end_stop in pairs:
        print(f"Testowanie pary: {start_stop} -> {end_stop}")
        
        # Optymalizacja według czasu
        result_time = a_star_shortest_path(
            connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=True)
        
        # Optymalizacja według przesiadek
        result_transfers = a_star_shortest_path(
            connections, stops, start_stop, end_stop, 
            start_time_sec, optimize_for_time=False)
        
        # Zapisanie wyników
        if result_time and result_time['path'] and result_transfers and result_transfers['path']:
            results.append({
                'Start Stop': start_stop,
                'End Stop': end_stop,
                'Time for Time Optimization (s)': result_time['total_time'],
                'Transfers for Time Optimization': result_time['total_transfers'],
                'Time for Transfers Optimization (s)': result_transfers['total_time'],
                'Transfers for Transfers Optimization': result_transfers['total_transfers'],
                'Time Difference (%)': ((result_transfers['total_time'] - result_time['total_time']) / result_time['total_time'] * 100),
                'Transfers Difference': result_time['total_transfers'] - result_transfers['total_transfers']
            })
    
    # Zapisanie wyników do CSV
    df = pd.DataFrame(results)
    df.to_csv(f"{RESULTS_DIR}/experiment_4_results.csv", index=False)
    
    # Generowanie wykresów
    plot_experiment_4_results(df)

def plot_experiment_4_results(df):
    """Generuje wykresy dla eksperymentu 4."""
    # Dodanie kolumny z parą przystanków
    df['Pair'] = df['Start Stop'] + ' -> ' + df['End Stop']
    
    # Wykres porównujący czas przejazdu dla obu kryteriów optymalizacji
    plt.figure(figsize=(14, 8))
    
    x = range(len(df))
    width = 0.35
    
    plt.bar(x, df['Time for Time Optimization (s)'] / 60, width, label='Optymalizacja czasu')
    plt.bar([i + width for i in x], df['Time for Transfers Optimization (s)'] / 60, width, label='Optymalizacja przesiadek')
    
    plt.xlabel('Para przystanków')
    plt.ylabel('Czas przejazdu (min)')
    plt.title('Porównanie czasu przejazdu dla różnych kryteriów optymalizacji')
    plt.xticks([i + width/2 for i in x], df['Pair'], rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment4_time_comparison.png")
    plt.close()
    
    # Wykres porównujący liczbę przesiadek dla obu kryteriów optymalizacji
    plt.figure(figsize=(14, 8))
    
    plt.bar(x, df['Transfers for Time Optimization'], width, label='Optymalizacja czasu')
    plt.bar([i + width for i in x], df['Transfers for Transfers Optimization'], width, label='Optymalizacja przesiadek')
    
    plt.xlabel('Para przystanków')
    plt.ylabel('Liczba przesiadek')
    plt.title('Porównanie liczby przesiadek dla różnych kryteriów optymalizacji')
    plt.xticks([i + width/2 for i in x], df['Pair'], rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment4_transfers_comparison.png")
    plt.close()
    
    # Wykres rozrzutu pokazujący zależność między czasem przejazdu a liczbą przesiadek
    plt.figure(figsize=(10, 6))
    
    # Przekształcenie danych
    df_melted = pd.melt(df, id_vars=['Pair'], 
                       value_vars=['Time for Time Optimization (s)', 'Time for Transfers Optimization (s)'],
                       var_name='Optimization', value_name='Time (s)')
    df_melted['Transfers'] = df_melted.apply(
        lambda row: df.loc[df['Pair'] == row['Pair'], 
                         'Transfers for Time Optimization' if row['Optimization'] == 'Time for Time Optimization (s)' 
                         else 'Transfers for Transfers Optimization'].values[0], 
        axis=1
    )
    
    # Uproszczenie nazw dla legendy
    df_melted['Optimization'] = df_melted['Optimization'].replace({
        'Time for Time Optimization (s)': 'Optymalizacja czasu',
        'Time for Transfers Optimization (s)': 'Optymalizacja przesiadek'
    })
    
    # Wykres
    sns.scatterplot(x='Time (s)', y='Transfers', hue='Optimization', 
                  data=df_melted, s=100, alpha=0.7)
    
    plt.xlabel('Czas przejazdu (s)')
    plt.ylabel('Liczba przesiadek')
    plt.title('Zależność między czasem przejazdu a liczbą przesiadek')
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment4_time_vs_transfers.png")
    plt.close()
    
    # Wykres kompromisu między czasem a liczbą przesiadek
    plt.figure(figsize=(10, 6))
    
    plt.scatter(df['Time Difference (%)'], df['Transfers Difference'], s=100)
    
    for i, pair in enumerate(df['Pair']):
        plt.annotate(pair, (df['Time Difference (%)'].iloc[i], df['Transfers Difference'].iloc[i]),
                   xytext=(5, 5), textcoords='offset points')
    
    plt.axhline(y=0, color='r', linestyle='-', alpha=0.3)
    plt.axvline(x=0, color='r', linestyle='-', alpha=0.3)
    
    plt.xlabel('Wzrost czasu przy optymalizacji przesiadek (%)')
    plt.ylabel('Zmniejszenie liczby przesiadek')
    plt.title('Kompromis między czasem a liczbą przesiadek')
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment4_time_transfers_tradeoff.png")
    plt.close()

def run_experiment_5():
    """
    Analiza wydajności w zależności od pory dnia.
    """
    print("Rozpoczynam eksperyment 5: Analiza wydajności w zależności od pory dnia...")
    connections, stops = load_data()
    
    # Lista par przystanków
    pairs = [
        ("BISKUPIN", "DWORZEC GŁÓWNY"),
        ("Rynek", "GAJ"),
        ("PL. GRUNWALDZKI", "GALERIA DOMINIKAŃSKA"),
        ("DWORZEC GŁÓWNY", "PL. GRUNWALDZKI")
    ]
    
    # Godziny do przetestowania
    hours = ["06:00:00", "07:30:00", "09:00:00", "12:00:00", "15:00:00", 
            "17:00:00", "19:00:00", "21:00:00", "23:00:00"]
    
    # Przygotowanie danych
    results = []
    
    for start_stop, end_stop in pairs:
        print(f"Testowanie pary: {start_stop} -> {end_stop}")
        
        for hour in hours:
            print(f"  Godzina: {hour}")
            start_time_sec = parse_time_to_seconds(hour)
            
            # Optymalizacja według czasu
            result_time = a_star_shortest_path(
                connections, stops, start_stop, end_stop, 
                start_time_sec, optimize_for_time=True)
            
            # Zapisanie wyników
            if result_time and result_time['path']:
                results.append({
                    'Start Stop': start_stop,
                    'End Stop': end_stop,
                    'Hour': hour,
                    'Hour (Numeric)': int(hour.split(':')[0]),
                    'Time (s)': result_time['total_time'],
                    'Time (min)': result_time['total_time'] / 60,
                    'Transfers': result_time['total_transfers']
                })
    
    # Zapisanie wyników do CSV
    df = pd.DataFrame(results)
    df.to_csv(f"{RESULTS_DIR}/experiment_5_results.csv", index=False)
    
    # Generowanie wykresów
    plot_experiment_5_results(df)

def plot_experiment_5_results(df):
    """Generuje wykresy dla eksperymentu 5."""
    # Dodanie kolumny z parą przystanków
    df['Pair'] = df['Start Stop'] + ' -> ' + df['End Stop']
    
    # Wykres zależności czasu przejazdu od pory dnia
    plt.figure(figsize=(14, 8))
    
    for pair in df['Pair'].unique():
        df_pair = df[df['Pair'] == pair]
        plt.plot(df_pair['Hour (Numeric)'], df_pair['Time (min)'], 
                marker='o', label=pair)
    
    plt.xlabel('Godzina')
    plt.ylabel('Czas przejazdu (min)')
    plt.title('Zależność czasu przejazdu od pory dnia')
    plt.xticks(df['Hour (Numeric)'].unique())
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment5_time_vs_hour.png")
    plt.close()
    
    # Wykres zależności liczby przesiadek od pory dnia
    plt.figure(figsize=(14, 8))
    
    for pair in df['Pair'].unique():
        df_pair = df[df['Pair'] == pair]
        plt.plot(df_pair['Hour (Numeric)'], df_pair['Transfers'], 
                marker='o', label=pair)
    
    plt.xlabel('Godzina')
    plt.ylabel('Liczba przesiadek')
    plt.title('Zależność liczby przesiadek od pory dnia')
    plt.xticks(df['Hour (Numeric)'].unique())
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment5_transfers_vs_hour.png")
    plt.close()
    
    # Heatmapa zależności czasu przejazdu od pary przystanków i pory dnia
    plt.figure(figsize=(14, 10))
    
    pivot_time = df.pivot_table(index='Pair', columns='Hour', values='Time (min)')
    sns.heatmap(pivot_time, annot=True, fmt=".1f", cmap="YlGnBu")
    
    plt.title('Czas przejazdu (min) w zależności od pary przystanków i pory dnia')
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment5_time_heatmap.png")
    plt.close()
    
    # Heatmapa zależności liczby przesiadek od pary przystanków i pory dnia
    plt.figure(figsize=(14, 10))
    
    pivot_transfers = df.pivot_table(index='Pair', columns='Hour', values='Transfers')
    sns.heatmap(pivot_transfers, annot=True, fmt=".0f", cmap="YlGnBu")
    
    plt.title('Liczba przesiadek w zależności od pary przystanków i pory dnia')
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/experiment5_transfers_heatmap.png")
    plt.close()

def main():
    """Główna funkcja uruchamiająca wszystkie eksperymenty."""
    # Tworzenie katalogów na wyniki
    ensure_dirs_exist()
    
    # Uruchomienie eksperymentów
    experiments = [
        (1, "Porównanie Dijkstry i A*", run_experiment_1),
        (2, "Wpływ heurystyki na wydajność A*", run_experiment_2),
        (3, "Analiza Tabu Search", run_experiment_3),
        (4, "Porównanie optymalizacji czasu i przesiadek", run_experiment_4),
        (5, "Analiza wydajności w zależności od pory dnia", run_experiment_5)
    ]
    
    # Zapytanie użytkownika, które eksperymenty chce uruchomić
    print("Dostępne eksperymenty:")
    for i, (num, name, _) in enumerate(experiments):
        print(f"  {num}. {name}")
    
    choice = input("Które eksperymenty chcesz uruchomić? (numery oddzielone przecinkami, 'all' dla wszystkich): ")
    
    if choice.lower() == 'all':
        experiments_to_run = [exp for _, _, exp in experiments]
    else:
        try:
            selected_nums = [int(num.strip()) for num in choice.split(',')]
            experiments_to_run = [exp for num, _, exp in experiments if num in selected_nums]
        except ValueError:
            print("Nieprawidłowy format. Uruchamiam wszystkie eksperymenty.")
            experiments_to_run = [exp for _, _, exp in experiments]
    
    # Uruchomienie wybranych eksperymentów
    for exp_func in experiments_to_run:
        try:
            exp_func()
            print(f"Eksperyment zakończony pomyślnie!")
        except Exception as e:
            print(f"Błąd podczas wykonywania eksperymentu: {e}")
    
    print("Wszystkie eksperymenty zakończone!")
    print(f"Wyniki zapisane w katalogu: {RESULTS_DIR}")
    print(f"Wykresy zapisane w katalogu: {PLOTS_DIR}")

if __name__ == "__main__":
    main()