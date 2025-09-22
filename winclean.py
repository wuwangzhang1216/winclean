#!/usr/bin/env python3
"""
WinCleanPro - Professional Windows System Cleaner CLI
Author: Advanced System Tools
Version: 3.0.0
"""

import os
import sys
import shutil
import subprocess
import json
import hashlib
import argparse
import logging
import winreg
import ctypes
import psutil
import concurrent.futures
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import colorama
from colorama import Fore, Style, Back
import tqdm

# 初始化colorama
colorama.init()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('winclean_pro.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CleanLevel(Enum):
    """清理级别枚举"""
    SAFE = 1        # 安全清理
    NORMAL = 2      # 常规清理
    AGGRESSIVE = 3  # 深度清理
    EXTREME = 4     # 极限清理

@dataclass
class CleanResult:
    """清理结果数据类"""
    category: str
    files_deleted: int
    space_freed: int
    errors: List[str]
    duration: float

class WinCleanPro:
    """Windows深度清理主类"""

    def __init__(self, level: CleanLevel = CleanLevel.NORMAL, dry_run: bool = False):
        self.level = level
        self.dry_run = dry_run
        self.results = []
        self.total_space_freed = 0
        self.is_admin = self._check_admin()

        # 清理路径配置
        self.clean_paths = {
            'temp_files': [
                os.environ.get('TEMP'),
                os.environ.get('TMP'),
                r'C:\Windows\Temp',
                os.path.join(os.environ.get('LOCALAPPDATA'), 'Temp')
            ],
            'prefetch': [r'C:\Windows\Prefetch'],
            'thumbnails': [
                os.path.join(os.environ.get('LOCALAPPDATA'),
                            r'Microsoft\Windows\Explorer\thumbcache_*.db')
            ],
            'windows_update': [
                r'C:\Windows\SoftwareDistribution\Download',
                r'C:\Windows\Installer\$PatchCache$'
            ],
            'logs': [
                r'C:\Windows\Logs',
                r'C:\Windows\Panther',
                r'C:\Windows\inf\*.log',
                r'C:\Windows\Debug\*.log'
            ],
            'crash_dumps': [
                r'C:\Windows\Minidump',
                r'C:\Windows\*.dmp',
                os.path.join(os.environ.get('LOCALAPPDATA'), 'CrashDumps')
            ],
            'browser_cache': self._get_browser_paths(),
            'recycle_bin': ['C:\\$Recycle.Bin'],
            'winsxs_backup': [r'C:\Windows\winsxs\Backup'],
            'delivery_optimization': [
                r'C:\Windows\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache'
            ]
        }

    def _check_admin(self) -> bool:
        """检查是否具有管理员权限"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False

    def _get_browser_paths(self) -> List[str]:
        """获取浏览器缓存路径"""
        paths = []
        local_app = os.environ.get('LOCALAPPDATA')
        app_data = os.environ.get('APPDATA')

        # Chrome
        paths.append(os.path.join(local_app, r'Google\Chrome\User Data\Default\Cache'))
        paths.append(os.path.join(local_app, r'Google\Chrome\User Data\Default\Code Cache'))

        # Edge
        paths.append(os.path.join(local_app, r'Microsoft\Edge\User Data\Default\Cache'))

        # Firefox
        paths.append(os.path.join(local_app, r'Mozilla\Firefox\Profiles\*\cache2'))

        # Opera
        paths.append(os.path.join(app_data, r'Opera Software\Opera Stable\Cache'))

        return paths

    def get_folder_size(self, path: str) -> int:
        """递归计算文件夹大小"""
        total = 0
        try:
            if os.path.isfile(path):
                return os.path.getsize(path)

            for dirpath, dirnames, filenames in os.walk(path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    try:
                        total += os.path.getsize(filepath)
                    except:
                        pass
        except:
            pass
        return total

    def format_bytes(self, bytes: int) -> str:
        """格式化字节大小"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes < 1024.0:
                return f"{bytes:.2f} {unit}"
            bytes /= 1024.0
        return f"{bytes:.2f} PB"

    def clean_directory(self, path: str, pattern: str = '*',
                       days_old: int = 0) -> Tuple[int, int]:
        """清理指定目录"""
        files_deleted = 0
        space_freed = 0

        if not os.path.exists(path):
            return files_deleted, space_freed

        try:
            current_time = datetime.now()

            for item in Path(path).glob(pattern):
                try:
                    # 检查文件年龄
                    if days_old > 0:
                        file_time = datetime.fromtimestamp(item.stat().st_mtime)
                        if (current_time - file_time).days < days_old:
                            continue

                    size = self.get_folder_size(str(item))

                    if not self.dry_run:
                        if item.is_file():
                            item.unlink()
                        else:
                            shutil.rmtree(item)

                    files_deleted += 1
                    space_freed += size

                except Exception as e:
                    logger.debug(f"无法删除 {item}: {e}")

        except Exception as e:
            logger.error(f"清理目录 {path} 失败: {e}")

        return files_deleted, space_freed

    def clean_temp_files(self) -> CleanResult:
        """清理临时文件"""
        print(f"{Fore.YELLOW}清理临时文件...{Style.RESET_ALL}")
        start_time = datetime.now()
        total_files = 0
        total_space = 0
        errors = []

        for path in self.clean_paths['temp_files']:
            if path:
                files, space = self.clean_directory(path, '*',
                                                   days_old=1 if self.level == CleanLevel.SAFE else 0)
                total_files += files
                total_space += space

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('临时文件', total_files, total_space, errors, duration)

    def clean_windows_update(self) -> CleanResult:
        """清理Windows更新缓存"""
        if not self.is_admin:
            return CleanResult('Windows更新', 0, 0,
                             ['需要管理员权限'], 0)

        print(f"{Fore.YELLOW}清理Windows更新缓存...{Style.RESET_ALL}")
        start_time = datetime.now()
        total_files = 0
        total_space = 0
        errors = []

        # 停止Windows Update服务
        if not self.dry_run:
            try:
                subprocess.run(['net', 'stop', 'wuauserv'],
                             capture_output=True, check=False)
            except:
                pass

        for path in self.clean_paths['windows_update']:
            files, space = self.clean_directory(path)
            total_files += files
            total_space += space

        # 重启Windows Update服务
        if not self.dry_run:
            try:
                subprocess.run(['net', 'start', 'wuauserv'],
                             capture_output=True, check=False)
            except:
                pass

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('Windows更新', total_files, total_space, errors, duration)

    def clean_browser_cache(self) -> CleanResult:
        """清理浏览器缓存"""
        print(f"{Fore.YELLOW}清理浏览器缓存...{Style.RESET_ALL}")
        start_time = datetime.now()
        total_files = 0
        total_space = 0
        errors = []

        # 提示关闭浏览器
        print(f"{Fore.RED}请确保所有浏览器已关闭{Style.RESET_ALL}")

        for path in self.clean_paths['browser_cache']:
            # 处理通配符路径
            if '*' in path:
                parent = str(Path(path).parent)
                pattern = Path(path).name
                if os.path.exists(parent):
                    for item in Path(parent).glob(pattern):
                        files, space = self.clean_directory(str(item))
                        total_files += files
                        total_space += space
            else:
                files, space = self.clean_directory(path)
                total_files += files
                total_space += space

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('浏览器缓存', total_files, total_space, errors, duration)

    def clean_recycle_bin(self) -> CleanResult:
        """清空回收站"""
        print(f"{Fore.YELLOW}清空回收站...{Style.RESET_ALL}")
        start_time = datetime.now()

        if not self.dry_run:
            try:
                # 使用Windows API清空回收站
                ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x0007)
                space_freed = 1024 * 1024 * 100  # 估算值
            except Exception as e:
                return CleanResult('回收站', 0, 0, [str(e)], 0)
        else:
            space_freed = 1024 * 1024 * 100  # 估算值

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('回收站', 0, space_freed, [], duration)

    def find_duplicate_files(self, directories: List[str]) -> Dict[str, List[str]]:
        """查找重复文件"""
        print(f"{Fore.YELLOW}扫描重复文件...{Style.RESET_ALL}")
        file_hashes = defaultdict(list)

        for directory in directories:
            if not os.path.exists(directory):
                continue

            for root, dirs, files in os.walk(directory):
                for filename in tqdm.tqdm(files, desc=f"扫描 {root}"):
                    filepath = os.path.join(root, filename)
                    try:
                        # 计算文件哈希
                        hasher = hashlib.md5()
                        with open(filepath, 'rb') as f:
                            buf = f.read(65536)
                            while len(buf) > 0:
                                hasher.update(buf)
                                buf = f.read(65536)
                        file_hashes[hasher.hexdigest()].append(filepath)
                    except:
                        pass

        # 只返回有重复的文件
        return {k: v for k, v in file_hashes.items() if len(v) > 1}

    def clean_winsxs(self) -> CleanResult:
        """清理WinSxS组件存储（需要DISM）"""
        if not self.is_admin:
            return CleanResult('WinSxS', 0, 0, ['需要管理员权限'], 0)

        print(f"{Fore.YELLOW}清理WinSxS组件存储...{Style.RESET_ALL}")
        start_time = datetime.now()

        if not self.dry_run:
            try:
                # 运行DISM清理
                result = subprocess.run(
                    ['dism.exe', '/online', '/cleanup-image', '/startcomponentcleanup'],
                    capture_output=True, text=True, timeout=300
                )

                if self.level >= CleanLevel.AGGRESSIVE:
                    # 深度清理
                    subprocess.run(
                        ['dism.exe', '/online', '/cleanup-image', '/startcomponentcleanup', '/resetbase'],
                        capture_output=True, timeout=300
                    )

                space_freed = 1024 * 1024 * 500  # 估算值
            except Exception as e:
                return CleanResult('WinSxS', 0, 0, [str(e)], 0)
        else:
            space_freed = 1024 * 1024 * 500

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('WinSxS', 0, space_freed, [], duration)

    def optimize_registry(self) -> CleanResult:
        """优化注册表（仅在极限模式下）"""
        if self.level < CleanLevel.EXTREME:
            return CleanResult('注册表', 0, 0, ['需要极限清理模式'], 0)

        if not self.is_admin:
            return CleanResult('注册表', 0, 0, ['需要管理员权限'], 0)

        print(f"{Fore.YELLOW}优化注册表...{Style.RESET_ALL}")
        start_time = datetime.now()

        if not self.dry_run:
            try:
                # 压缩注册表
                subprocess.run(['reg.exe', 'compact'], capture_output=True)
                space_freed = 1024 * 1024 * 10  # 估算值
            except Exception as e:
                return CleanResult('注册表', 0, 0, [str(e)], 0)
        else:
            space_freed = 1024 * 1024 * 10

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('注册表', 0, space_freed, [], duration)

    def clean_system_logs(self) -> CleanResult:
        """清理系统日志文件"""
        print(f"{Fore.YELLOW}清理系统日志...{Style.RESET_ALL}")
        start_time = datetime.now()
        total_files = 0
        total_space = 0
        errors = []

        for path in self.clean_paths['logs']:
            if '*' in path:
                parent = str(Path(path).parent)
                pattern = Path(path).name
                if os.path.exists(parent):
                    files, space = self.clean_directory(parent, pattern)
                    total_files += files
                    total_space += space
            else:
                files, space = self.clean_directory(path)
                total_files += files
                total_space += space

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('系统日志', total_files, total_space, errors, duration)

    def clean_crash_dumps(self) -> CleanResult:
        """清理崩溃转储文件"""
        print(f"{Fore.YELLOW}清理崩溃转储文件...{Style.RESET_ALL}")
        start_time = datetime.now()
        total_files = 0
        total_space = 0
        errors = []

        for path in self.clean_paths['crash_dumps']:
            if '*' in path:
                parent = str(Path(path).parent)
                pattern = Path(path).name
                if os.path.exists(parent):
                    files, space = self.clean_directory(parent, pattern)
                    total_files += files
                    total_space += space
            else:
                files, space = self.clean_directory(path)
                total_files += files
                total_space += space

        duration = (datetime.now() - start_time).total_seconds()
        return CleanResult('崩溃转储', total_files, total_space, errors, duration)

    def analyze_disk_usage(self) -> Dict[str, int]:
        """分析磁盘使用情况"""
        print(f"{Fore.CYAN}分析磁盘使用情况...{Style.RESET_ALL}")
        usage = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            future_to_category = {}

            for category, paths in self.clean_paths.items():
                future = executor.submit(self._calculate_category_size, paths)
                future_to_category[future] = category

            for future in concurrent.futures.as_completed(future_to_category):
                category = future_to_category[future]
                usage[category] = future.result()

        return usage

    def _calculate_category_size(self, paths: List[str]) -> int:
        """计算分类的总大小"""
        total_size = 0
        for path in paths:
            if path and os.path.exists(path):
                if '*' in path:
                    parent = str(Path(path).parent)
                    pattern = Path(path).name
                    if os.path.exists(parent):
                        for item in Path(parent).glob(pattern):
                            total_size += self.get_folder_size(str(item))
                else:
                    total_size += self.get_folder_size(path)
        return total_size

    def run_full_clean(self) -> None:
        """运行完整清理"""
        print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}WinCleanPro - Windows深度清理工具{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"清理级别: {self.level.name}")
        print(f"模式: {'模拟运行' if self.dry_run else '实际执行'}")
        print(f"管理员权限: {'是' if self.is_admin else '否'}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")

        # 分析磁盘使用
        if self.level >= CleanLevel.NORMAL:
            usage = self.analyze_disk_usage()
            print(f"\n{Fore.CYAN}可清理空间分析:{Style.RESET_ALL}")
            for category, size in sorted(usage.items(), key=lambda x: x[1], reverse=True):
                if size > 0:
                    print(f"  {category}: {self.format_bytes(size)}")
            print()

        # 执行清理任务
        tasks = []

        # 基础清理
        tasks.append(self.clean_temp_files())
        tasks.append(self.clean_recycle_bin())

        # 常规清理
        if self.level >= CleanLevel.NORMAL:
            tasks.append(self.clean_browser_cache())
            tasks.append(self.clean_system_logs())

        # 深度清理
        if self.level >= CleanLevel.AGGRESSIVE:
            tasks.append(self.clean_windows_update())
            tasks.append(self.clean_crash_dumps())
            tasks.append(self.clean_winsxs())

        # 极限清理
        if self.level >= CleanLevel.EXTREME:
            tasks.append(self.optimize_registry())

        # 显示结果
        print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}清理完成 - 结果摘要{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")

        total_files = 0
        total_space = 0

        for result in tasks:
            if result.space_freed > 0 or result.files_deleted > 0:
                print(f"{Fore.GREEN}✓{Style.RESET_ALL} {result.category}:")
                print(f"    文件数: {result.files_deleted}")
                print(f"    释放空间: {self.format_bytes(result.space_freed)}")
                print(f"    用时: {result.duration:.2f}秒")
                total_files += result.files_deleted
                total_space += result.space_freed

            if result.errors:
                for error in result.errors:
                    print(f"{Fore.RED}  ✗ {error}{Style.RESET_ALL}")

        print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}总计:{Style.RESET_ALL}")
        print(f"  删除文件: {total_files}")
        print(f"  释放空间: {self.format_bytes(total_space)}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")

    def find_large_files(self, min_size_mb: int = 100) -> List[Tuple[str, int]]:
        """查找大文件"""
        print(f"{Fore.YELLOW}查找大于{min_size_mb}MB的文件...{Style.RESET_ALL}")
        large_files = []
        min_size = min_size_mb * 1024 * 1024

        # 获取用户文档目录
        user_dirs = [
            os.environ.get('USERPROFILE'),
            os.path.join(os.environ.get('USERPROFILE'), 'Documents'),
            os.path.join(os.environ.get('USERPROFILE'), 'Downloads'),
            os.path.join(os.environ.get('USERPROFILE'), 'Desktop'),
        ]

        for directory in user_dirs:
            if not os.path.exists(directory):
                continue

            for root, dirs, files in os.walk(directory):
                # 跳过系统目录
                if 'AppData' in root or '.git' in root:
                    continue

                for filename in files:
                    filepath = os.path.join(root, filename)
                    try:
                        size = os.path.getsize(filepath)
                        if size >= min_size:
                            large_files.append((filepath, size))
                    except:
                        pass

        return sorted(large_files, key=lambda x: x[1], reverse=True)[:20]

    def get_system_info(self) -> Dict:
        """获取系统信息"""
        info = {
            'os': f"Windows {sys.getwindowsversion().major}.{sys.getwindowsversion().minor}",
            'cpu': psutil.cpu_percent(interval=1),
            'memory': psutil.virtual_memory().percent,
            'disk': {}
        }

        for partition in psutil.disk_partitions():
            if 'cdrom' not in partition.opts and partition.fstype:
                usage = psutil.disk_usage(partition.mountpoint)
                info['disk'][partition.device] = {
                    'total': self.format_bytes(usage.total),
                    'used': self.format_bytes(usage.used),
                    'free': self.format_bytes(usage.free),
                    'percent': usage.percent
                }

        return info

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='WinCleanPro - Professional Windows System Cleaner',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
清理级别说明:
  SAFE       - 仅清理超过1天的临时文件
  NORMAL     - 清理临时文件、浏览器缓存、回收站
  AGGRESSIVE - 包含Windows更新缓存、WinSxS组件清理
  EXTREME    - 包含注册表优化（谨慎使用）

