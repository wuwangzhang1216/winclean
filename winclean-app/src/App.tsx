import React, { useState, useEffect } from 'react';
import { invoke } from '@tauri-apps/api/tauri';
import { motion, AnimatePresence } from 'framer-motion';
import './App.css';

interface CleanResult {
  category: string;
  files_deleted: number;
  space_freed: number;
  success: boolean;
  errors?: string[];
}

interface SystemInfo {
  total_disk: number;
  free_disk: number;
  memory_usage: number;
  cleanable_space: number;
}

interface DiskInfo {
  name: string;
  total: number;
  free: number;
  used: number;
  mount_point: string;
}

interface ScanDetail {
  category: string;
  size: number;
  file_count: number;
  description: string;
  selected?: boolean;
  paths?: string[];
}

const App: React.FC = () => {
  const [isScanning, setIsScanning] = useState(false);
  const [isCleaning, setIsCleaning] = useState(false);
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [cleanResults, setCleanResults] = useState<CleanResult[]>([]);
  const [scanDetails, setScanDetails] = useState<ScanDetail[]>([]);
  const [selectedLevel, setSelectedLevel] = useState<'safe' | 'normal' | 'aggressive'>('safe');
  const [progress, setProgress] = useState(0);
  const [currentAction, setCurrentAction] = useState('');
  const [selectedDisk, setSelectedDisk] = useState('C:\\');
  const [availableDisks, setAvailableDisks] = useState<DiskInfo[]>([]);
  const [showResults, setShowResults] = useState(false);
  const [scanCompleted, setScanCompleted] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    loadSystemInfo();
    loadAvailableDisks();
    checkAdminStatus();

    const interval = setInterval(() => {
      if (!isScanning && !isCleaning) {
        loadSystemInfo();
        loadAvailableDisks();
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [isScanning, isCleaning]);

  const checkAdminStatus = async () => {
    try {
      const adminStatus = await invoke<boolean>('check_admin');
      setIsAdmin(adminStatus);
    } catch (error) {
      console.error('Failed to check admin status:', error);
      setIsAdmin(false);
    }
  };

  const loadSystemInfo = async () => {
    try {
      const info = await invoke<SystemInfo>('get_system_info');
      setSystemInfo(info);
    } catch (error) {
      console.error('Failed to load system info:', error);
    }
  };

  const loadAvailableDisks = async () => {
    try {
      const disks = await invoke<DiskInfo[]>('get_available_disks');
      setAvailableDisks(disks);
      if (disks.length > 0 && !selectedDisk) {
        setSelectedDisk(disks[0].mount_point);
      }
    } catch (error) {
      console.error('Failed to load disks:', error);
      setAvailableDisks([{
        name: 'System (C:)',
        total: 500000000000,
        free: 100000000000,
        used: 400000000000,
        mount_point: 'C:\\'
      }]);
    }
  };

  const startScan = async () => {
    setIsScanning(true);
    setProgress(0);
    setScanCompleted(false);
    setShowResults(false);
    setCleanResults([]);
    setCurrentAction('正在扫描系统...');
    setScanDetails([]);

    try {
      // Get system info first
      const sysInfo = await invoke<SystemInfo>('analyze_system');
      setSystemInfo(sysInfo);

      // Check for admin privileges warning
      if (!isAdmin) {
        if (!confirm('此应用需要管理员权限才能完全清理系统文件。某些功能可能无法正常工作。是否继续？')) {
          setIsScanning(false);
          return;
        }
      }

      // Perform actual scan based on selected level
      setCurrentAction('正在扫描文件...');
      const scanResults = await invoke<ScanDetail[]>('scan_system', {
        level: selectedLevel
      });

      // Process scan results with progress animation
      for (let i = 0; i < scanResults.length; i++) {
        await new Promise(r => setTimeout(r, 200));
        setScanDetails(prev => [...prev, { ...scanResults[i], selected: true }]);
        setProgress((i + 1) / scanResults.length * 100);
        setCurrentAction(`正在分析: ${scanResults[i].category}`);
      }

      setScanCompleted(true);
      setCurrentAction('扫描完成');
    } catch (error) {
      console.error('Scan failed:', error);
      setCurrentAction('扫描失败: ' + error);
    } finally {
      setIsScanning(false);
    }
  };

  const startCleaning = async () => {
    const selectedItems = scanDetails.filter(item => item.selected);
    if (selectedItems.length === 0) {
      alert('请至少选择一个要清理的项目');
      return;
    }

    setIsCleaning(true);
    setProgress(0);
    setCleanResults([]);
    setShowResults(false);
    setCurrentAction('正在清理...');

    try {
      // Map selected items to category identifiers for backend
      const categoryMap: { [key: string]: string } = {
        '临时文件': 'temp_files',
        '浏览器缓存': 'browser_cache',
        'Windows 更新': 'windows_update',
        '缩略图缓存': 'thumbnail_cache',
        '系统日志': 'system_logs',
        '回收站': 'recycle_bin',
        '预读取文件': 'prefetch',
        '内存转储': 'memory_dumps',
        'Windows 错误报告': 'error_reports',
        '旧版 Windows': 'windows_old'
      };

      const categories = selectedItems
        .map(item => categoryMap[item.category] || item.category)
        .filter(cat => cat);

      // Call actual cleaning function
      const results = await invoke<CleanResult[]>('clean_system', {
        categories
      });

      // Process results with progress animation
      for (let i = 0; i < results.length; i++) {
        setProgress((i + 1) / results.length * 100);
        setCurrentAction(`正在清理: ${selectedItems[i].category}`);
        setCleanResults(prev => [...prev, results[i]]);
        await new Promise(r => setTimeout(r, 300));
      }

      setProgress(100);
      setCurrentAction('清理完成');
      setShowResults(true);
      setScanCompleted(false);
      setScanDetails([]);

      // Refresh system info after cleaning
      await loadSystemInfo();
    } catch (error) {
      console.error('Cleaning failed:', error);
      setCurrentAction('清理失败: ' + error);
    } finally {
      setIsCleaning(false);
    }
  };

  const toggleItemSelection = (index: number) => {
    setScanDetails(prev => prev.map((item, i) =>
      i === index ? { ...item, selected: !item.selected } : item
    ));
  };

  const selectAll = () => {
    setScanDetails(prev => prev.map(item => ({ ...item, selected: true })));
  };

  const deselectAll = () => {
    setScanDetails(prev => prev.map(item => ({ ...item, selected: false })));
  };

  const formatBytes = (bytes: number): string => {
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let index = 0;
    let value = bytes;

    while (value >= 1024 && index < units.length - 1) {
      value /= 1024;
      index++;
    }

    return `${value.toFixed(1)} ${units[index]}`;
  };

  const getDiskUsagePercent = (disk: DiskInfo): number => {
    return ((disk.used / disk.total) * 100);
  };

  const getSelectedSpace = (): number => {
    return scanDetails.filter(item => item.selected).reduce((acc, item) => acc + item.size, 0);
  };

  const checkAdminPrivileges = async (): Promise<boolean> => {
    try {
      // Check if we can write to Windows directory (admin check)
      const testPath = 'C:\\Windows\\Temp\\winclean_test.txt';
      await invoke('test_admin_access', { path: testPath });
      return true;
    } catch {
      return false;
    }
  };

  return (
    <div className="app">
      <div className="main-container">
        {/* Header */}
        <div className="header">
          <h1>WinClean</h1>
          <p className="subtitle">系统清理优化工具</p>
          {!isAdmin && (
            <p style={{ fontSize: '11px', color: '#ff9500', marginTop: '4px' }}>
              ⚠️ 请以管理员身份运行以获得完整清理权限
            </p>
          )}
          {isAdmin && (
            <p style={{ fontSize: '11px', color: '#4CAF50', marginTop: '4px' }}>
              ✅ 已获得管理员权限
            </p>
          )}
        </div>

        {/* Top Control Bar */}
        <div className="control-bar">
          <div className="disk-selector">
            <label>磁盘:</label>
            <select
              value={selectedDisk}
              onChange={(e) => setSelectedDisk(e.target.value)}
              disabled={isScanning || isCleaning}
            >
              {availableDisks.map(disk => (
                <option key={disk.mount_point} value={disk.mount_point}>
                  {disk.name} ({formatBytes(disk.free)} 可用)
                </option>
              ))}
            </select>
          </div>

          <div className="clean-mode-selector">
            <button
              className={`mode-btn ${selectedLevel === 'safe' ? 'active' : ''}`}
              onClick={() => setSelectedLevel('safe')}
              disabled={isScanning || isCleaning}
            >
              <span className="mode-dot safe"></span>
              安全
            </button>
            <button
              className={`mode-btn ${selectedLevel === 'normal' ? 'active' : ''}`}
              onClick={() => setSelectedLevel('normal')}
              disabled={isScanning || isCleaning}
            >
              <span className="mode-dot normal"></span>
              标准
            </button>
            <button
              className={`mode-btn ${selectedLevel === 'aggressive' ? 'active' : ''}`}
              onClick={() => setSelectedLevel('aggressive')}
              disabled={isScanning || isCleaning}
            >
              <span className="mode-dot deep"></span>
              深度
            </button>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="quick-stats">
          <div className="stat-item">
            <span className="stat-label">磁盘空间:</span>
            <span className="stat-value">
              {availableDisks.length > 0 && formatBytes(availableDisks.find(d => d.mount_point === selectedDisk)?.free || 0)}
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">可清理:</span>
            <span className="stat-value highlight">
              {scanCompleted ? formatBytes(getSelectedSpace()) : formatBytes(systemInfo?.cleanable_space || 0)}
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">内存使用:</span>
            <span className="stat-value">{systemInfo?.memory_usage.toFixed(0) || 0}%</span>
          </div>
        </div>


        {/* Main Action Area */}
        <div className="action-area">
          {!scanCompleted && !showResults && (
            <motion.div
              className="main-action"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <button
                className="primary-button"
                onClick={startScan}
                disabled={isScanning || isCleaning}
              >
                {isScanning ? (
                  <>
                    <span className="button-loader"></span>
                    扫描中...
                  </>
                ) : (
                  <>
                    <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                      <path d="M10 2V6M10 14V18M18 10H14M6 10H2" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                      <circle cx="10" cy="10" r="3" stroke="currentColor" strokeWidth="2"/>
                    </svg>
                    开始扫描
                  </>
                )}
              </button>
              <p className="action-hint">扫描系统以查找可清理的文件</p>
            </motion.div>
          )}

          {scanCompleted && !showResults && (
            <motion.div
              className="scan-results"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <div className="results-header">
                <h3>扫描结果</h3>
                <div className="selection-controls">
                  <button onClick={selectAll} className="text-button">全选</button>
                  <span className="divider">|</span>
                  <button onClick={deselectAll} className="text-button">取消全选</button>
                </div>
              </div>

              <div className="scan-items">
                {scanDetails.map((detail, index) => (
                  <motion.div
                    key={index}
                    className={`scan-item ${detail.selected ? 'selected' : ''}`}
                    onClick={() => toggleItemSelection(index)}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.05 }}
                  >
                    <div className="item-checkbox">
                      <input
                        type="checkbox"
                        checked={detail.selected || false}
                        onChange={() => toggleItemSelection(index)}
                        onClick={(e) => e.stopPropagation()}
                      />
                    </div>
                    <div className="item-info">
                      <div className="item-name">{detail.category}</div>
                      <div className="item-desc">{detail.description}</div>
                    </div>
                    <div className="item-stats">
                      <div className="item-files">{detail.file_count} 个文件</div>
                      <div className="item-size">{formatBytes(detail.size)}</div>
                    </div>
                  </motion.div>
                ))}
              </div>

              <div className="action-footer">
                <div className="summary">
                  <span>已选择: </span>
                  <span className="summary-value">{formatBytes(getSelectedSpace())}</span>
                </div>
                <div className="action-buttons">
                  <button
                    className="secondary-button"
                    onClick={() => {
                      setScanCompleted(false);
                      setScanDetails([]);
                    }}
                  >
                    重新扫描
                  </button>
                  <button
                    className="primary-button"
                    onClick={startCleaning}
                    disabled={isCleaning || scanDetails.filter(item => item.selected).length === 0}
                  >
                    {isCleaning ? (
                      <>
                        <span className="button-loader"></span>
                        清理中...
                      </>
                    ) : (
                      <>
                        <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                          <path d="M3 6H17M8 6V4C8 3.44772 8.44772 3 9 3H11C11.5523 3 12 3.44772 12 4V6M10 11V16M6 6V16C6 16.5523 6.44772 17 7 17H13C13.5523 17 14 16.5523 14 16V6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                        </svg>
                        立即清理
                      </>
                    )}
                  </button>
                </div>
              </div>
            </motion.div>
          )}

          {showResults && (
            <motion.div
              className="clean-results"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <div className="results-icon">
                <svg width="64" height="64" viewBox="0 0 64 64" fill="none">
                  <circle cx="32" cy="32" r="30" stroke="#4CAF50" strokeWidth="3"/>
                  <path d="M20 32L28 40L44 24" stroke="#4CAF50" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </div>
              <h3>清理完成！</h3>
              <p className="results-summary">
                成功清理了 {formatBytes(cleanResults.reduce((acc, r) => acc + r.space_freed, 0))} 磁盘空间
              </p>

              <div className="results-details">
                {cleanResults.map((result, index) => (
                  <motion.div
                    key={index}
                    className={`result-detail ${result.success ? 'success' : 'failed'}`}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    title={result.errors?.join('\n') || ''}
                  >
                    <span className="result-icon">
                      {result.success ? '✓' : '⚠'}
                    </span>
                    <span className="result-name">{result.category}</span>
                    <span className="result-size">
                      {result.files_deleted > 0 ? formatBytes(result.space_freed) : '需要管理员权限'}
                    </span>
                  </motion.div>
                ))}
              </div>

              <button
                className="primary-button"
                onClick={() => {
                  setShowResults(false);
                  setCleanResults([]);
                  setScanCompleted(false);
                }}
              >
                完成
              </button>
            </motion.div>
          )}
        </div>

        {/* Progress Bar */}
        {(isScanning || isCleaning) && (
          <motion.div
            className="progress-section"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <div className="progress-info">
              <span className="progress-label">{currentAction}</span>
              <span className="progress-percent">{progress.toFixed(0)}%</span>
            </div>
            <div className="progress-bar">
              <motion.div
                className="progress-fill"
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default App;