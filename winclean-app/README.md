# WinClean - Minimalist System Cleaner

A beautiful, minimalist Windows system cleaning application built with Tauri and React, featuring iOS-style glassmorphism design.

![WinClean Screenshot](screenshot.png)

## 🎨 Design Philosophy

- **Minimalist Interface**: Clean, uncluttered design focused on functionality
- **iOS Glassmorphism**: Beautiful frosted glass effect with subtle transparency
- **Single Color Scheme**: Purple gradient (#667eea → #764ba2) for consistency
- **Smooth Animations**: Framer Motion powered transitions

## ✨ Features

### Core Functionality
- **System Analysis**: Real-time disk and memory usage monitoring
- **Multi-Level Cleaning**:
  - Safe: Only removes files older than 1 day
  - Normal: Standard cleaning including browser cache
  - Deep: Aggressive cleaning with system logs and prefetch

### Cleaning Categories
- Temporary Files
- Browser Cache (Chrome, Edge)
- System Logs
- Thumbnail Cache
- Prefetch Files
- Recycle Bin

### User Experience
- One-click analysis and cleaning
- Real-time progress indication
- Detailed cleaning results
- Transparent operation logs

## 🚀 Getting Started

### Prerequisites
- Node.js 16+ and npm/yarn
- Rust 1.70+
- Windows 10/11

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/winclean.git
cd winclean/winclean-app
```

2. Install dependencies:
```bash
npm install
```

3. Run in development mode:
```bash
npm run tauri dev
```

### Building for Production

```bash
# Build the application
npm run tauri build

# The installer will be in src-tauri/target/release/bundle/
```

## 🏗️ Project Structure

```
winclean-app/
├── src/                    # React frontend
│   ├── App.tsx            # Main component with glassmorphism UI
│   ├── App.css            # Styling with glass effects
│   └── main.tsx           # Entry point
├── src-tauri/             # Rust backend
│   ├── src/
│   │   └── main.rs        # Cleaning logic and Tauri commands
│   ├── Cargo.toml         # Rust dependencies
│   └── tauri.conf.json    # Tauri configuration
└── package.json           # Node dependencies
```

## 🎯 Technical Stack

### Frontend
- **React 18** with TypeScript
- **Framer Motion** for animations
- **CSS3** with backdrop-filter for glassmorphism
- **Tauri API** for system integration

### Backend
- **Rust** for performance and safety
- **Tauri** for minimal bundle size
- **Windows APIs** for system operations
- **Async/Await** for non-blocking operations

## 🎨 Design Features

### Glassmorphism Effects
```css
.glass-container {
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
}
```

### Color Palette
- Primary Gradient: `#667eea` → `#764ba2`
- Glass White: `rgba(255, 255, 255, 0.1-0.9)`
- Text: Pure white with opacity variations

### Typography
- Font: System font stack (San Francisco on macOS, Segoe UI on Windows)
- Weights: 400 (regular), 500 (medium), 600 (semibold)
- Sizes: 11px-36px with careful hierarchy

## 📦 Distribution

### Windows Store
The app can be packaged for Microsoft Store distribution:
```bash
npm run tauri build -- --target x86_64-pc-windows-msvc
```

### Direct Download
Standalone installer available in releases section.

## 🔒 Security

- No network requests or data collection
- All operations performed locally
- Requires user confirmation for system changes
- Safe mode prevents accidental deletion of recent files

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

### Development Setup
1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📝 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- Tauri team for the amazing framework
- React community for the ecosystem
- Design inspired by iOS and macOS aesthetics

## 📸 Screenshots

### Main Interface
- Clean glassmorphic design
- System info cards
- Level selector
- Action buttons

### Cleaning Process
- Real-time progress bar
- Animated results display
- Category breakdown
- Total space freed

## 🚦 Roadmap

- [ ] Scheduling automatic cleanups
- [ ] Custom cleaning rules
- [ ] Dark/Light theme toggle
- [ ] Multi-language support
- [ ] Export cleaning reports
- [ ] System optimization features

## ⚡ Performance

- **Bundle Size**: ~10MB installer
- **Memory Usage**: <50MB running
- **Startup Time**: <1 second
- **Cleaning Speed**: Optimized with parallel processing

---

Built with ❤️ for Windows users who appreciate minimal, beautiful design.