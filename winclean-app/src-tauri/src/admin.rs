use std::env;
use std::process::Command;

#[cfg(windows)]
use windows::Win32::Foundation::HANDLE;
#[cfg(windows)]
use windows::Win32::System::Threading::{GetCurrentProcess, OpenProcessToken};
#[cfg(windows)]
use windows::Win32::Security::{GetTokenInformation, TokenElevation, TOKEN_ELEVATION, TOKEN_QUERY};

#[cfg(windows)]
pub fn is_elevated() -> bool {
    unsafe {
        let process = GetCurrentProcess();
        let mut token_handle = HANDLE::default();

        if OpenProcessToken(process, TOKEN_QUERY, &mut token_handle).is_err() {
            return false;
        }

        let mut elevation = TOKEN_ELEVATION { TokenIsElevated: 0 };
        let mut size = std::mem::size_of::<TOKEN_ELEVATION>() as u32;

        if GetTokenInformation(
            token_handle,
            TokenElevation,
            Some(&mut elevation as *mut _ as *mut _),
            size,
            &mut size,
        ).is_ok() {
            elevation.TokenIsElevated != 0
        } else {
            false
        }
    }
}

#[cfg(not(windows))]
pub fn is_elevated() -> bool {
    false
}

pub fn restart_elevated() -> Result<(), String> {
    #[cfg(windows)]
    {
        let exe = env::current_exe().map_err(|e| e.to_string())?;

        // Use Windows runas to restart with elevation
        let result = Command::new("powershell")
            .arg("-Command")
            .arg(format!("Start-Process '{}' -Verb RunAs", exe.display()))
            .spawn();

        match result {
            Ok(_) => {
                // Exit current process
                std::process::exit(0);
            }
            Err(e) => Err(format!("Failed to restart with elevation: {}", e))
        }
    }

    #[cfg(not(windows))]
    {
        Err("Elevation is only supported on Windows".to_string())
    }
}