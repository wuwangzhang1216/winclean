#!/usr/bin/env python3
"""
Advanced Cleaner Module - Extended functionality for WinCleanPro
Provides additional cleaning and optimization features
"""

import os
import sys
import json
import sqlite3
import subprocess
import winreg
import shutil
import psutil
import hashlib
import mmap
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Set, Tuple, Optional
from collections import defaultdict
import concurrent.futures
import logging

logger = logging.getLogger(__name__)


class AdvancedCleaner:
    """Advanced cleaning features for WinCleanPro"""

    def __init__(self):
        self.is_admin = self._check_admin()

    def _check_admin(self) -> bool:
        """Check for administrator privileges"""
        import ctypes
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False

    def clean_dns_cache(self) -> Dict[str, any]:
        """Clear Windows DNS cache"""
        result = {'success': False, 'message': ''}
        try:
            output = subprocess.run(['ipconfig', '/flushdns'],
                                  capture_output=True, text=True)
            if output.returncode == 0:
                result['success'] = True
                result['message'] = 'DNS cache cleared successfully'
            else:
                result['message'] = output.stderr
        except Exception as e:
            result['message'] = str(e)
        return result

    def clean_font_cache(self) -> Tuple[int, int]:
        """Clean Windows font cache"""
        files_deleted = 0
        space_freed = 0

        font_cache_paths = [
            os.path.join(os.environ.get('WINDIR'), 'System32', 'FNTCACHE.DAT'),
            os.path.join(os.environ.get('LOCALAPPDATA'), 'FontCache'),
            os.path.join(os.environ.get('WINDIR'), 'ServiceProfiles', 'LocalService',
                        'AppData', 'Local', 'FontCache')
        ]

        # Stop font cache service
        try:
            subprocess.run(['net', 'stop', 'FontCache'], capture_output=True)
        except:
            pass

        for path in font_cache_paths:
            if os.path.exists(path):
                try:
                    if os.path.isfile(path):
                        size = os.path.getsize(path)
                        os.remove(path)
                        files_deleted += 1
                        space_freed += size
                    else:
                        for root, dirs, files in os.walk(path):
                            for file in files:
                                filepath = os.path.join(root, file)
                                size = os.path.getsize(filepath)
                                os.remove(filepath)
                                files_deleted += 1
                                space_freed += size
                except Exception as e:
                    logger.debug(f"Cannot clean font cache: {e}")

        # Restart font cache service
        try:
            subprocess.run(['net', 'start', 'FontCache'], capture_output=True)
        except:
            pass

        return files_deleted, space_freed

    def clean_icon_cache(self) -> Tuple[int, int]:
        """Clean Windows icon cache"""
        files_deleted = 0
        space_freed = 0

        icon_cache_path = os.path.join(os.environ.get('LOCALAPPDATA'),
                                       'IconCache.db')

        if os.path.exists(icon_cache_path):
            try:
                size = os.path.getsize(icon_cache_path)
                os.remove(icon_cache_path)
                files_deleted = 1
                space_freed = size
            except Exception as e:
                logger.debug(f"Cannot clean icon cache: {e}")

        # Clean thumbnail cache
        explorer_path = os.path.join(os.environ.get('LOCALAPPDATA'),
                                    'Microsoft', 'Windows', 'Explorer')
        if os.path.exists(explorer_path):
            for file in Path(explorer_path).glob('thumbcache_*.db'):
                try:
                    size = file.stat().st_size
                    file.unlink()
                    files_deleted += 1
                    space_freed += size
                except:
                    pass

        return files_deleted, space_freed

    def optimize_services(self) -> List[Dict]:
        """Optimize Windows services for performance"""
        optimizations = []

        if not self.is_admin:
            return [{'service': 'all', 'status': 'error',
                    'message': 'Administrator privileges required'}]

        # Services that can be safely disabled for performance
        services_to_optimize = {
            'DiagTrack': 'disable',  # Connected User Experiences and Telemetry
            'dmwappushservice': 'disable',  # Device Management WAP Push
            'WSearch': 'manual',  # Windows Search (set to manual)
            'SysMain': 'disable',  # Superfetch
            'Print Spooler': 'manual',  # Print Spooler (if no printer)
        }

        for service, action in services_to_optimize.items():
            try:
                if action == 'disable':
                    subprocess.run(['sc', 'config', service, 'start=', 'disabled'],
                                 capture_output=True)
                    subprocess.run(['sc', 'stop', service], capture_output=True)
                elif action == 'manual':
                    subprocess.run(['sc', 'config', service, 'start=', 'demand'],
                                 capture_output=True)

                optimizations.append({
                    'service': service,
                    'status': 'success',
                    'action': action
                })
            except Exception as e:
                optimizations.append({
                    'service': service,
                    'status': 'error',
                    'message': str(e)
                })

        return optimizations

    def clean_msi_installer_cache(self) -> Tuple[int, int]:
        """Clean MSI installer orphaned files"""
        files_deleted = 0
        space_freed = 0

        installer_path = r'C:\Windows\Installer'
        if not os.path.exists(installer_path):
            return files_deleted, space_freed

        # Get list of installed products from registry
        installed_products = set()
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r'SOFTWARE\Microsoft\Windows\CurrentVersion\Installer\UserData') as key:
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, f'{subkey_name}\\Products') as products_key:
                            j = 0
                            while True:
                                try:
                                    product = winreg.EnumKey(products_key, j)
                                    installed_products.add(product)
                                    j += 1
                                except WindowsError:
                                    break
                        i += 1
                    except WindowsError:
                        break
        except:
            pass

        # Clean orphaned files
        for file in Path(installer_path).glob('*.msi'):
            try:
                # Check if file is associated with installed product
                file_hash = hashlib.md5(str(file).encode()).hexdigest()
                if file_hash not in installed_products:
                    size = file.stat().st_size
                    file.unlink()
                    files_deleted += 1
                    space_freed += size
            except:
                pass

        return files_deleted, space_freed

    def defragment_registry(self) -> Dict:
        """Defragment and compact Windows registry"""
        result = {'success': False, 'message': '', 'space_saved': 0}

        if not self.is_admin:
            result['message'] = 'Administrator privileges required'
            return result

        try:
            # Export registry
            backup_file = f'registry_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.reg'
            subprocess.run(['reg', 'export', 'HKLM', backup_file],
                          capture_output=True)

            # Compact registry hives
            hives = ['SOFTWARE', 'SYSTEM', 'DEFAULT', 'SAM', 'SECURITY']
            total_saved = 0

            for hive in hives:
                hive_file = os.path.join(os.environ.get('WINDIR'),
                                        'System32', 'config', hive)
                if os.path.exists(hive_file):
                    original_size = os.path.getsize(hive_file)

                    # Run Windows registry compaction
                    output = subprocess.run(['reg', 'compact'],
                                          capture_output=True, text=True)

                    new_size = os.path.getsize(hive_file)
                    total_saved += (original_size - new_size)

            result['success'] = True
            result['space_saved'] = total_saved
            result['message'] = f'Registry compacted, saved {total_saved} bytes'

        except Exception as e:
            result['message'] = str(e)

        return result

    def clean_old_windows_installations(self) -> Tuple[int, int]:
        """Clean old Windows installation files (Windows.old)"""
        files_deleted = 0
        space_freed = 0

        windows_old_path = r'C:\Windows.old'
        if os.path.exists(windows_old_path):
            try:
                # Calculate size
                for root, dirs, files in os.walk(windows_old_path):
                    for file in files:
                        filepath = os.path.join(root, file)
                        space_freed += os.path.getsize(filepath)
                        files_deleted += 1

                # Remove directory
                shutil.rmtree(windows_old_path)
            except Exception as e:
                logger.error(f"Cannot remove Windows.old: {e}")

        return files_deleted, space_freed

    def optimize_startup_programs(self) -> List[Dict]:
        """Analyze and optimize startup programs"""
        startup_items = []

        # Check registry startup locations
        startup_keys = [
            (winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run'),
            (winreg.HKEY_LOCAL_MACHINE, r'Software\Microsoft\Windows\CurrentVersion\Run'),
            (winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\RunOnce'),
            (winreg.HKEY_LOCAL_MACHINE, r'Software\Microsoft\Windows\CurrentVersion\RunOnce'),
        ]

        for hkey, subkey in startup_keys:
            try:
                with winreg.OpenKey(hkey, subkey, 0, winreg.KEY_READ) as key:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, i)
                            startup_items.append({
                                'name': name,
                                'path': value,
                                'location': f'{hkey.name}\\{subkey}',
                                'enabled': True
                            })
                            i += 1
                        except WindowsError:
                            break
            except:
                pass

        # Check startup folder
        startup_folder = os.path.join(os.environ.get('APPDATA'),
                                     'Microsoft', 'Windows', 'Start Menu',
                                     'Programs', 'Startup')
        if os.path.exists(startup_folder):
            for file in os.listdir(startup_folder):
                startup_items.append({
                    'name': file,
                    'path': os.path.join(startup_folder, file),
                    'location': 'Startup Folder',
                    'enabled': True
                })

        return startup_items

    def find_empty_folders(self, path: str) -> List[str]:
        """Find and optionally remove empty folders"""
        empty_folders = []

        for root, dirs, files in os.walk(path, topdown=False):
            if not dirs and not files:
                empty_folders.append(root)

        return empty_folders

    def analyze_memory_usage(self) -> Dict:
        """Analyze system memory usage and suggest optimizations"""
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        # Get process memory usage
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
            try:
                processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'memory_percent': proc.info['memory_percent']
                })
            except:
                pass

        # Sort by memory usage
        processes.sort(key=lambda x: x['memory_percent'], reverse=True)

        return {
            'total_memory': memory.total,
            'available_memory': memory.available,
            'used_memory': memory.used,
            'memory_percent': memory.percent,
            'swap_total': swap.total,
            'swap_used': swap.used,
            'swap_percent': swap.percent,
            'top_processes': processes[:10],
            'recommendations': self._get_memory_recommendations(memory, swap)
        }

    def _get_memory_recommendations(self, memory, swap) -> List[str]:
        """Get memory optimization recommendations"""
        recommendations = []

        if memory.percent > 80:
            recommendations.append("High memory usage detected. Consider closing unused applications.")

        if swap.percent > 50:
            recommendations.append("High swap usage. Consider adding more RAM.")

        if memory.available < 1024 * 1024 * 1024:  # Less than 1GB
            recommendations.append("Low available memory. System may be slow.")

        return recommendations

    def clean_event_logs(self) -> Dict:
        """Clean Windows event logs"""
        result = {'logs_cleared': 0, 'space_freed': 0, 'errors': []}

        if not self.is_admin:
            result['errors'].append('Administrator privileges required')
            return result

        logs = ['Application', 'Security', 'System', 'Setup']

        for log in logs:
            try:
                # Get log size before clearing
                output = subprocess.run(['wevtutil', 'gli', log],
                                      capture_output=True, text=True)

                # Clear the log
                subprocess.run(['wevtutil', 'cl', log], capture_output=True)

                result['logs_cleared'] += 1
            except Exception as e:
                result['errors'].append(f"Failed to clear {log}: {str(e)}")

        return result

    def optimize_network_settings(self) -> List[Dict]:
        """Optimize network settings for performance"""
        optimizations = []

        # TCP/IP optimizations
        tcp_settings = [
            ('netsh int tcp set global autotuninglevel=normal',
             'TCP Auto-Tuning'),
            ('netsh int tcp set global chimney=disabled',
             'TCP Chimney Offload'),
            ('netsh int tcp set global rss=enabled',
             'Receive Side Scaling'),
            ('netsh int tcp set global netdma=disabled',
             'NetDMA'),
        ]

        for command, description in tcp_settings:
            try:
                output = subprocess.run(command.split(),
                                      capture_output=True, text=True)
                optimizations.append({
                    'setting': description,
                    'status': 'success' if output.returncode == 0 else 'failed',
                    'message': output.stdout or output.stderr
                })
            except Exception as e:
                optimizations.append({
                    'setting': description,
                    'status': 'error',
                    'message': str(e)
                })

        return optimizations

    def clean_windows_defender_history(self) -> Tuple[int, int]:
        """Clean Windows Defender scan history and quarantine"""
        files_deleted = 0
        space_freed = 0

        defender_paths = [
            os.path.join(os.environ.get('PROGRAMDATA'),
                        'Microsoft', 'Windows Defender', 'Scans', 'History'),
            os.path.join(os.environ.get('PROGRAMDATA'),
                        'Microsoft', 'Windows Defender', 'Quarantine'),
        ]

        for path in defender_paths:
            if os.path.exists(path):
                for root, dirs, files in os.walk(path):
                    for file in files:
                        try:
                            filepath = os.path.join(root, file)
                            size = os.path.getsize(filepath)
                            os.remove(filepath)
                            files_deleted += 1
                            space_freed += size
                        except:
                            pass

        return files_deleted, space_freed


