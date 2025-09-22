# WinCleanPro - 专业Windows系统清理工具

![版本](https://img.shields.io/badge/版本-3.0.0-blue)
![Python](https://img.shields.io/badge/python-3.7%2B-green)
![许可](https://img.shields.io/badge/许可-MIT-orange)

一款功能强大的专业Windows系统清理工具，具备深度系统优化的高级功能。

## ✨ 核心特性

### 🎯 多级清理模式
- **SAFE（安全）** - 仅清理超过1天的临时文件
- **NORMAL（常规）** - 清理临时文件、浏览器缓存、回收站
- **AGGRESSIVE（深度）** - 包含Windows更新缓存、WinSxS组件清理
- **EXTREME（极限）** - 包含注册表优化（谨慎使用）

### 🔧 核心功能
- **临时文件深度清理** - 彻底清理所有临时目录
- **多浏览器缓存清理** - 支持Chrome、Edge、Firefox、Opera
- **Windows更新缓存清理** - 清理软件分发下载
- **WinSxS组件优化** - 使用DISM进行组件存储清理
- **系统日志清理** - 删除旧日志文件
- **崩溃转储清理** - 清理内存转储文件
- **注册表优化** - 压缩和优化注册表（极限模式）
- **回收站管理** - 自动清空回收站

### 📊 分析工具
- **磁盘使用情况分析** - 深度扫描空间使用情况
- **重复文件查找** - 基于MD5哈希的重复检测
- **大文件定位** - 查找指定大小以上的文件
- **系统信息显示** - 显示系统资源和磁盘使用情况

### 💡 技术亮点
- 使用`concurrent.futures`并发处理
- `tqdm`实时进度条显示
- `colorama`彩色输出
- `psutil`系统监控
- 完整的日志系统
- 安全的干运行模式
- 管理员权限自动检测

## 📦 安装

### 系统要求
- Windows 10/11
- Python 3.7或更高版本
- 管理员权限（深度清理需要）

### 安装依赖
```bash
pip install -r requirements.txt
```

或手动安装：
```bash
pip install psutil colorama tqdm
```

## 🚀 快速开始

### 基本用法
```bash
# 常规清理
python winclean.py --level normal

# 模拟运行（测试模式）
python winclean.py --level aggressive --dry

# 仅分析磁盘使用情况
python winclean.py --analyze

# 显示系统信息
python winclean.py --system-info
```

### 高级用法
```bash
# 查找重复文件
python winclean.py --find-duplicates C:\Users\YourName\Documents

# 查找大于500MB的文件
python winclean.py --find-large 500

# 极限清理（需要管理员权限）
python winclean.py --level extreme

# 自定义日志级别
python winclean.py --level normal --log-level debug
```

## 📖 使用示例

### 1. 首次使用
```bash
# 先分析了解可清理的内容
python winclean.py --analyze

# 使用干运行模式测试
python winclean.py --level normal --dry

# 执行实际清理
python winclean.py --level normal
```

### 2. 深度系统清理
```bash
# 以管理员身份运行
# 右键命令提示符 → 以管理员身份运行

# 深度清理
python winclean.py --level aggressive

# 带详细日志
python winclean.py --level aggressive --log-level debug
```

### 3. 维护任务
```bash
# 查找并删除重复文件
python winclean.py --find-duplicates C:\Users\YourName

# 定位大文件
python winclean.py --find-large 1000  # 大于1GB的文件

# 系统健康检查
python winclean.py --system-info
```

## 🛡️ 安全功能

### 保护机制
- **干运行模式** - 预览更改而不删除
- **多级确认** - 确认关键操作
- **管理员检测** - 需要权限时发出警告
- **安全模式** - 为关键系统保守清理
- **全面日志记录** - 所有操作都记录

### 最佳实践
1. 始终先运行`--analyze`了解影响
2. 使用`--dry`模式进行测试
3. 在EXTREME模式前创建系统还原点
4. 清理缓存前关闭所有浏览器
5. 以管理员身份运行以获得完整功能

## 🔧 命令行选项

| 选项 | 描述 | 示例 |
|------|------|------|
| `--level` | 清理级别 (safe/normal/aggressive/extreme) | `--level normal` |
| `--dry` | 干运行模式（模拟） | `--dry` |
| `--analyze` | 仅分析磁盘使用情况 | `--analyze` |
| `--find-duplicates` | 在目录中查找重复文件 | `--find-duplicates C:\` |
| `--find-large` | 查找大于SIZE_MB的文件 | `--find-large 100` |
| `--system-info` | 显示系统信息 | `--system-info` |
| `--log-level` | 设置日志级别 | `--log-level debug` |

## 📊 清理类别

### 临时文件
- 用户临时目录
- 系统临时目录
- Windows\Temp
- LocalAppData\Temp

### 浏览器缓存
- Google Chrome缓存
- Microsoft Edge缓存
- Mozilla Firefox缓存
- Opera缓存

### 系统文件
- Windows更新下载
- 预取文件
- 缩略图缓存
- 崩溃转储
- 系统日志

### 高级清理
- WinSxS组件存储
- 传递优化缓存
- Windows安装程序缓存
- 注册表优化

## ⚙️ 配置

### 环境变量
工具自动检测：
- `%TEMP%` - 用户临时目录
- `%LOCALAPPDATA%` - 本地应用数据
- `%APPDATA%` - 漫游应用数据
- `%USERPROFILE%` - 用户配置文件目录

### 日志记录
日志保存在脚本目录的`winclean_pro.log`中。

## 🚨 警告

### 关键操作
- **EXTREME模式**会修改注册表 - 请先创建还原点
- **WinSxS清理**需要仔细考虑
- **浏览器缓存**删除会使您退出网站
- **Windows更新**缓存可能触发重新下载

### 所需权限
需要管理员权限：
- WinSxS组件清理
- Windows更新缓存
- 注册表优化
- 系统范围的临时文件

## 🤝 贡献

欢迎贡献！请随时提交拉取请求。

### 开发设置
```bash
# 克隆仓库
git clone https://github.com/wangzhangwu1216/wincleanpro.git

# 安装开发依赖
pip install -r requirements.txt

# 运行测试
python -m pytest tests/
```

## 📝 许可证

本项目采用MIT许可证 - 详见LICENSE文件。

## 🔄 更新日志

### 版本 3.0.0
- 添加并发处理以加快分析速度
- 改进重复文件检测算法
- 增强系统信息显示
- 添加崩溃转储清理
- 优化目录遍历
- 更好的错误处理和日志记录

### 版本 2.0.0
- 添加多级清理模式
- 支持主流浏览器缓存
- 使用DISM进行WinSxS清理
- 注册表优化

### 版本 1.0.0
- 初始版本
- 基本临时文件清理
- 回收站管理
- 磁盘使用分析

## 💬 支持

如有问题、疑问或建议：
- 在GitHub上创建问题

## 🙏 致谢

- 使用Python构建，致力于系统优化
- 感谢开源社区
- 特别感谢所有贡献者

---

**⚡ 专业提示：** 使用Windows任务计划程序定期清理以获得最佳系统性能！

**🔒 安全说明：** 此工具从不收集或传输任何用户数据。所有操作都在本地执行。