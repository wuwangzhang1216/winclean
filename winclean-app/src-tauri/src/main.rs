#![cfg_attr(
    all(not(debug_assertions), target_os = "windows"),
    windows_subsystem = "windows"
)]

mod cleaner;
mod system_info;
mod admin;

use cleaner::{SystemCleaner, ScanResult, CleanResult};
use system_info::{get_system_info as get_sys_info, get_available_disks as get_disks, SystemInfo, DiskInfo};
use std::sync::Mutex;
use tauri::State;

struct CleanerState(Mutex<SystemCleaner>);

// Get system information
#[tauri::command]
async fn get_system_info() -> Result<SystemInfo, String> {
    Ok(get_sys_info())
}

// Get available disks
#[tauri::command]
async fn get_available_disks() -> Result<Vec<DiskInfo>, String> {
    Ok(get_disks())
}

// Analyze system for cleanable files
#[tauri::command]
async fn analyze_system(_state: State<'_, CleanerState>) -> Result<SystemInfo, String> {
    // Return current system info
    Ok(get_sys_info())
}

// Scan for cleanable files
#[tauri::command]
async fn scan_system(
    level: String,
    state: State<'_, CleanerState>,
) -> Result<Vec<ScanResult>, String> {
    let mut cleaner = state.0.lock().map_err(|e| e.to_string())?;
    let results = cleaner.scan_system(&level);
    Ok(results)
}

// Main cleaning function
#[tauri::command]
async fn clean_system(
    categories: Vec<String>,
    state: State<'_, CleanerState>,
) -> Result<Vec<CleanResult>, String> {
    let cleaner = state.0.lock().map_err(|e| e.to_string())?;
    let mut results = Vec::new();

    for category in categories {
        let result = cleaner.clean_category(&category);
        results.push(result);
    }

    Ok(results)
}

// Test admin access
#[tauri::command]
async fn test_admin_access(path: String) -> Result<bool, String> {
    use std::fs::File;
    use std::io::Write;

    // Try to create a test file in the specified path
    match File::create(&path) {
        Ok(mut file) => {
            let _ = file.write_all(b"test");
            let _ = std::fs::remove_file(&path);
            Ok(true)
        }
        Err(_) => Ok(false)
    }
}

// Check if running as admin
#[tauri::command]
async fn check_admin() -> Result<bool, String> {
    Ok(admin::is_elevated())
}

fn main() {
    // Check if running with admin privileges on Windows
    #[cfg(windows)]
    {
        if !admin::is_elevated() {
            // In development, show a warning but continue
            #[cfg(debug_assertions)]
            {
                println!("Warning: Running without administrator privileges.");
                println!("Some cleaning operations may fail.");
            }

            // In production, request elevation
            #[cfg(not(debug_assertions))]
            {
                if let Err(e) = admin::restart_elevated() {
                    eprintln!("Failed to request administrator privileges: {}", e);
                }
            }
        }
    }

    tauri::Builder::default()
        .manage(CleanerState(Mutex::new(SystemCleaner::new())))
        .invoke_handler(tauri::generate_handler![
            get_system_info,
            analyze_system,
            clean_system,
            scan_system,
            get_available_disks,
            test_admin_access,
            check_admin
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}