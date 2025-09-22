# Building WinClean App

## Prerequisites

1. **Node.js & npm**
   - Download from: https://nodejs.org/
   - Version 16+ recommended

2. **Rust**
   - Download from: https://www.rust-lang.org/tools/install
   - Run: `rustup default stable`

3. **Windows Build Tools**
   - Install Visual Studio 2022 Build Tools
   - Or run in admin PowerShell:
   ```powershell
   npm install --global windows-build-tools
   ```

## Setup Instructions

### 1. Install Dependencies

```bash
cd winclean-app

# Install Node dependencies
npm install

# The Tauri CLI should be installed with npm
```

### 2. Development Mode

```bash
# Run the app in development mode
npm run tauri dev
```

### 3. Build for Production

```bash
# Build the app
npm run tauri build

# The installer will be in:
# src-tauri/target/release/bundle/
```

## Troubleshooting

### Icon Issues
If you get icon-related errors:
```bash
python create_icons.py
```

### Rust Compilation Errors
```bash
# Update Rust
rustup update

# Clean and rebuild
cd src-tauri
cargo clean
cargo build --release
```

### Node Issues
```bash
# Clear npm cache
npm cache clean --force

# Reinstall dependencies
rm -rf node_modules package-lock.json
npm install
```

## Architecture

The app consists of:
- **Frontend**: React + TypeScript (Vite)
- **Backend**: Rust (Tauri)
- **Styling**: Pure CSS with glassmorphism

## Build Output

After successful build:
- **Windows**: `.msi` installer in `src-tauri/target/release/bundle/msi/`
- **Executable**: `.exe` in `src-tauri/target/release/`

## Development Tips

1. **Hot Reload**: Frontend changes auto-reload in dev mode
2. **Rust Changes**: Require restart of `npm run tauri dev`
3. **Console Logs**: Check browser DevTools (Right-click → Inspect)
4. **Rust Logs**: Check terminal output

## Production Build Optimization

The release build is optimized with:
- Code splitting
- Tree shaking
- Minification
- LTO (Link Time Optimization)
- Single binary output

## Distribution

For distribution:
1. Sign the executable (optional but recommended)
2. Create installer using the MSI file
3. Test on clean Windows installation
4. Upload to GitHub Releases or your distribution platform