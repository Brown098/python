import psutil
import asyncio
from datetime import datetime

class SystemCollector:
    def __init__(self):
        self.data = {}
        self.running = False
    
    async def start(self):
        if self.running:
            return
        self.running = True

        psutil.cpu_percent(interval=None)
        while True:
           
            self.data = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "system": {
                    "platform": psutil.OSX if hasattr(psutil, "OSX") else "linux",
                    "boot_time": psutil.boot_time()
                },
                "cpu": {
                    "usage": psutil.cpu_percent(interval=None),
                    "cores": psutil.cpu_count(logical=False),
                    "threads": psutil.cpu_count(logical=True)
                },
                "memory": {
                    "total": round(psutil.virtual_memory().total / 1024**3, 2),
                    "used": round(psutil.virtual_memory().used / 1024**3, 2),
                    "percent": psutil.virtual_memory().percent
                },
                "disk": {
                    "total": round(psutil.disk_usage("/").total / 1024**3, 2),
                    "used": round(psutil.disk_usage("/").used / 1024**3, 2),
                    "percent": psutil.disk_usage("/").percent
                }
            }
            await asyncio.sleep(1)
    def get_data(self):
        return self.data