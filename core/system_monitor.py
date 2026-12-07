import time

import psutil


def get_system_snapshot():
    """Collect overall system usage and a read-only process snapshot."""
    cpu = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory()
    processes = []

    for proc in psutil.process_iter():
        try:
            with proc.oneshot():
                try:
                    username = proc.username()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    username = "Access denied"
                try:
                    memory_mb = proc.memory_info().rss / (1024 ** 2)
                except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
                    memory_mb = 0.0
                try:
                    threads = proc.num_threads()
                except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
                    threads = 0
                try:
                    create_time = proc.create_time()
                except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
                    create_time = 0.0
                processes.append({
                    "pid": proc.pid,
                    "name": proc.name() or "Unknown",
                    "cpu_percent": max(0.0, proc.cpu_percent(interval=None)),
                    "memory_percent": max(0.0, proc.memory_percent()),
                    "memory_mb": max(0.0, memory_mb),
                    "threads": threads,
                    "create_time": create_time,
                    "status": proc.status(),
                    "username": username,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
    return {
        "cpu_percent": cpu,
        "memory_percent": memory.percent,
        "memory_used_gb": memory.used / (1024 ** 3),
        "memory_total_gb": memory.total / (1024 ** 3),
        "process_count": len(psutil.pids()),
        "cpu_count": psutil.cpu_count(logical=True) or 1,
        "physical_cpu_count": psutil.cpu_count(logical=False) or 1,
        "boot_time": psutil.boot_time(),
        "uptime_seconds": max(0.0, time.time() - psutil.boot_time()),
        "processes": processes,
    }
