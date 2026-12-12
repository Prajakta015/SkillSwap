"""Simple rate limiting utility using Django's cache framework."""

from django.core.cache import cache


def is_rate_limited(key, max_attempts=5, window_seconds=300):
    """
    Check if a key has exceeded the rate limit.
    
    Args:
        key: Unique identifier for the rate limit bucket (e.g., IP address or email)
        max_attempts: Maximum number of attempts allowed within the window
        window_seconds: Time window in seconds
    
    Returns:
        True if rate limited, False otherwise
    """
    cache_key = f'ratelimit:{key}'
    attempts = cache.get(cache_key, 0)
    
    if attempts >= max_attempts:
        return True
    
    # Increment the counter. Use add to set initial value with timeout.
    # We use a simple increment; there's a minor race condition but acceptable for this scale.
    new_value = attempts + 1
    cache.set(cache_key, new_value, window_seconds)
    
    return False


def reset_rate_limit(key):
    """Reset the rate limit counter for a key."""
    cache_key = f'ratelimit:{key}'
    cache.delete(cache_key)