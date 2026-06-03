"""
Data structures for the bus route finder application.
"""

def parse_time_to_seconds(time_str):
    """
    Parses a string in HH:MM:SS format to the number of seconds from the beginning of the day.
    
    Args:
        time_str: Time string in format HH:MM:SS
        
    Returns:
        Total seconds from beginning of day
        
    Raises:
        ValueError: If time format is invalid
    """
    try:
        hours, minutes, seconds = map(int, time_str.split(':'))
    except Exception as e:
        raise ValueError(f"Invalid time format: {time_str}") from e
    total_seconds = hours * 3600 + minutes * 60 + seconds
    return total_seconds

def seconds_to_time_str(total_seconds):
    """
    Convert seconds from beginning of day to HH:MM:SS format.
    
    Args:
        total_seconds: Seconds from beginning of day
        
    Returns:
        String in format HH:MM:SS
    """
    # Total number of hours (can exceed 24, as we represent offset)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

class Stop:
    """
    Represents a bus stop in the transport network.
    """
    def __init__(self, name, lat=None, lon=None):
        """
        Initialize a Stop (bus stop).
        
        Args:
            name: Name of the bus stop
            lat: Latitude (optional)
            lon: Longitude (optional)
        """
        self.name = name
        self.lat = float(lat) if lat is not None and lat != "" else None
        self.lon = float(lon) if lon is not None and lon != "" else None

    def __repr__(self):
        """String representation of the Stop."""
        return f"Stop({self.name})"