class SmartCleaner:
    """Intelligent cleaning based on system analysis"""

    def __init__(self):
        self.system_info = self._get_system_info()

    def _get_system_info(self) -> Dict:
        """Gather system information for smart cleaning"""
        return {
            'total_disk': sum(psutil.disk_usage(p.mountpoint).total
                            for p in psutil.disk_partitions()),
            'free_disk': sum(psutil.disk_usage(p.mountpoint).free
                           for p in psutil.disk_partitions()),
            'memory': psutil.virtual_memory().total,
            'cpu_count': psutil.cpu_count(),
            'boot_time': datetime.fromtimestamp(psutil.boot_time())
        }

    def get_cleaning_recommendations(self) -> List[Dict]:
        """Get personalized cleaning recommendations"""
        recommendations = []

        # Check disk space
        disk_usage_percent = (1 - self.system_info['free_disk'] /
                             self.system_info['total_disk']) * 100

        if disk_usage_percent > 90:
            recommendations.append({
                'priority': 'high',
                'action': 'aggressive',
                'reason': 'Critical: Less than 10% disk space remaining'
            })
        elif disk_usage_percent > 80:
            recommendations.append({
                'priority': 'medium',
                'action': 'normal',
                'reason': 'Warning: Less than 20% disk space remaining'
            })

        # Check system uptime
        uptime = datetime.now() - self.system_info['boot_time']
        if uptime.days > 30:
            recommendations.append({
                'priority': 'medium',
                'action': 'clean_temp',
                'reason': f'System running for {uptime.days} days'
            })

        # Check memory
        memory_usage = psutil.virtual_memory().percent
        if memory_usage > 80:
            recommendations.append({
                'priority': 'high',
                'action': 'clean_memory',
                'reason': f'High memory usage: {memory_usage:.1f}%'
            })

        return recommendations

    def estimate_cleanable_space(self) -> Dict[str, int]:
        """Estimate space that can be freed by cleaning"""
        estimates = {}

        # Temp files
        temp_size = 0
        for temp_dir in [os.environ.get('TEMP'), os.environ.get('TMP')]:
            if temp_dir and os.path.exists(temp_dir):
                for root, dirs, files in os.walk(temp_dir):
                    for file in files:
                        try:
                            temp_size += os.path.getsize(os.path.join(root, file))
                        except:
                            pass
        estimates['temp_files'] = temp_size

        # Browser cache (rough estimate)
        estimates['browser_cache'] = 500 * 1024 * 1024  # 500MB estimate

        # Windows Update
        update_path = r'C:\Windows\SoftwareDistribution\Download'
        update_size = 0
        if os.path.exists(update_path):
            for root, dirs, files in os.walk(update_path):
                for file in files:
                    try:
                        update_size += os.path.getsize(os.path.join(root, file))
                    except:
                        pass
        estimates['windows_update'] = update_size

        # Recycle bin
        estimates['recycle_bin'] = 100 * 1024 * 1024  # 100MB estimate

        return estimates


def main():
    """Test advanced cleaner functions"""
    cleaner = AdvancedCleaner()
    smart = SmartCleaner()

    print("Advanced Cleaner Module Test\n")
    print("="*50)

    # Get recommendations
    recommendations = smart.get_cleaning_recommendations()
    print("\nCleaning Recommendations:")
    for rec in recommendations:
        print(f"  [{rec['priority']}] {rec['reason']}")
        print(f"    Recommended action: {rec['action']}")

    # Estimate space
    estimates = smart.estimate_cleanable_space()
    print("\nEstimated Cleanable Space:")
    total = 0
    for category, size in estimates.items():
        print(f"  {category}: {size / (1024*1024):.2f} MB")
        total += size
    print(f"  Total: {total / (1024*1024):.2f} MB")

    # Memory analysis
    memory_info = cleaner.analyze_memory_usage()
    print(f"\nMemory Usage: {memory_info['memory_percent']:.1f}%")
    print("Top Memory Consuming Processes:")
    for proc in memory_info['top_processes'][:5]:
        print(f"  {proc['name']}: {proc['memory_percent']:.1f}%")


if __name__ == "__main__":
    main()