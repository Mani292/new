# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/sysmon_agent.py
#  System monitor — CPU, RAM, GPU, temps, battery, disk, network
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import psutil
import platform
import socket
from core.agent import BaseAgent

try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


def _cpu_info() -> str:
    freq = psutil.cpu_freq()
    freq_str = f"{freq.current:.0f} MHz" if freq else "N/A"
    lines = [
        f"CPU Usage : {psutil.cpu_percent(interval=0.5)}%",
        f"Cores     : {psutil.cpu_count(logical=False)} physical / {psutil.cpu_count()} logical",
        f"Frequency : {freq_str}",
    ]
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            for name, entries in temps.items():
                for e in entries[:1]:
                    lines.append(f"Temp ({name}): {e.current}°C")
    except Exception:
        pass
    return "\n".join(lines)


def _ram_info() -> str:
    vm = psutil.virtual_memory()
    sw = psutil.swap_memory()
    return (
        f"RAM Total : {vm.total // 1_073_741_824} GB\n"
        f"RAM Used  : {vm.used  // 1_073_741_824} GB ({vm.percent}%)\n"
        f"RAM Free  : {vm.available // 1_073_741_824} GB\n"
        f"Swap Used : {sw.used // 1_073_741_824} GB / {sw.total // 1_073_741_824} GB"
    )


def _disk_info() -> str:
    lines = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            total_gb = usage.total // 1_073_741_824
            used_gb  = usage.used  // 1_073_741_824
            free_gb  = usage.free  // 1_073_741_824
            lines.append(
                f"{part.device} ({part.fstype}): {used_gb}/{total_gb} GB used ({usage.percent}%) — {free_gb} GB free"
            )
        except Exception:
            pass
    return "\n".join(lines) if lines else "No disk info available."


def _network_info() -> str:
    io = psutil.net_io_counters()
    sent_mb = io.bytes_sent   // 1_048_576
    recv_mb = io.bytes_recv   // 1_048_576
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "Unknown"
    lines = [
        f"Hostname  : {hostname}",
        f"Local IP  : {local_ip}",
        f"Sent      : {sent_mb} MB",
        f"Received  : {recv_mb} MB",
    ]
    # List active connections count
    try:
        conns = psutil.net_connections()
        estab = sum(1 for c in conns if c.status == "ESTABLISHED")
        lines.append(f"Active connections: {estab}")
    except Exception:
        pass
    return "\n".join(lines)


def _battery_info() -> str:
    bat = psutil.sensors_battery()
    if not bat:
        return "No battery detected (desktop PC)."
    status = "Charging" if bat.power_plugged else "Discharging"
    secs = bat.secsleft
    time_str = f"{secs // 3600}h {(secs % 3600) // 60}m" if secs > 0 else "Calculating..."
    return (
        f"Battery   : {bat.percent:.1f}%\n"
        f"Status    : {status}\n"
        f"Time left : {time_str}"
    )


def _gpu_info() -> str:
    if not GPU_AVAILABLE:
        return "GPUtil not installed or no NVIDIA GPU detected."
    try:
        gpus = GPUtil.getGPUs()
        if not gpus:
            return "No GPU found."
        lines = []
        for g in gpus:
            lines.append(
                f"GPU: {g.name}\n"
                f"  Load      : {g.load*100:.1f}%\n"
                f"  VRAM Used : {g.memoryUsed:.0f}/{g.memoryTotal:.0f} MB\n"
                f"  Temp      : {g.temperature}°C"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"GPU info error: {e}"


def _system_info() -> str:
    info = platform.uname()
    return (
        f"OS      : {info.system} {info.release} ({info.version})\n"
        f"Machine : {info.machine}\n"
        f"Node    : {info.node}\n"
        f"Processor: {info.processor}"
    )


def _full_status() -> str:
    parts = [
        "── CPU ──────────────────────────────", _cpu_info(),
        "── RAM ──────────────────────────────", _ram_info(),
        "── DISK ─────────────────────────────", _disk_info(),
        "── NETWORK ──────────────────────────", _network_info(),
        "── BATTERY ──────────────────────────", _battery_info(),
        "── GPU ──────────────────────────────", _gpu_info(),
    ]
    return "\n".join(parts)


class SysmonAgent(BaseAgent):
    name = "SysmonAgent"
    description = "Real-time system stats: CPU, RAM, disk, GPU, network, battery, OS info."

    def _register_tools(self):
        r = self.registry
        r.register("cpu_info",     _cpu_info,     "Get CPU usage, cores and temperature")
        r.register("ram_info",     _ram_info,     "Get RAM and swap memory usage")
        r.register("disk_info",    _disk_info,    "Get disk usage for all drives")
        r.register("network_info", _network_info, "Get network stats, IP, data sent/received")
        r.register("battery_info", _battery_info, "Get battery level and charging status")
        r.register("gpu_info",     _gpu_info,     "Get GPU usage, VRAM and temperature")
        r.register("system_info",  _system_info,  "Get OS and hardware info")
        r.register("full_status",  _full_status,  "Get a complete system status report")
