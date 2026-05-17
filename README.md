# ComToCom

## 开发命令

```bash
source .venv/bin/activate
pip install -e .[dev]
pytest -v
python -m comtocom.app
```

## 手工验证清单

1. 在 Windows 上启动物理机模式，选择真实串口并开始监听
2. 在 Linux 或 Windows 上启动服务机模式，填写相同串口参数并连接
3. 确认 B 端显示虚拟串口名
4. 用第三方串口工具打开 B 端虚拟串口，验证双向收发
5. 拔掉真实设备，确认界面提示断开且虚拟串口保留为离线状态