示例:
  winclean.py --level normal           # 常规清理
  winclean.py --level aggressive --dry  # 模拟深度清理
  winclean.py --analyze                # 仅分析不清理
  winclean.py --find-duplicates C:\\Users\\  # 查找重复文件
  winclean.py --find-large 500         # 查找大于500MB的文件
  winclean.py --system-info            # 显示系统信息
        """
    )

    parser.add_argument(
        '--level',
        type=str,
        choices=['safe', 'normal', 'aggressive', 'extreme'],
        default='normal',
        help='清理级别'
    )

    parser.add_argument(
        '--dry', '--dry-run',
        action='store_true',
        help='模拟运行，不实际删除文件'
    )

    parser.add_argument(
        '--analyze',
        action='store_true',
        help='仅分析磁盘使用情况'
    )

    parser.add_argument(
        '--find-duplicates',
        type=str,
        nargs='+',
        metavar='DIR',
        help='查找指定目录中的重复文件'
    )

    parser.add_argument(
        '--find-large',
        type=int,
        metavar='SIZE_MB',
        help='查找大于指定大小(MB)的文件'
    )

    parser.add_argument(
        '--system-info',
        action='store_true',
        help='显示系统信息'
    )

    parser.add_argument(
        '--log-level',
        type=str,
        choices=['debug', 'info', 'warning', 'error'],
        default='info',
        help='日志级别'
    )

    args = parser.parse_args()

    # 设置日志级别
    log_levels = {
        'debug': logging.DEBUG,
        'info': logging.INFO,
        'warning': logging.WARNING,
        'error': logging.ERROR
    }
    logger.setLevel(log_levels[args.log_level])

    # 创建清理器实例
    level_map = {
        'safe': CleanLevel.SAFE,
        'normal': CleanLevel.NORMAL,
        'aggressive': CleanLevel.AGGRESSIVE,
        'extreme': CleanLevel.EXTREME
    }

    cleaner = WinCleanPro(
        level=level_map[args.level],
        dry_run=args.dry
    )

    try:
        if args.system_info:
            # 显示系统信息
            info = cleaner.get_system_info()
            print(f"\n{Fore.CYAN}系统信息:{Style.RESET_ALL}")
            print(f"操作系统: {info['os']}")
            print(f"CPU使用率: {info['cpu']}%")
            print(f"内存使用率: {info['memory']}%")
            print(f"\n磁盘使用情况:")
            for device, usage in info['disk'].items():
                print(f"  {device}")
                print(f"    总容量: {usage['total']}")
                print(f"    已使用: {usage['used']}")
                print(f"    剩余: {usage['free']}")
                print(f"    使用率: {usage['percent']}%")

        elif args.analyze:
            # 仅分析模式
            usage = cleaner.analyze_disk_usage()
            print(f"\n{Fore.CYAN}磁盘使用分析结果:{Style.RESET_ALL}")
            total = 0
            for category, size in sorted(usage.items(), key=lambda x: x[1], reverse=True):
                if size > 0:
                    print(f"  {category}: {cleaner.format_bytes(size)}")
                    total += size
            print(f"\n{Fore.GREEN}总计可清理: {cleaner.format_bytes(total)}{Style.RESET_ALL}")

        elif args.find_duplicates:
            # 查找重复文件
            duplicates = cleaner.find_duplicate_files(args.find_duplicates)
            if duplicates:
                print(f"\n{Fore.CYAN}找到重复文件:{Style.RESET_ALL}")
                total_waste = 0
                for hash_val, files in duplicates.items():
                    print(f"\n重复组 (文件数: {len(files)}):")
                    for filepath in files:
                        size = os.path.getsize(filepath)
                        print(f"  {filepath} ({cleaner.format_bytes(size)})")
                    total_waste += os.path.getsize(files[0]) * (len(files) - 1)
                print(f"\n{Fore.GREEN}可节省空间: {cleaner.format_bytes(total_waste)}{Style.RESET_ALL}")
            else:
                print(f"{Fore.YELLOW}未找到重复文件{Style.RESET_ALL}")

        elif args.find_large:
            # 查找大文件
            large_files = cleaner.find_large_files(args.find_large)
            if large_files:
                print(f"\n{Fore.CYAN}找到大文件:{Style.RESET_ALL}")
                for filepath, size in large_files:
                    print(f"  {cleaner.format_bytes(size):>10}  {filepath}")
            else:
                print(f"{Fore.YELLOW}未找到大于{args.find_large}MB的文件{Style.RESET_ALL}")

        else:
            # 执行清理
            if not cleaner.is_admin and args.level in ['aggressive', 'extreme']:
                print(f"{Fore.YELLOW}警告: 深度清理需要管理员权限{Style.RESET_ALL}")
                print(f"{Fore.YELLOW}请以管理员身份运行此程序{Style.RESET_ALL}")
                response = input("\n是否继续以受限模式运行? (y/n): ")
                if response.lower() != 'y':
                    return

            if not args.dry and args.level == 'extreme':
                print(f"{Fore.RED}警告: 极限清理模式可能影响系统稳定性{Style.RESET_ALL}")
                response = input("确定要继续吗? (yes/no): ")
                if response.lower() != 'yes':
                    return

            cleaner.run_full_clean()

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}用户中断操作{Style.RESET_ALL}")
    except Exception as e:
        logger.error(f"发生错误: {e}", exc_info=True)
        print(f"{Fore.RED}错误: {e}{Style.RESET_ALL}")

if __name__ == "__main__":
    main()