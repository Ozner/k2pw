"""
Utilities package for k2pw converter.

Contains utility modules for:
- Selector normalization and conversion
- Environment variable mapping
- Common helper functions
"""

from .selectors import normalize_selector, convert_katalon_selector
from .envmap import map_profiles_to_env, extract_global_variables

__all__ = [
    "normalize_selector",
    "convert_katalon_selector", 
    "map_profiles_to_env",
    "extract_global_variables"
]
