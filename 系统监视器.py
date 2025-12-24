
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware  # 添加CORS中间件导入
from fastapi.responses import JSONResponse
import psutil
import platform

from datetime import datetime



app = FastAPI(title="系统监视器", description="基于FastAPI的系统资源监视器", version="1.0.0")

# 添加CORS中间件以支持跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境中应指定具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有请求头
)

@app.get("/")
def read_root():
    return {"message": "欢迎使用系统监视器 API", "status": "running"}

@app.get("/system/info")
def get_system_info():
    """获取系统基本信息"""
    uname = platform.uname()
    boot_time = datetime.fromtimestamp(psutil.boot_time())
    
    system_info = {
        "system": uname.system,
        "node_name": uname.node,
        "release": uname.release,
        "version": uname.version,
        "machine": uname.machine,
        "processor": uname.processor,
        "boot_time": boot_time.strftime("%Y-%m-%d %H:%M:%S")
    }
    return system_info


@app.get("/cpu/info")
def get_cpu_info():
    """获取CPU信息"""
    cpu_freq_per_core = []
    if hasattr(psutil, "cpu_freq"):
        # 获取每个逻辑核心的频率信息
        try:
            per_core_freq = psutil.cpu_freq(percpu=True)
            if per_core_freq:
                physical_cores = psutil.cpu_count(logical=False)
                
                # 尝试获取CPU拓扑信息
                # 在Linux系统中，可以从/sys/devices/system/cpu/获取CPU拓扑信息
                import os
                if os.path.exists('/sys/devices/system/cpu/'):
                    # 收集物理核心的频率信息
                    core_info = {}
                    for i in range(len(per_core_freq)):
                        # 检查是否为物理核心（通过检查物理包ID和核心ID）
                        core_thread_path = f"/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list"
                        core_id_path = f"/sys/devices/system/cpu/cpu{i}/topology/core_id"
                        
                        if os.path.exists(core_id_path):
                            try:
                                with open(core_id_path, 'r') as f:
                                    core_id = f.read().strip()
                                
                                # 使用核心ID作为键，确保只记录每个物理核心一次
                                if core_id not in core_info and len(core_info) < physical_cores:
                                    core_info[core_id] = {
                                        "core": f"Physical Core {core_id}",
                                        "current_freq": f"{per_core_freq[i].current:.2f}MHz",
                                        "min_freq": f"{per_core_freq[i].min:.2f}MHz",
                                        "max_freq": f"{per_core_freq[i].max:.2f}MHz"
                                    }
                            except Exception:
                                # 如果无法读取拓扑信息，则使用默认方法
                                if len(cpu_freq_per_core) < physical_cores:
                                    cpu_freq_per_core.append({
                                        "core": f"Core {len(cpu_freq_per_core)}",
                                        "current_freq": f"{per_core_freq[i].current:.2f}MHz",
                                        "min_freq": f"{per_core_freq[i].min:.2f}MHz",
                                        "max_freq": f"{per_core_freq[i].max:.2f}MHz"
                                    })
                    
                    # 使用拓扑信息
                    cpu_freq_per_core = list(core_info.values())
                else:
                    # 如果不是Linux系统或无法获取拓扑信息，则只显示物理核心数的频率
                    for i in range(physical_cores):
                        if i < len(per_core_freq):  # 确保索引不超出范围
                            freq = per_core_freq[i]
                            cpu_freq_per_core.append({
                                "core": f"Core {i}",
                                "current_freq": f"{freq.current:.2f}MHz",
                                "min_freq": f"{freq.min:.2f}MHz",
                                "max_freq": f"{freq.max:.2f}MHz"
                            })
        except Exception:
            # 如果无法获取每个核心的频率信息，则跳过
            pass
    
    cpu_info = {
        "physical_cores": psutil.cpu_count(logical=False),
        "total_cores": psutil.cpu_count(logical=True),
        "max_frequency": f"{psutil.cpu_freq().max:.2f}MHz" if psutil.cpu_freq() else "N/A",
        "min_frequency": f"{psutil.cpu_freq().min:.2f}MHz" if psutil.cpu_freq() else "N/A",
        "current_frequency": f"{psutil.cpu_freq().current:.2f}MHz" if psutil.cpu_freq() else "N/A",
        "cpu_usage_per_core": [f"{percentage}%" for percentage in psutil.cpu_percent(percpu=True, interval=1)[:psutil.cpu_count(logical=False)]],  # 只显示物理核心的使用率
        "total_cpu_usage": f"{psutil.cpu_percent(interval=0.1)}%",
        "cpu_frequency_per_core": cpu_freq_per_core
    }
    return cpu_info



