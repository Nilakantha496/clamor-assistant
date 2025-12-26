import psutil
import platform
import cpuinfo
import GPUtil
import time
from datetime import datetime, timedelta
import json
import os
import threading
from typing import Dict, List, Optional, Any

class SystemMonitor:
    def __init__(self):
        self.metrics_history = []
        self.max_history = 1000
        self.monitoring = False
        self.alert_thresholds = {
            'cpu_percent': 90.0,
            'memory_percent': 85.0,
            'disk_percent': 90.0,
            'temperature': 85.0,
            'battery_percent': 15.0
        }
        self.alerts = []
        
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        try:
            # CPU Information
            cpu_info = {
                'physical_cores': psutil.cpu_count(logical=False),
                'total_cores': psutil.cpu_count(logical=True),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'cpu_freq': {
                    'current': psutil.cpu_freq().current if psutil.cpu_freq() else None,
                    'max': psutil.cpu_freq().max if psutil.cpu_freq() else None
                },
                'cpu_brand': cpuinfo.get_cpu_info()['brand_raw'] if cpuinfo else 'Unknown'
            }
            
            # Memory Information
            memory = psutil.virtual_memory()
            memory_info = {
                'total_gb': round(memory.total / (1024**3), 2),
                'available_gb': round(memory.available / (1024**3), 2),
                'used_gb': round(memory.used / (1024**3), 2),
                'percent': memory.percent,
                'free_gb': round(memory.free / (1024**3), 2)
            }
            
            # Disk Information
            disk = psutil.disk_usage('/')
            disk_info = {
                'total_gb': round(disk.total / (1024**3), 2),
                'used_gb': round(disk.used / (1024**3), 2),
                'free_gb': round(disk.free / (1024**3), 2),
                'percent': disk.percent
            }
            
            # Network Information
            net_io = psutil.net_io_counters()
            network_info = {
                'bytes_sent_mb': round(net_io.bytes_sent / (1024**2), 2),
                'bytes_recv_mb': round(net_io.bytes_recv / (1024**2), 2),
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv
            }
            
            # Battery Information
            battery_info = {}
            if hasattr(psutil, 'sensors_battery'):
                battery = psutil.sensors_battery()
                if battery:
                    battery_info = {
                        'percent': battery.percent,
                        'power_plugged': battery.power_plugged,
                        'seconds_left': battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None
                    }
            
            # GPU Information
            gpu_info = []
            try:
                gpus = GPUtil.getGPUs()
                for gpu in gpus:
                    gpu_info.append({
                        'id': gpu.id,
                        'name': gpu.name,
                        'load_percent': gpu.load * 100,
                        'memory_used_mb': gpu.memoryUsed,
                        'memory_total_mb': gpu.memoryTotal,
                        'temperature': gpu.temperature
                    })
            except:
                pass
            
            # System Information
            system_info = {
                'os': platform.system(),
                'os_version': platform.version(),
                'os_release': platform.release(),
                'architecture': platform.architecture()[0],
                'machine': platform.machine(),
                'processor': platform.processor(),
                'hostname': platform.node(),
                'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat(),
                'uptime_seconds': time.time() - psutil.boot_time()
            }
            
            # Process Information
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cpu_percent': proc.info['cpu_percent'],
                        'memory_percent': proc.info['memory_percent']
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu': cpu_info,
                'memory': memory_info,
                'disk': disk_info,
                'network': network_info,
                'battery': battery_info,
                'gpu': gpu_info,
                'system': system_info,
                'top_processes': processes[:10]  # Top 10 processes
            }
            
        except Exception as e:
            return {'error': str(e), 'timestamp': datetime.now().isoformat()}
    
    def start_monitoring(self, interval_seconds: int = 5):
        """Start continuous system monitoring"""
        def monitor_thread():
            self.monitoring = True
            while self.monitoring:
                try:
                    metrics = self.get_system_info()
                    self.metrics_history.append(metrics)
                    
                    # Keep only recent history
                    if len(self.metrics_history) > self.max_history:
                        self.metrics_history = self.metrics_history[-self.max_history:]
                    
                    # Check for alerts
                    self._check_alerts(metrics)
                    
                    # Save to log
                    self._save_metrics(metrics)
                    
                    time.sleep(interval_seconds)
                    
                except Exception as e:
                    print(f"Monitoring error: {e}")
                    time.sleep(interval_seconds)
        
        thread = threading.Thread(target=monitor_thread, daemon=True)
        thread.start()
        return thread
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring = False
    
    def _check_alerts(self, metrics: Dict):
        """Check for system alert conditions"""
        alerts = []
        
        # CPU alert
        if metrics.get('cpu', {}).get('cpu_percent', 0) > self.alert_thresholds['cpu_percent']:
            alerts.append({
                'type': 'high_cpu',
                'message': f"High CPU usage: {metrics['cpu']['cpu_percent']}%",
                'level': 'warning',
                'timestamp': datetime.now().isoformat()
            })
        
        # Memory alert
        if metrics.get('memory', {}).get('percent', 0) > self.alert_thresholds['memory_percent']:
            alerts.append({
                'type': 'high_memory',
                'message': f"High memory usage: {metrics['memory']['percent']}%",
                'level': 'warning',
                'timestamp': datetime.now().isoformat()
            })
        
        # Disk alert
        if metrics.get('disk', {}).get('percent', 0) > self.alert_thresholds['disk_percent']:
            alerts.append({
                'type': 'low_disk_space',
                'message': f"Low disk space: {metrics['disk']['percent']}% used",
                'level': 'warning',
                'timestamp': datetime.now().isoformat()
            })
        
        # Battery alert
        battery_percent = metrics.get('battery', {}).get('percent')
        if (battery_percent is not None and 
            battery_percent < self.alert_thresholds['battery_percent'] and
            not metrics.get('battery', {}).get('power_plugged', True)):
            alerts.append({
                'type': 'low_battery',
                'message': f"Low battery: {battery_percent}%",
                'level': 'critical',
                'timestamp': datetime.now().isoformat()
            })
        
        # GPU temperature alert
        for gpu in metrics.get('gpu', []):
            if gpu.get('temperature', 0) > self.alert_thresholds['temperature']:
                alerts.append({
                    'type': 'high_gpu_temp',
                    'message': f"High GPU temperature: {gpu['temperature']}°C",
                    'level': 'warning',
                    'timestamp': datetime.now().isoformat()
                })
        
        # Add new alerts
        self.alerts.extend(alerts)
        
        # Keep only recent alerts (last 100)
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
    
    def _save_metrics(self, metrics: Dict):
        """Save metrics to log file"""
        log_dir = "data/system_logs"
        os.makedirs(log_dir, exist_ok=True)
        
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_file = os.path.join(log_dir, f"metrics_{date_str}.jsonl")
        
        try:
            with open(log_file, 'a') as f:
                f.write(json.dumps(metrics) + '\n')
        except Exception as e:
            print(f"Error saving metrics: {e}")
    
    def get_performance_summary(self, hours: int = 1) -> Dict:
        """Get performance summary for last N hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        relevant_metrics = [
            m for m in self.metrics_history
            if datetime.fromisoformat(m['timestamp']) > cutoff_time
        ]
        
        if not relevant_metrics:
            return {"error": "No metrics available"}
        
        # Calculate averages
        cpu_percentages = [m.get('cpu', {}).get('cpu_percent', 0) for m in relevant_metrics]
        memory_percentages = [m.get('memory', {}).get('percent', 0) for m in relevant_metrics]
        
        return {
            'period_hours': hours,
            'avg_cpu_percent': sum(cpu_percentages) / len(cpu_percentages),
            'max_cpu_percent': max(cpu_percentages),
            'avg_memory_percent': sum(memory_percentages) / len(memory_percentages),
            'max_memory_percent': max(memory_percentages),
            'sample_count': len(relevant_metrics),
            'start_time': relevant_metrics[0]['timestamp'],
            'end_time': relevant_metrics[-1]['timestamp']
        }
    
    def check_system_health(self) -> Dict:
        """Check overall system health"""
        metrics = self.get_system_info()
        
        health_score = 100
        
        # Deduct points for issues
        cpu_usage = metrics.get('cpu', {}).get('cpu_percent', 0)
        if cpu_usage > 80:
            health_score -= 20
        elif cpu_usage > 90:
            health_score -= 40
        
        memory_usage = metrics.get('memory', {}).get('percent', 0)
        if memory_usage > 80:
            health_score -= 20
        elif memory_usage > 90:
            health_score -= 40
        
        disk_usage = metrics.get('disk', {}).get('percent', 0)
        if disk_usage > 90:
            health_score -= 30
        
        battery = metrics.get('battery', {}).get('percent')
        if battery and battery < 10 and not metrics.get('battery', {}).get('power_plugged'):
            health_score -= 50
        
        # Determine status
        if health_score >= 80:
            status = "healthy"
        elif health_score >= 60:
            status = "warning"
        elif health_score >= 40:
            status = "concerning"
        else:
            status = "critical"
        
        return {
            'health_score': max(0, health_score),
            'status': status,
            'timestamp': metrics['timestamp'],
            'metrics': {
                'cpu_usage': cpu_usage,
                'memory_usage': memory_usage,
                'disk_usage': disk_usage,
                'battery_percent': battery
            },
            'recommendations': self._get_health_recommendations(metrics)
        }
    
    def _get_health_recommendations(self, metrics: Dict) -> List[str]:
        """Get recommendations based on system health"""
        recommendations = []
        
        if metrics.get('cpu', {}).get('cpu_percent', 0) > 80:
            recommendations.append("High CPU usage detected. Consider closing unnecessary applications.")
        
        if metrics.get('memory', {}).get('percent', 0) > 80:
            recommendations.append("High memory usage detected. Consider closing memory-intensive applications.")
        
        if metrics.get('disk', {}).get('percent', 0) > 90:
            recommendations.append("Disk space is critically low. Consider deleting unnecessary files.")
        
        battery = metrics.get('battery', {})
        if battery.get('percent', 100) < 20 and not battery.get('power_plugged'):
            recommendations.append("Battery is low. Please connect to power source.")
        
        return recommendations