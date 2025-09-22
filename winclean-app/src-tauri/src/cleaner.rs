use std::path::{Path, PathBuf};
use std::fs;
use walkdir::WalkDir;
use serde::{Serialize, Deserialize};
use std::collections::HashMap;
use std::time::{SystemTime, Duration};
use std::io;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScanResult {
    pub category: String,
    pub size: u64,
    pub file_count: usize,
    pub description: String,
    pub paths: Vec<PathBuf>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct CleanResult {
    pub category: String,
    pub files_deleted: usize,
    pub space_freed: u64,
    pub success: bool,
    pub errors: Vec<String>,
}

pub struct SystemCleaner {
    scan_results: HashMap<String, ScanResult>,
}

impl SystemCleaner {
    pub fn new() -> Self {
        Self {
            scan_results: HashMap::new(),
        }
    }

    pub fn scan_system(&mut self, level: &str) -> Vec<ScanResult> {
        self.scan_results.clear();

        // Windows Temp Files
        self.scan_temp_files();

        // Browser Caches
        self.scan_browser_cache();

        // Windows Update Cache
        if level == "normal" || level == "aggressive" {
            self.scan_windows_update();
        }

        // Thumbnail Cache
        self.scan_thumbnail_cache();

        // System Logs
        if level == "normal" || level == "aggressive" {
            self.scan_system_logs();
        }

        // Recycle Bin
        self.scan_recycle_bin();

        // Prefetch Files
        if level == "aggressive" {
            self.scan_prefetch();
        }

        // Memory Dumps
        if level == "aggressive" {
            self.scan_memory_dumps();
        }

        // Windows Error Reports
        if level == "normal" || level == "aggressive" {
            self.scan_error_reports();
        }

        // Old Windows Installation
        if level == "aggressive" {
            self.scan_windows_old();
        }

        self.scan_results.values().cloned().collect::<Vec<_>>()
    }

    fn scan_temp_files(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        // User temp directory
        if let Ok(temp_dir) = std::env::var("TEMP") {
            let (size, count, found_paths) = self.scan_directory(&temp_dir);
            total_size += size;
            file_count += count;
            paths.extend(found_paths);
        }

        // Windows temp directory
        let windows_temp = "C:\\Windows\\Temp";
        if Path::new(windows_temp).exists() {
            let (size, count, found_paths) = self.scan_directory(windows_temp);
            total_size += size;
            file_count += count;
            paths.extend(found_paths);
        }

        self.scan_results.insert(
            "temp_files".to_string(),
            ScanResult {
                category: "临时文件".to_string(),
                size: total_size,
                file_count,
                description: "系统和用户临时文件".to_string(),
                paths,
            },
        );
    }

    fn scan_browser_cache(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        // Skip browser cache scan if browsers are running
        if self.is_browser_running(&PathBuf::new()) {
            self.scan_results.insert(
                "browser_cache".to_string(),
                ScanResult {
                    category: "浏览器缓存".to_string(),
                    size: 0,
                    file_count: 0,
                    description: "请先关闭浏览器再进行扫描".to_string(),
                    paths: Vec::new(),
                },
            );
            return;
        }

        if let Some(local_app_data) = dirs::data_local_dir() {
            // Chrome cache
            let chrome_cache = local_app_data.join("Google").join("Chrome").join("User Data").join("Default").join("Cache");
            if chrome_cache.exists() {
                let (size, count, found_paths) = self.scan_directory(chrome_cache.to_str().unwrap());
                total_size += size;
                file_count += count;
                paths.extend(found_paths);
            }

            // Edge cache
            let edge_cache = local_app_data.join("Microsoft").join("Edge").join("User Data").join("Default").join("Cache");
            if edge_cache.exists() {
                let (size, count, found_paths) = self.scan_directory(edge_cache.to_str().unwrap());
                total_size += size;
                file_count += count;
                paths.extend(found_paths);
            }

            // Firefox cache
            let firefox_cache = local_app_data.join("Mozilla").join("Firefox").join("Profiles");
            if firefox_cache.exists() {
                for entry in WalkDir::new(&firefox_cache).max_depth(2) {
                    if let Ok(entry) = entry {
                        if entry.file_name() == "cache2" {
                            let (size, count, found_paths) = self.scan_directory(entry.path().to_str().unwrap());
                            total_size += size;
                            file_count += count;
                            paths.extend(found_paths);
                        }
                    }
                }
            }
        }

        self.scan_results.insert(
            "browser_cache".to_string(),
            ScanResult {
                category: "浏览器缓存".to_string(),
                size: total_size,
                file_count,
                description: "Chrome、Edge、Firefox 缓存".to_string(),
                paths,
            },
        );
    }

    fn scan_windows_update(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        let update_cache = "C:\\Windows\\SoftwareDistribution\\Download";
        if Path::new(update_cache).exists() {
            let (size, count, found_paths) = self.scan_directory(update_cache);
            total_size += size;
            file_count += count;
            paths.extend(found_paths);
        }

        self.scan_results.insert(
            "windows_update".to_string(),
            ScanResult {
                category: "Windows 更新".to_string(),
                size: total_size,
                file_count,
                description: "更新下载缓存".to_string(),
                paths,
            },
        );
    }

    fn scan_thumbnail_cache(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        if let Some(local_app_data) = dirs::data_local_dir() {
            let thumbnail_cache = local_app_data.join("Microsoft").join("Windows").join("Explorer");
            if thumbnail_cache.exists() {
                if let Ok(entries) = fs::read_dir(&thumbnail_cache) {
                    for entry in entries {
                        if let Ok(entry) = entry {
                            let file_name = entry.file_name().to_string_lossy().to_string();
                            if file_name.starts_with("thumbcache") || file_name.starts_with("iconcache") {
                                if let Ok(metadata) = entry.metadata() {
                                    total_size += metadata.len();
                                    file_count += 1;
                                    paths.push(entry.path());
                                }
                            }
                        }
                    }
                }
            }
        }

        self.scan_results.insert(
            "thumbnail_cache".to_string(),
            ScanResult {
                category: "缩略图缓存".to_string(),
                size: total_size,
                file_count,
                description: "图片缩略图".to_string(),
                paths,
            },
        );
    }

    fn scan_system_logs(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        let log_dirs = vec![
            "C:\\Windows\\Logs",
            "C:\\Windows\\System32\\LogFiles",
            "C:\\Windows\\Panther",
        ];

        for log_dir in log_dirs {
            if Path::new(log_dir).exists() {
                let (size, count, found_paths) = self.scan_directory(log_dir);
                total_size += size;
                file_count += count;
                paths.extend(found_paths);
            }
        }

        self.scan_results.insert(
            "system_logs".to_string(),
            ScanResult {
                category: "系统日志".to_string(),
                size: total_size,
                file_count,
                description: "事件和错误日志".to_string(),
                paths,
            },
        );
    }

    fn scan_recycle_bin(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        // Scan all drive recycle bins
        for drive in ['C', 'D', 'E', 'F', 'G'] {
            let recycle_path = format!("{}:\\$Recycle.Bin", drive);
            if Path::new(&recycle_path).exists() {
                let (size, count, found_paths) = self.scan_directory(&recycle_path);
                total_size += size;
                file_count += count;
                paths.extend(found_paths);
            }
        }

        self.scan_results.insert(
            "recycle_bin".to_string(),
            ScanResult {
                category: "回收站".to_string(),
                size: total_size,
                file_count,
                description: "已删除的文件".to_string(),
                paths,
            },
        );
    }

    fn scan_prefetch(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        let prefetch_dir = "C:\\Windows\\Prefetch";
        if Path::new(prefetch_dir).exists() {
            let (size, count, found_paths) = self.scan_directory(prefetch_dir);
            total_size += size;
            file_count += count;
            paths.extend(found_paths);
        }

        self.scan_results.insert(
            "prefetch".to_string(),
            ScanResult {
                category: "预读取文件".to_string(),
                size: total_size,
                file_count,
                description: "应用程序启动优化".to_string(),
                paths,
            },
        );
    }

    fn scan_memory_dumps(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        let dump_locations = vec![
            "C:\\Windows\\Minidump",
            "C:\\Windows\\MEMORY.DMP",
            "C:\\Windows\\Minidump.dmp",
        ];

        for location in dump_locations {
            let path = Path::new(location);
            if path.exists() {
                if path.is_file() {
                    if let Ok(metadata) = path.metadata() {
                        total_size += metadata.len();
                        file_count += 1;
                        paths.push(path.to_path_buf());
                    }
                } else {
                    let (size, count, found_paths) = self.scan_directory(location);
                    total_size += size;
                    file_count += count;
                    paths.extend(found_paths);
                }
            }
        }

        self.scan_results.insert(
            "memory_dumps".to_string(),
            ScanResult {
                category: "内存转储".to_string(),
                size: total_size,
                file_count,
                description: "系统崩溃转储".to_string(),
                paths,
            },
        );
    }

    fn scan_error_reports(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        if let Some(local_app_data) = dirs::data_local_dir() {
            let error_reports = vec![
                local_app_data.join("Microsoft").join("Windows").join("WER"),
                local_app_data.join("CrashDumps"),
            ];

            for report_dir in error_reports {
                if report_dir.exists() {
                    let (size, count, found_paths) = self.scan_directory(report_dir.to_str().unwrap());
                    total_size += size;
                    file_count += count;
                    paths.extend(found_paths);
                }
            }
        }

        self.scan_results.insert(
            "error_reports".to_string(),
            ScanResult {
                category: "Windows 错误报告".to_string(),
                size: total_size,
                file_count,
                description: "错误报告文件".to_string(),
                paths,
            },
        );
    }

    fn scan_windows_old(&mut self) {
        let mut paths = Vec::new();
        let mut total_size = 0u64;
        let mut file_count = 0;

        let windows_old = "C:\\Windows.old";
        if Path::new(windows_old).exists() {
            let (size, count, found_paths) = self.scan_directory(windows_old);
            total_size += size;
            file_count += count;
            paths.extend(found_paths);
        }

        self.scan_results.insert(
            "windows_old".to_string(),
            ScanResult {
                category: "旧版 Windows".to_string(),
                size: total_size,
                file_count,
                description: "Windows.old 文件夹".to_string(),
                paths,
            },
        );
    }

    fn scan_directory(&self, path: &str) -> (u64, usize, Vec<PathBuf>) {
        let mut total_size = 0u64;
        let mut file_count = 0;
        let mut paths = Vec::new();

        for entry in WalkDir::new(path)
            .follow_links(false)
            .into_iter()
            .filter_map(|e| e.ok())
        {
            if entry.file_type().is_file() {
                if let Ok(metadata) = entry.metadata() {
                    total_size += metadata.len();
                    file_count += 1;
                    paths.push(entry.path().to_path_buf());
                }
            }
        }

        (total_size, file_count, paths)
    }

    pub fn clean_category(&self, category: &str) -> CleanResult {
        let mut files_deleted = 0;
        let mut space_freed = 0u64;
        let mut errors = Vec::new();

        if let Some(scan_result) = self.scan_results.get(category) {
            for path in &scan_result.paths {
                if path.exists() {
                    // Special handling for browser cache and temp files
                    let should_skip = match category {
                        "browser_cache" => self.is_browser_running(path),
                        "temp_files" => self.is_file_recently_modified(path, 1),
                        _ => false,
                    };

                    if should_skip {
                        continue;
                    }

                    if let Ok(metadata) = path.metadata() {
                        let file_size = metadata.len();

                        // Make multiple attempts to delete with delay
                        for attempt in 0..3 {
                            if attempt > 0 {
                                std::thread::sleep(Duration::from_millis(100));
                            }

                            let delete_result = self.safe_delete(path);

                            match delete_result {
                                Ok(_) => {
                                    files_deleted += 1;
                                    space_freed += file_size;
                                    break;
                                }
                                Err(e) if attempt == 2 => {
                                    // Only log error on final attempt
                                    if !self.is_permission_error(&e) {
                                        errors.push(format!("{}: {}", path.display(), e));
                                    }
                                }
                                _ => continue,
                            }
                        }
                    }
                }
            }
        }

        let success = if let Some(scan_result) = self.scan_results.get(category) {
            // Success if we deleted at least half of the files or if there were no files to delete
            scan_result.paths.is_empty() || errors.len() < scan_result.paths.len() / 2
        } else {
            files_deleted > 0
        };

        CleanResult {
            category: category.to_string(),
            files_deleted,
            space_freed,
            success,
            errors,
        }
    }

    fn safe_delete(&self, path: &Path) -> io::Result<()> {
        // First try to remove read-only attribute on Windows
        #[cfg(windows)]
        {
            if let Ok(metadata) = path.metadata() {
                let mut perms = metadata.permissions();
                if perms.readonly() {
                    perms.set_readonly(false);
                    let _ = fs::set_permissions(path, perms);
                }
            }
        }

        if path.is_file() {
            fs::remove_file(path)
        } else {
            // For directories, try to remove contents first
            if path.is_dir() {
                for entry in fs::read_dir(path)? {
                    if let Ok(entry) = entry {
                        let entry_path = entry.path();
                        let _ = self.safe_delete(&entry_path);
                    }
                }
            }
            fs::remove_dir_all(path)
        }
    }

    fn is_file_recently_modified(&self, path: &Path, hours: u64) -> bool {
        if let Ok(metadata) = path.metadata() {
            if let Ok(modified) = metadata.modified() {
                if let Ok(elapsed) = SystemTime::now().duration_since(modified) {
                    return elapsed < Duration::from_secs(hours * 3600);
                }
            }
        }
        false
    }

    fn is_browser_running(&self, _path: &Path) -> bool {
        // Check if common browsers are running
        #[cfg(windows)]
        {
            use sysinfo::{SystemExt, ProcessExt};
            let mut sys = sysinfo::System::new_all();
            sys.refresh_processes();

            for process in sys.processes().values() {
                let name = process.name().to_lowercase();
                if name.contains("chrome") || name.contains("firefox") || name.contains("msedge") {
                    return true;
                }
            }
        }
        false
    }

    fn is_permission_error(&self, error: &io::Error) -> bool {
        match error.kind() {
            io::ErrorKind::PermissionDenied => true,
            _ => error.to_string().contains("Access is denied") ||
                 error.to_string().contains("cannot access")
        }
    }
}