from __future__ import annotations
import os
import sys
import time
import shutil
import platform
import threading
from io import BytesIO
from pathlib import Path
from PIL import Image
from app.core.index import *
from app.module.commandLoader import _reply_rich
CACHE_DIR = "data/assets/cache/image"
try:
    from src.services.pillow.detailDraw import (
        render_system_detail_canvas,
        render_fallback_detail_canvas,
    )
    _RENDER_MODULE_OK = True
except Exception:
    _RENDER_MODULE_OK = False
def fetch_real_bot_avatar_image(this, size: int = 240) -> Image.Image | None:
    try:
        avatar_url = None
        target_uid = getattr(this, "uid", None)
        if not target_uid:
            return None
        try:
            from src.command.chat_bot.av import fetch_avatar_hd
            avatar_url = fetch_avatar_hd(this, target_uid, avatar_size=size)
        except Exception:
            avatar_url = None
        if not avatar_url:
            try:
                avatar_info = this.getAvatar(target_uid, avatarSize=size)
                if isinstance(avatar_info, dict):
                    avatar_url = (
                        avatar_info.get("bk_full_avatar")
                        or avatar_info.get("avatar")
                        or avatar_info.get("thumbSrc")
                    )
            except Exception:
                avatar_url = None
        if avatar_url:
            import requests
            if avatar_url.startswith("//"):
                avatar_url = "https:" + avatar_url
            resp = requests.get(avatar_url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200 and resp.content:
                im = Image.open(BytesIO(resp.content)).convert("RGBA")
                return im
    except Exception:
        pass
    return None
def collect_system_metrics(this) -> dict:
    metrics = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "bot_name": getattr(this, "bot", None) or "Zalo Bot",
        "bot_uid": str(getattr(this, "uid", "N/A")),
        "bot_prefix": str(getattr(this, "prefix", "/")),
        "bot_commands": str(len(getattr(this, "commands", {}))),
        "latency": "Online • Active",
    }
    metrics["avatar_img"] = fetch_real_bot_avatar_image(this, size=240)
    cpu_pct = 0.0
    per_cpu_list = []
    try:
        import psutil
        cpu_pct = psutil.cpu_percent(interval=0.1)
        per_cpu_list = psutil.cpu_percent(interval=None, percpu=True)
        if not per_cpu_list:
            per_cpu_list = [cpu_pct]
    except Exception:
        try:
            def read_proc_stat():
                with open("/proc/stat", "r", encoding="utf-8") as f:
                    fields = [float(x) for x in f.readline().strip().split()[1:]]
                idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
                total = sum(fields)
                return idle, total
            i1, t1 = read_proc_stat()
            time.sleep(0.08)
            i2, t2 = read_proc_stat()
            d_total = max(1.0, t2 - t1)
            d_idle = i2 - i1
            cpu_pct = max(0.0, min(100.0, 100.0 * (1.0 - (d_idle / d_total))))
            per_cpu_list = [cpu_pct]
        except Exception:
            try:
                load = os.getloadavg()
                cores = os.cpu_count() or 1
                cpu_pct = min(100.0, (load[0] / cores) * 100.0)
                per_cpu_list = [cpu_pct]
            except Exception:
                cpu_pct = 0.0
                per_cpu_list = [0.0]
    metrics["cpu_percent"] = round(cpu_pct, 1)
    metrics["per_cpu"] = [round(x, 1) for x in per_cpu_list]
    try:
        import psutil
        logical_c = psutil.cpu_count(logical=True) or os.cpu_count() or 1
        physical_c = psutil.cpu_count(logical=False) or (logical_c // 2 if logical_c > 1 else 1)
    except Exception:
        logical_c = os.cpu_count() or 1
        physical_c = max(1, logical_c // 2) if logical_c > 1 else 1
    metrics["cpu_cores"] = logical_c
    metrics["cpu_physical_cores"] = physical_c
    try:
        metrics["cpu_arch"] = platform.machine() or "x86_64"
    except Exception:
        metrics["cpu_arch"] = "N/A"
    try:
        load = os.getloadavg()
        metrics["cpu_load"] = f"{load[0]:.2f}, {load[1]:.2f}, {load[2]:.2f}"
        metrics["load_1"] = f"{load[0]:.2f}"
        metrics["load_5"] = f"{load[1]:.2f}"
        metrics["load_15"] = f"{load[2]:.2f}"
    except Exception:
        metrics["cpu_load"] = "N/A"
        metrics["load_1"] = "N/A"
        metrics["load_5"] = "N/A"
        metrics["load_15"] = "N/A"
    cpu_freq_str = "Dynamic Multi-Core"
    try:
        import psutil
        if hasattr(psutil, "cpu_freq"):
            cfreq = psutil.cpu_freq()
            if cfreq and cfreq.current:
                cpu_freq_str = f"{cfreq.current:.0f} MHz" if cfreq.current < 1000 else f"{cfreq.current/1000:.2f} GHz"
    except Exception:
        pass
    if cpu_freq_str == "Dynamic Multi-Core" and os.path.exists("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"):
        try:
            with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "r", encoding="utf-8") as f:
                khz = int(f.read().strip())
                cpu_freq_str = f"{khz/1000:.0f} MHz" if khz < 1000000 else f"{khz/1000000:.2f} GHz"
        except Exception:
            pass
    metrics["cpu_freq"] = cpu_freq_str
    ram_total_bytes = 0
    ram_pct = 0.0
    ram_used_str = "N/A"
    ram_total_str = "N/A"
    ram_free_str = "N/A"
    ram_avail_str = "N/A"
    try:
        import psutil
        vm = psutil.virtual_memory()
        ram_pct = vm.percent
        ram_total_bytes = vm.total
        ram_used_str = f"{vm.used / (1024**3):.2f} GB"
        ram_total_str = f"{vm.total / (1024**3):.2f} GB"
        ram_free_str = f"{vm.free / (1024**3):.2f} GB"
        ram_avail_str = f"{vm.available / (1024**3):.2f} GB"
    except Exception:
        try:
            if os.path.exists("/proc/meminfo"):
                with open("/proc/meminfo", "r", encoding="utf-8") as f:
                    meminfo = {}
                    for line in f:
                        parts = line.split(":")
                        if len(parts) == 2:
                            k = parts[0].strip()
                            v = parts[1].strip().split()[0]
                            meminfo[k] = int(v) * 1024
                    t = meminfo.get("MemTotal", 0)
                    f_mem = meminfo.get("MemFree", 0)
                    a_mem = meminfo.get("MemAvailable", f_mem)
                    u = max(0, t - a_mem)
                    if t > 0:
                        ram_pct = round((u / t) * 100, 1)
                        ram_total_bytes = t
                        ram_used_str = f"{u / (1024**3):.2f} GB"
                        ram_total_str = f"{t / (1024**3):.2f} GB"
                        ram_free_str = f"{f_mem / (1024**3):.2f} GB"
                        ram_avail_str = f"{a_mem / (1024**3):.2f} GB"
        except Exception:
            pass
    metrics["ram_percent"] = round(ram_pct, 1)
    metrics["ram_used"] = ram_used_str
    metrics["ram_total"] = ram_total_str
    metrics["ram_free"] = ram_free_str
    metrics["ram_available"] = ram_avail_str
    bot_ram_rss_str = "N/A"
    bot_ram_pct_str = "N/A"
    try:
        import psutil
        proc = psutil.Process(os.getpid())
        rss_bytes = proc.memory_info().rss
        bot_ram_rss_str = f"{rss_bytes / (1024**2):.1f} MB"
        if ram_total_bytes > 0:
            pct_val = (rss_bytes / ram_total_bytes) * 100
            bot_ram_pct_str = f"{pct_val:.2f}%"
        else:
            bot_ram_pct_str = f"{proc.memory_percent():.2f}%"
    except Exception:
        try:
            import resource
            rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            rss_bytes = rss_kb * 1024
            bot_ram_rss_str = f"{rss_bytes / (1024**2):.1f} MB"
            if ram_total_bytes > 0:
                bot_ram_pct_str = f"{(rss_bytes / ram_total_bytes) * 100:.2f}%"
        except Exception:
            pass
    metrics["bot_ram_rss"] = bot_ram_rss_str
    metrics["bot_ram_pct"] = bot_ram_pct_str
    disk_pct = 0.0
    disk_used_str = "N/A"
    disk_total_str = "N/A"
    disk_free_str = "N/A"
    disk_fs_str = "ext4 / flash"
    try:
        du = shutil.disk_usage(os.getcwd())
        disk_total_str = f"{du.total / (1024**3):.1f} GB"
        disk_used_str = f"{du.used / (1024**3):.1f} GB"
        disk_free_str = f"{du.free / (1024**3):.1f} GB"
        if du.total > 0:
            disk_pct = round((du.used / du.total) * 100, 1)
    except Exception:
        pass
    try:
        import psutil
        parts = psutil.disk_partitions()
        for p in parts:
            if p.mountpoint == "/" or p.mountpoint == os.getcwd():
                disk_fs_str = p.fstype or "ext4"
                break
    except Exception:
        pass
    metrics["disk_percent"] = round(disk_pct, 1)
    metrics["disk_used"] = disk_used_str
    metrics["disk_total"] = disk_total_str
    metrics["disk_free"] = disk_free_str
    metrics["disk_filesystem"] = disk_fs_str
    try:
        if not hasattr(this, "_uptime_start"):
            this._uptime_start = time.time()
        bot_elapsed = time.time() - this._uptime_start
        b_d = int(bot_elapsed // 86400)
        b_h = int((bot_elapsed % 86400) // 3600)
        b_m = int((bot_elapsed % 3600) // 60)
        b_s = int(bot_elapsed % 60)
        b_parts = []
        if b_d > 0:
            b_parts.append(f"{b_d}d")
        if b_h > 0 or b_d > 0:
            b_parts.append(f"{b_h}h")
        b_parts.append(f"{b_m}m")
        b_parts.append(f"{b_s}s")
        metrics["bot_uptime"] = " ".join(b_parts)
    except Exception:
        metrics["bot_uptime"] = "N/A"
    try:
        sys_uptime_seconds = 0
        try:
            import psutil
            if hasattr(psutil, "boot_time"):
                sys_uptime_seconds = time.time() - psutil.boot_time()
        except Exception:
            pass
        if sys_uptime_seconds <= 0 and os.path.exists("/proc/uptime"):
            try:
                with open("/proc/uptime", "r", encoding="utf-8") as f:
                    sys_uptime_seconds = float(f.readline().split()[0])
            except Exception:
                pass
        if sys_uptime_seconds > 0:
            s_d = int(sys_uptime_seconds // 86400)
            s_h = int((sys_uptime_seconds % 86400) // 3600)
            s_m = int((sys_uptime_seconds % 3600) // 60)
            s_parts = []
            if s_d > 0:
                s_parts.append(f"{s_d}d")
            if s_h > 0 or s_d > 0:
                s_parts.append(f"{s_h}h")
            s_parts.append(f"{s_m}m")
            metrics["sys_uptime"] = " ".join(s_parts)
        else:
            metrics["sys_uptime"] = "N/A"
    except Exception:
        metrics["sys_uptime"] = "N/A"
    try:
        is_termux = (
            "TERMUX_VERSION" in os.environ
            or "com.termux" in sys.prefix
            or os.path.exists("/data/data/com.termux")
        )
        if is_termux:
            metrics["os_name"] = "Android Termux"
            termux_ver = os.environ.get("TERMUX_VERSION", "")
            metrics["os_env"] = f"Termux {termux_ver} ({platform.machine()})" if termux_ver else f"Linux {platform.release()[:12]}"
        else:
            distro = None
            if os.path.exists("/etc/os-release"):
                try:
                    with open("/etc/os-release", "r", encoding="utf-8") as f:
                        for line in f:
                            if line.startswith("PRETTY_NAME="):
                                distro = line.split("=", 1)[1].strip().strip('"')
                                break
                except Exception:
                    pass
            if distro:
                metrics["os_name"] = distro.split("(")[0].strip()
                metrics["os_env"] = f"Linux {platform.release()[:10]} ({platform.machine()})"
            else:
                metrics["os_name"] = f"{platform.system()} {platform.release()[:12]}"
                metrics["os_env"] = f"{platform.system()} ({platform.machine()})"
    except Exception:
        metrics["os_name"] = "Linux System"
        metrics["os_env"] = "Linux Kernel"
    try:
        metrics["python_ver"] = f"Python {platform.python_version()}"
        metrics["python_mode"] = f"{platform.python_implementation()} {'64-bit' if sys.maxsize > 2**32 else '32-bit'}"
    except Exception:
        metrics["python_ver"] = f"Python {sys.version.split()[0]}"
        metrics["python_mode"] = "CPython"
    try:
        metrics["bot_pid"] = str(os.getpid())
        metrics["bot_ppid"] = str(os.getppid())
    except Exception:
        metrics["bot_pid"] = "N/A"
        metrics["bot_ppid"] = "N/A"
    try:
        metrics["bot_threads"] = str(threading.active_count())
    except Exception:
        metrics["bot_threads"] = "N/A"
    metrics["proc_status"] = "Running (Active)"
    return metrics
def detailCommand(self, message, data, userId, threadId, type):
    uid_str = str(userId)
    try:
        self.sendReaction(data, "💅", threadId, type, 100000000)
    except Exception:
        pass
    def _execute():
        out_path = None
        w, h = 1600, 960
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            ts_ms = int(time.time() * 1000)
            out_path = os.path.join(CACHE_DIR, f"detail_{self.uid}_{ts_ms}.jpg")
            metrics = collect_system_metrics(self)
            render_success = False
            if _RENDER_MODULE_OK:
                try:
                    out_path, w, h = render_system_detail_canvas(metrics, out_path)
                    render_success = True
                except Exception as render_err:
                    logger.errorw(f"[detail] Lỗi render chính: {render_err}, chuyển sang fallback canvas")
            if not render_success:
                try:
                    from src.services.pillow.detailDraw import render_fallback_detail_canvas
                    out_path, w, h = render_fallback_detail_canvas(metrics, out_path)
                except Exception as fb_err:
                    logger.errorw(f"[detail] Fallback canvas cũng lỗi: {fb_err}")
                    raise fb_err
            self.sendLocalImage(
                out_path,
                threadId=threadId,
                type=type,
                width=w,
                height=h,
                message=None,
            )
            try:
                self.sendReaction(data, "", threadId, type, -1)
                self.sendReaction(data, "👀", threadId, type, 100000000)
            except Exception:
                pass
            try:
                if out_path and os.path.exists(out_path):
                    os.remove(out_path)
            except Exception:
                pass
        except Exception as e:
            try:
                self.sendReaction(data, "", threadId, type, -1)
            except Exception:
                pass
            logger.errorw(f"[detail] Lỗi thực thi lệnh detail: {e} (File lưu lại tại: {out_path})")
            debug_info = f"\n📁 File debug: {out_path}" if (out_path and os.path.exists(out_path)) else ""
            try:
                self.replyMessageStyle(
                    f"❌ Lỗi hiển thị chi tiết hệ thống: {e}{debug_info}",
                    data,
                    threadId,
                    type,
                    color="r",
                    title="ERROR",
                    userId=userId,
                )
            except Exception:
                pass
    threading.Thread(target=_execute, daemon=True).start()
dependencies = {
    "name":        "detail",
    "permission":  0,
    "cooldown":    3,
    "description": "Hiển thị chi tiết thông tin hệ thống và trạng thái bot (canvas cao cấp)",
    "alias":       ["sysdetail", "systemdetail", "sysinfo", "stats", "botinfo"],
    "main":        detailCommand,
}