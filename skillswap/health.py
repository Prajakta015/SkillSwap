"""
Health check endpoint for Render and other monitoring services.
"""
import json
from django.http import JsonResponse
from django.db import connection
from django.conf import settings


def health_check(request):
    """
    Health check endpoint for Render and other monitoring services.
    
    Returns:
        - 200 OK with {"status": "healthy"} when healthy
        - 503 Service Unavailable when unhealthy
    """
    health_data = {
        "status": "healthy",
        "checks": {}
    }
    
    # Check database connectivity
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            health_data["checks"]["database"] = "ok"
    except Exception as e:
        health_data["checks"]["database"] = "error"
        health_data["status"] = "unhealthy"
    
    # Check if we can access the database
    # (This will raise an exception if the database is unavailable)
    
    status_code = 200 if health_data["status"] == "healthy" else 503
    return JsonResponse(health_data, status=status_code)


def health_check_detailed(request):
    """
    Detailed health check with more information.
    Only available in DEBUG mode or for internal IPs.
    """
    if not settings.DEBUG and request.META.get('REMOTE_ADDR') not in ['127.0.0.1', '::1']:
        return JsonResponse({"error": "Not found"}, status=404)
    
    health_data = {
        "status": "healthy",
        "checks": {}
    }
    
    # Check database connectivity
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            health_data["checks"]["database"] = "ok"
    except Exception as e:
        health_data["checks"]["database"] = f"error: {str(e)}"
        health_data["status"] = "unhealthy"
    
    # Check cache if configured
    try:
        from django.core.cache import cache
        cache.set("health_check", "ok", 10)
        if cache.get("health_check") == "ok":
            health_data["checks"]["cache"] = "ok"
        else:
            health_data["checks"]["cache"] = "error"
            health_data["status"] = "unhealthy"
    except Exception:
        health_data["checks"]["cache"] = "not_configured"
    
    # Check static files
    try:
        from django.contrib.staticfiles.storage import staticfiles_storage
        if staticfiles_storage.exists('css/design-system.css'):
            health_data["checks"]["static_files"] = "ok"
        else:
            health_data["checks"]["static_files"] = "missing"
            health_data["status"] = "degraded"
    except Exception:
        health_data["checks"]["static_files"] = "error"
        health_data["status"] = "degraded"
    
    status_code = 200 if health_data["status"] == "healthy" else 503
    return JsonResponse(health_data, status=status_code)