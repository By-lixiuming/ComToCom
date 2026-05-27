# Changelog

## [0.1.0] - 2026-05-27

### Added
- 桌面应用窗口，支持物理机/服务机模式切换
- HostRuntime：TCP 监听、握手验证、单会话长连接保持
- ClientRuntime：TCP 连接、握手、会话保持
- Host 端真实串口 ↔ TCP 双向数据转发（双线程）
- Client 端 TCP ↔ 虚拟串口 双向数据转发
- bridge_worker 桥接函数：network_to_serial / serial_to_network
- 帧协议：ControlFrame（握手）和 DataFrame（数据），JSON 编码
- 虚拟串口适配层：Linux PTY、Windows com0com
- 运行日志与数据日志服务（LogService）
- 配置持久化存储（JsonConfigStore）
- 系统托盘菜单 UI
- 自动检测依赖状态
