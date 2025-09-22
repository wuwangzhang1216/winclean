use serde::{Serialize, Deserialize};
use sysinfo::{System, SystemExt, DiskExt};
use std::path::Path;

#[derive(Debug, Serialize, Deserialize)]
pub struct SystemInfo {
    pub total_disk: u64,
    pub free_disk: u64,
    pub memory_usage: f32,
    pub cleanable_space: u64,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct DiskInfo {
    pub name: String,
    pub total: u64,
    pub free: u64,
    pub used: u64,
    pub mount_point: String,
}

pub fn get_system_info() -> SystemInfo {
    let mut sys = System::new_all();
    sys.refresh_all();

    // Get primary disk info (C: drive on Windows)
    let mut total_disk = 0;
    let mut free_disk = 0;

    for disk in sys.disks() {
        if disk.mount_point() == Path::new("C:\\") || disk.mount_point() == Path::new("/") {
            total_disk = disk.total_space();
            free_disk = disk.available_space();
            break;
        }
    }

    // Calculate memory usage
    let total_memory = sys.total_memory();
    let used_memory = sys.used_memory();
    let memory_usage = if total_memory > 0 {
        (used_memory as f32 / total_memory as f32) * 100.0
    } else {
        0.0
    };

    // Estimate cleanable space (this is a rough estimate)
    let cleanable_space = estimate_cleanable_space();

    SystemInfo {
        total_disk,
        free_disk,
        memory_usage,
        cleanable_space,
    }
}

pub fn get_available_disks() -> Vec<DiskInfo> {
    let mut sys = System::new_all();
    sys.refresh_disks_list();

    let mut disks = Vec::new();

    for disk in sys.disks() {
        let mount_point = disk.mount_point().to_string_lossy().to_string();
        let name = format!(
            "{} ({})",
            disk.name().to_string_lossy(),
            &mount_point
        );

        let total = disk.total_space();
        let free = disk.available_space();
        let used = total.saturating_sub(free);

        disks.push(DiskInfo {
            name,
            total,
            free,
            used,
            mount_point,
        });
    }

    disks
}

fn estimate_cleanable_space() -> u64 {
    let mut total = 0u64;

    // Check temp directories
    if let Ok(temp) = std::env::var("TEMP") {
        total += get_directory_size(&temp);
    }

    // Check Windows temp
    total += get_directory_size("C:\\Windows\\Temp");

    // Check browser caches (rough estimate)
    if let Some(local_data) = dirs::data_local_dir() {
        let chrome_cache = local_data.join("Google").join("Chrome").join("User Data").join("Default").join("Cache");
        if chrome_cache.exists() {
            total += get_directory_size(chrome_cache.to_str().unwrap());
        }

        let edge_cache = local_data.join("Microsoft").join("Edge").join("User Data").join("Default").join("Cache");
        if edge_cache.exists() {
            total += get_directory_size(edge_cache.to_str().unwrap());
        }
    }

    // Check Windows Update cache
    total += get_directory_size("C:\\Windows\\SoftwareDistribution\\Download");

    // Return estimated cleanable space
    total
}

fn get_directory_size(path: &str) -> u64 {
    let mut total_size = 0u64;

    if let Ok(entries) = std::fs::read_dir(path) {
        for entry in entries.flatten() {
            if let Ok(metadata) = entry.metadata() {
                if metadata.is_file() {
                    total_size += metadata.len();
                } else if metadata.is_dir() {
                    // Recursively get size of subdirectories (limited depth to avoid deep recursion)
                    if let Some(path_str) = entry.path().to_str() {
                        total_size += get_directory_size_limited(path_str, 2);
                    }
                }
            }
        }
    }

    total_size
}

fn get_directory_size_limited(path: &str, max_depth: u32) -> u64 {
    if max_depth == 0 {
        return 0;
    }

    let mut total_size = 0u64;

    if let Ok(entries) = std::fs::read_dir(path) {
        for entry in entries.flatten() {
            if let Ok(metadata) = entry.metadata() {
                if metadata.is_file() {
                    total_size += metadata.len();
                } else if metadata.is_dir() {
                    if let Some(path_str) = entry.path().to_str() {
                        total_size += get_directory_size_limited(path_str, max_depth - 1);
                    }
                }
            }
        }
    }

    total_size
}