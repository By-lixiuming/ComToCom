<p align="center">
  <strong>中文</strong> | <a href="README_EN.md">English</a>
</p>

# ComToCom

> 局域网串口桥接工具 — 通过网络将串口数据从一台电脑转发到另一台电脑

## 为什么会有这个项目？

做嵌入式开发，最头疼的事情之一就是：**电脑和设备离得太远**。

我的开发机是一台台式机，代码、编译工具链、调试环境全在上面。但需要串口调试的设备——开发板、传感器模组、工控设备——往往不在电脑旁边，有时在实验室的另一头，有时在工作台上，有时甚至在机柜里。每次调试都要把设备搬到电脑旁，或者把电脑搬到设备旁，实在不方便。

于是我想：能不能在设备旁边放一台笔记本，用串口线连接设备，然后通过局域网把串口数据转发回台式机？对台式机来说，就像设备直接插在自己身上一样。

**ComToCom 就是为了解决这个问题而诞生的。**

它在 Host（台式机）上打开真实的物理串口，在 Client（笔记本）上创建一个虚拟串口，两者通过 TCP 局域网连接。你在台式机上用任何串口工具打开对应的串口，收发的数据就会通过网络实时透传到设备——串口调试从此不再受距离限制。

```
┌─────────────────┐       TCP (局域网)       ┌─────────────────┐
│   Host (台式机)   │ ◄──────────────────────► │  Client (笔记本)  │
│                  │                          │                  │
│  真实串口 (COM3) │                          │  虚拟串口 (COM10) │
│        │         │                          │        │         │
└────────┼─────────┘                          └────────┼─────────┘
         │                                             │
    串口调试工具                                   物理设备 (开发板/传感器...)
    (sscom, etc.)                                  通过串口线连接笔记本
```

## 功能特性

### 核心桥接

- **双向数据转发**：真实串口 ↔ TCP ↔ 虚拟串口，完整双向透传
- **自定义帧协议**：基于二进制帧的通信协议，区分控制帧（握手协商）与数据帧（串口数据）
- **握手验证机制**：连接时自动协商串口参数（波特率、数据位、校验位、停止位），参数不匹配时拒绝连接
- **单会话长连接**：Host 同一时间只接受一个 Client 连接，保证数据通道的独占性和可靠性
- **双线程桥接**：收发各走独立线程，互不阻塞，数据实时转发
- **TCP Keepalive**：平台自适应的 TCP 保活策略（Linux/Windows 各自优化），60 秒读超时检测死连接

### 串口管理

- **智能端口扫描**：自动检测系统可用串口
  - Windows：pyserial 枚举 + 注册表扫描（覆盖 com0com 等虚拟串口）
  - Linux：过滤无效硬件 UART，保留 USB 串口，额外扫描 PTY 虚拟串口
- **广泛的波特率支持**：9600 ~ 921600，覆盖常见嵌入式调试场景
- **完整串口参数配置**：数据位（5/6/7/8）、校验位（None/Even/Odd）、停止位（1/1.5/2）

### 虚拟串口

- **Windows com0com 支持**：通过 com0com 驱动创建虚拟串口对，支持 UAC 提权、驱动服务自动重启
- **Linux PTY 支持**：基于伪终端创建虚拟串口，支持自定义符号链接
- **自动依赖检测**：启动时检查 com0com 是否已安装，引导用户安装

### 调试与日志

- **实时数据面板**：内置 HEX/UTF-8 双模式数据显示，带时间戳的收发记录
- **手动发送测试**：支持 HEX 格式数据手动输入，空格分隔（`48 65 6C 6C 6F`）或连续输入（`48656C`），支持 `0x` 前缀
- **运行日志**：ISO 时间戳格式的运行日志，记录连接事件、握手结果、桥接生命周期、错误信息
- **数据日志**：可选的 HEX 数据日志，按日期分文件记录流经桥接的每一个字节
- **日志实时查看**：内嵌日志查看器，基于文件监听自动滚动，支持日志轮转检测

### 界面与交互

- **物理机/服务机模式切换**：顶部下拉选择，Host 与 Client 面板一键切换
- **可折叠面板布局**：设置区域支持展开/收起，带动画过渡效果
- **配置持久化**：自动保存上次使用的参数到 `~/.comtocom/config.json`，下次启动自动恢复
- **系统托盘**：最小化到系统托盘，托盘图标颜色反映运行状态（灰色=停止，绿色=运行），右键菜单快速操作
- **跨平台 UI**：基于 PyQt6 构建，统一的浅色主题风格

## 环境要求

- Python >= 3.12
- PyQt6 >= 6.7
- pyserial >= 3.5

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/yourname/ComToCom.git
cd ComToCom

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# 安装依赖
pip install -e .[dev]
```

### 运行

```bash
python -m comtocom.app
```

### 使用步骤

1. **在台式机（Host）上**：选择"物理机模式"，选择连接设备的真实串口，设置串口参数，点击"开始监听"
2. **在笔记本（Client）上**：选择"服务机模式"，填写台式机的 IP 和端口，设置相同的串口参数，点击"连接"
3. 连接成功后，台式机上的串口和笔记本上的虚拟串口之间实现双向数据透传
4. 在台式机上用任意串口调试工具打开对应串口即可开始调试

## 开发

```bash
# 运行测试
pytest -v

# 从源码运行
python -m comtocom.app
```

## 构建

```bash
# Linux
scripts/build_linux.sh

# Windows
scripts/build_windows.ps1
```

## 项目结构

```
src/comtocom/
├── app.py                  # 应用入口
├── domain/
│   └── models.py           # 数据模型（串口配置、Host/Client 配置）
├── config/
│   └── store.py            # JSON 配置持久化存储
├── protocol/
│   └── frames.py           # 二进制帧协议（控制帧 + 数据帧）
├── network/
│   ├── socket_frames.py    # 帧收发 + TCP Keepalive
│   ├── host_server.py      # Host 端握手验证策略
│   └── client_session.py   # Client 端会话状态管理
├── runtime/
│   ├── host_runtime.py     # Host 端运行时（TCP 监听 + 串口桥接）
│   ├── client_runtime.py   # Client 端运行时（TCP 连接 + 虚拟串口桥接）
│   └── bridge_worker.py    # 桥接工作函数
├── serial/
│   ├── real_serial.py      # 真实串口封装（pyserial）
│   └── scan.py             # 串口扫描（跨平台）
├── virtual_serial/
│   ├── base.py             # 虚拟串口抽象基类
│   ├── factory.py          # 平台自适应工厂
│   ├── linux_pty.py        # Linux PTY 实现
│   ├── windows_com0com.py  # Windows com0com 实现
│   └── windows_installer.py# com0com 安装检测与引导
├── logging/
│   └── service.py          # 日志服务（运行日志 + 数据日志）
├── dependencies/
│   └── checker.py          # 平台检测 + 依赖状态检查
└── ui/
    ├── main_window.py       # 主窗口（模式切换 + 布局管理）
    ├── host_widget.py       # Host 面板
    ├── client_widget.py     # Client 面板
    ├── viewmodels.py        # MVVM 视图模型
    ├── tray.py              # 系统托盘
    ├── log_viewer.py        # 实时日志查看器
    ├── debug_panel.py       # HEX 调试面板
    └── collapsible_box.py   # 可折叠容器组件
```

## 版本历史

详见 [CHANGELOG.md](CHANGELOG.md)

## 许可证

本项目基于 [GPL-3.0](LICENSE) 许可证开源。