@app.get("/memory/info")
def get_memory_info():
    """获取内存信息"""
    svmem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    memory_info = {
        "virtual_memory": {
            "total": f"{svmem.total / (1024**3):.2f} GB",
            "available": f"{svmem.available / (1024**3):.2f} GB",
            "used": f"{svmem.used / (1024**3):.2f} GB",
            "percentage": f"{svmem.percent}%"
        },
        "swap_memory": {
            "total": f"{swap.total / (1024**3):.2f} GB",
            "free": f"{swap.free / (1024**3):.2f} GB",
            "used": f"{swap.used / (1024**3):.2f} GB",
            "percentage": f"{swap.percent}%"
        }
    }
    return memory_info

@app.get("/disk/info")
def get_disk_info():
    """获取磁盘信息"""
    partitions = psutil.disk_partitions()
    disk_info = []
    
    for partition in partitions:
        try:
            partition_usage = psutil.disk_usage(partition.mountpoint)
            disk_info.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "file_system_type": partition.fstype,
                "total_size": f"{partition_usage.total / (1024**3):.2f} GB",
                "used": f"{partition_usage.used / (1024**3):.2f} GB",
                "free": f"{partition_usage.free / (1024**3):.2f} GB",
                "percentage": f"{partition_usage.percent}%"
            })
        except PermissionError:
            # 磁盘可能没有权限访问
            continue
    
    disk_io = psutil.disk_io_counters()
    if disk_io:
        disk_info.append({
            "io_counters": {
                "read_count": disk_io.read_count,
                "write_count": disk_io.write_count,
                "read_bytes": f"{disk_io.read_bytes / (1024**3):.2f} GB",
                "write_bytes": f"{disk_io.write_bytes / (1024**3):.2f} GB",
                "read_time": f"{disk_io.read_time} ms",
                "write_time": f"{disk_io.write_time} ms"
            }
        })
    
    return {"disk_info": disk_info}

@app.get("/network/info")
def get_network_info():
    """获取网络信息"""
    net_io = psutil.net_io_counters()
    net_if_addrs = psutil.net_if_addrs()
    net_if_stats = psutil.net_if_stats()
    
    network_info = {
        "total_network_io": {
            "bytes_sent": f"{net_io.bytes_sent / (1024**2):.2f} MB",
            "bytes_recv": f"{net_io.bytes_recv / (1024**2):.2f} MB",
            "packets_sent": net_io.packets_sent,
            "packets_recv": net_io.packets_recv,
            "errin": net_io.errin,
            "errout": net_io.errout,
            "dropin": net_io.dropin,
            "dropout": net_io.dropout
        },
        "network_interfaces": {}
    }
    
    for interface, addresses in net_if_addrs.items():
        network_info["network_interfaces"][interface] = {
            "addresses": [],
            "is_up": net_if_stats[interface].isup if interface in net_if_stats else False
        }
        
        for address in addresses:
            if address.family == 2:  # AF_INET (IPv4)
                network_info["network_interfaces"][interface]["addresses"].append({
                    "type": "IPv4",
                    "address": address.address,
                    "netmask": address.netmask,
                    "broadcast": address.broadcast
                })
            elif address.family == 10:  # AF_INET6 (IPv6)
                network_info["network_interfaces"][interface]["addresses"].append({
                    "type": "IPv6",
                    "address": address.address,
                    "netmask": address.netmask
                })
    
    return network_info

@app.get("/processes")
def get_processes():
    """获取进程信息"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'username', 'status', 'cpu_percent', 'memory_percent']):
        try:
            processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    
    # 按CPU使用率排序
    processes.sort(key=lambda x: x['cpu_percent'] if x['cpu_percent'] is not None else 0, reverse=True)
    return {"processes": processes[:20]}  # 只返回前20个进程

@app.get("/system/status")
def get_system_status():
    """获取系统整体状态"""
    # CPU使用率
    cpu_percent = psutil.cpu_percent(interval=None)
    
    # 内存使用情况
    memory = psutil.virtual_memory()
    
    # 磁盘使用情况
    disk_usage = psutil.disk_usage('/')
    
    # 网络IO
    net_io = psutil.net_io_counters()
    
    system_status = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cpu_usage": f"{cpu_percent}%",
        "memory_usage": f"{memory.percent}%",
        "disk_usage": f"{disk_usage.percent}%",
        "network_io": {
            "bytes_sent": net_io.bytes_sent,
            "bytes_recv": net_io.bytes_recv
        }
    }
    
    return system_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("系统监视器:app", host="0.0.0.0", port=8000,reload=True)
