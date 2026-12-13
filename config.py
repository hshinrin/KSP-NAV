# config.py
KSP_PLANETS = {
    "Kerbin": 600000,
    "Eve": 700000,
    "Duna": 320000,
    "Laythe": 500000,
    "Custom/Mod": 1.0
}

WAYPOINT_INTERVAL_METERS = 100000.0

def format_time(seconds: float) -> str:
    """Converte segundos para um formato legível (H M S)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    segs = int(seconds % 60)
    if hours > 0: return f"{hours}h {minutes}m {segs}s"
    if minutes > 0: return f"{minutes}m {segs}s"
    return f"{segs}s"