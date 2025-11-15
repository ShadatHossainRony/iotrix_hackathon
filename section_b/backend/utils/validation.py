"""
Input validation utilities for AERAS backend
Prevents injection attacks and invalid data
"""

import re
from typing import Optional, Tuple

def validate_gps_coordinates(latitude: float, longitude: float) -> Tuple[bool, Optional[str]]:
    """
    Validate GPS coordinates
    
    Returns:
        (is_valid, error_message)
    """
    if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
        return False, "Coordinates must be numeric"
    
    if not (-90 <= latitude <= 90):
        return False, f"Latitude must be between -90 and 90, got {latitude}"
    
    if not (-180 <= longitude <= 180):
        return False, f"Longitude must be between -180 and 180, got {longitude}"
    
    return True, None

def validate_phone_number(phone: str) -> Tuple[bool, Optional[str]]:
    """
    Validate Bangladesh phone number format
    Expected: 01X-XXXXXXXX (11 digits starting with 01)
    
    Returns:
        (is_valid, error_message)
    """
    if not isinstance(phone, str):
        return False, "Phone number must be a string"
    
    # Remove common separators
    phone_clean = phone.replace('-', '').replace(' ', '').replace('+88', '')
    
    if len(phone_clean) != 11:
        return False, f"Phone number must be 11 digits, got {len(phone_clean)}"
    
    if not phone_clean.isdigit():
        return False, "Phone number must contain only digits"
    
    if not phone_clean.startswith('01'):
        return False, "Phone number must start with 01"
    
    # Validate second digit (valid prefixes: 013, 014, 015, 016, 017, 018, 019)
    valid_prefixes = ['013', '014', '015', '016', '017', '018', '019']
    if not any(phone_clean.startswith(prefix) for prefix in valid_prefixes):
        return False, f"Invalid phone prefix, must be one of {valid_prefixes}"
    
    return True, None

def validate_id(id_value: any, field_name: str = "ID") -> Tuple[bool, Optional[str]]:
    """
    Validate database ID (must be positive integer)
    
    Returns:
        (is_valid, error_message)
    """
    try:
        id_int = int(id_value)
        if id_int <= 0:
            return False, f"{field_name} must be positive, got {id_int}"
        return True, None
    except (ValueError, TypeError):
        return False, f"{field_name} must be a valid integer"

def validate_string(value: str, field_name: str, min_length: int = 1, max_length: int = 255) -> Tuple[bool, Optional[str]]:
    """
    Validate string input
    
    Returns:
        (is_valid, error_message)
    """
    if not isinstance(value, str):
        return False, f"{field_name} must be a string"
    
    if len(value) < min_length:
        return False, f"{field_name} must be at least {min_length} characters"
    
    if len(value) > max_length:
        return False, f"{field_name} must be at most {max_length} characters"
    
    # Check for SQL injection patterns
    sql_patterns = ['--', ';', 'DROP', 'DELETE', 'INSERT', 'UPDATE', 'UNION', 'SELECT']
    value_upper = value.upper()
    for pattern in sql_patterns:
        if pattern in value_upper:
            return False, f"{field_name} contains invalid characters"
    
    return True, None

def sanitize_string(value: str) -> str:
    """
    Sanitize string input by removing potentially dangerous characters
    """
    if not isinstance(value, str):
        return str(value)
    
    # Remove SQL injection characters
    value = re.sub(r'[;\'\"\\]', '', value)
    
    # Limit to alphanumeric, spaces, and common punctuation
    value = re.sub(r'[^a-zA-Z0-9\s\.,\-_@()]', '', value)
    
    # Trim and limit length
    value = value.strip()[:255]
    
    return value

def validate_points(points: int) -> Tuple[bool, Optional[str]]:
    """
    Validate points value
    
    Returns:
        (is_valid, error_message)
    """
    try:
        points_int = int(points)
        if not (0 <= points_int <= 10):
            return False, f"Points must be between 0 and 10, got {points_int}"
        return True, None
    except (ValueError, TypeError):
        return False, "Points must be a valid integer"

def validate_distance(distance: float) -> Tuple[bool, Optional[str]]:
    """
    Validate distance value (in meters)
    
    Returns:
        (is_valid, error_message)
    """
    try:
        distance_float = float(distance)
        if distance_float < 0:
            return False, f"Distance cannot be negative, got {distance_float}"
        if distance_float > 50000:  # Max 50km
            return False, f"Distance unrealistic (>50km), got {distance_float}m"
        return True, None
    except (ValueError, TypeError):
        return False, "Distance must be a valid number"

def validate_ride_status(status: str) -> Tuple[bool, Optional[str]]:
    """
    Validate ride status
    
    Returns:
        (is_valid, error_message)
    """
    valid_statuses = ['PENDING', 'ACCEPTED', 'PICKUP_CONFIRMED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED', 'EXPIRED']
    
    if not isinstance(status, str):
        return False, "Status must be a string"
    
    status_upper = status.upper()
    if status_upper not in valid_statuses:
        return False, f"Invalid status, must be one of {valid_statuses}"
    
    return True, None
