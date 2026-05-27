# ComToCom

局域网串口桥接工具，实现真实串口、TCP 与虚拟串口之间的双向数据转发。

## 开发命令

```bash
source .venv/bin/activate
pip install -e .[dev]
pytest -v
python -m comtocom.app
```

## 构建

```bash
# Linux
scripts/build_linux.sh

# Windows
scripts/build_windows.ps1
```

## 功能状态

- 桌面应用窗口启动，支持物理机模式与服务机模式切换
- Host 端 TCP 监听、握手验证、单会话长连接保持
- Client 端 TCP 连接、握手、会话保持
- Host 端真实串口 ↔ TCP 双向数据转发（双线程）
- Client 端 TCP ↔ 虚拟串口 双向数据转发
- 运行日志与数据日志记录（可配置）
- 系统托盘菜单（待接入）

## 手工验证清单

1. 启动 Host 模式，选择真实串口并开始监听，确认监听状态正常
2. 启动 Client 模式，填写相同串口参数并连接 Host
3. 确认握手成功，Host 与 Client 均显示已连接状态
4. 确认连接建立后不会立刻断开，会话保持稳定
5. 用第三方串口工具打开 Client 端虚拟串口，验证双向收发
6. 关闭 Client 端，确认 Host 端正确清理会话并恢复监听
7. 关闭 Host 端，确认 Client 端正确检测断开并更新状态
8. 启用数据日志选项，验证日志文件正确记录收发数据
