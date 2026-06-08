<p align="center">
  <a href="README.md">中文</a> | <strong>English</strong>
</p>

# ComToCom

> LAN Serial Port Bridge — Forward serial data between two computers over a local network

## Why This Project Exists?

One of the biggest headaches in embedded development: **your computer is far away from the device you need to debug**.

My development machine is a desktop PC — all my code, toolchains, and debug environments live on it. But the devices that need serial debugging — development boards, sensor modules, industrial controllers — are often nowhere near my desk. Sometimes they're across the lab, sometimes on a workbench, sometimes inside a rack cabinet. Every debugging session meant either hauling the device over to my PC or dragging my PC over to the device. Neither was practical.

So I thought: what if I could place a laptop next to the device, connect it with a serial cable, and relay the serial data back to my desktop over the local network? From the desktop's perspective, it would be as if the device were plugged in directly.

**That's exactly why ComToCom was built.**

It opens the real physical serial port on the Host (desktop), creates a virtual serial port on the Client (laptop), and bridges the two via TCP over LAN. On your desktop, you open the corresponding serial port with any serial tool, and all data is transparently relayed to the physical device in real time — serial debugging is no longer limited by distance.

```
┌─────────────────┐         TCP (LAN)         ┌─────────────────┐
│  Host (Desktop)  │ ◄──────────────────────► │ Client (Laptop)  │
│                  │                          │                  │
│  Real Port (COM3)│                          │ Virtual Port (COM10)
│        │         │                          │        │         │
└────────┼─────────┘                          └────────┼─────────┘
         │                                             │
   Serial debug tool                            Physical device
   (sscom, etc.)                           (dev board / sensor / ...)
                                           connected to laptop via
                                              serial cable
```

## Features

### Core Bridging

- **Bidirectional data forwarding**: Real serial port ↔ TCP ↔ Virtual serial port, full transparent relay in both directions
- **Custom frame protocol**: Binary frame-based communication protocol separating control frames (handshake negotiation) from data frames (serial payload)
- **Handshake validation**: Automatic serial parameter negotiation on connection (baud rate, data bits, parity, stop bits) — connection is rejected when parameters don't match
- **Single-session long-lived connection**: Host accepts only one Client at a time, ensuring exclusive and reliable data channels
- **Dual-thread bridge**: Send and receive operate on independent threads — no blocking, real-time data forwarding
- **TCP Keepalive**: Platform-adaptive keepalive strategy (optimized for Linux and Windows), 60-second read timeout for dead connection detection

### Serial Port Management

- **Smart port scanning**: Automatic detection of available serial ports
  - Windows: pyserial enumeration + registry scanning (covers com0com and other virtual ports)
  - Linux: filters out idle hardware UARTs, keeps USB serial ports, additionally scans for PTY virtual serial ports
- **Wide baud rate support**: 9600 to 921600, covering common embedded debugging scenarios
- **Full serial parameter configuration**: Data bits (5/6/7/8), parity (None/Even/Odd), stop bits (1/1.5/2)

### Virtual Serial Ports

- **Windows com0com support**: Creates virtual serial port pairs via the com0com driver, with UAC elevation support and automatic driver service restart
- **Linux PTY support**: Creates virtual serial ports based on pseudo-terminals, with custom symlink support
- **Automatic dependency detection**: Checks for com0com installation on startup, guides the user through installation if missing

### Debugging & Logging

- **Real-time data panel**: Built-in HEX/UTF-8 dual-mode data display with timestamped send/receive records
- **Manual send testing**: HEX format data input supporting space-separated (`48 65 6C 6C 6F`) or continuous (`48656C`) formats, with `0x` prefix stripping
- **Runtime log**: ISO-timestamped log covering connection events, handshake results, bridge lifecycle, and errors
- **Data log**: Optional HEX data log, organized by date, recording every byte that flows through the bridge
- **Live log viewer**: Embedded log viewer with file-watcher-based auto-scrolling and log rotation detection

### Interface & Interaction

- **Host/Client mode switching**: Top dropdown selector, one-click switch between Host and Client panels
- **Collapsible panel layout**: Settings sections support expand/collapse with animated transitions
- **Configuration persistence**: Automatically saves last-used parameters to `~/.comtocom/config.json`, restores on next launch
- **System tray**: Minimize to system tray, tray icon color reflects running state (grey = stopped, green = running), right-click menu for quick actions
- **Cross-platform UI**: Built with PyQt6, consistent light theme styling

## Requirements

- Python >= 3.12
- PyQt6 >= 6.7
- pyserial >= 3.5

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourname/ComToCom.git
cd ComToCom

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -e .[dev]
```

### Run

```bash
python -m comtocom.app
```

### Usage

1. **On the desktop (Host)**: Select "Host Mode", choose the real serial port connected to the device, configure serial parameters, click "Start Listening"
2. **On the laptop (Client)**: Select "Client Mode", enter the desktop's IP and port, set matching serial parameters, click "Connect"
3. Once connected, bidirectional data transparent relay is established between the desktop's serial port and the laptop's virtual serial port
4. Open the corresponding serial port on the desktop with any serial debug tool to start debugging

## Development

```bash
# Run tests
pytest -v

# Run from source
python -m comtocom.app
```

## Build

```bash
# Linux
scripts/build_linux.sh

# Windows
scripts/build_windows.ps1
```

## Project Structure

```
src/comtocom/
├── app.py                  # Application entry point
├── domain/
│   └── models.py           # Data models (serial settings, Host/Client configs)
├── config/
│   └── store.py            # JSON configuration persistence
├── protocol/
│   └── frames.py           # Binary frame protocol (control frames + data frames)
├── network/
│   ├── socket_frames.py    # Frame send/recv + TCP Keepalive
│   ├── host_server.py      # Host-side handshake validation
│   └── client_session.py   # Client-side session state management
├── runtime/
│   ├── host_runtime.py     # Host runtime (TCP listener + serial bridge)
│   ├── client_runtime.py   # Client runtime (TCP client + virtual serial bridge)
│   └── bridge_worker.py    # Bridge worker functions
├── serial/
│   ├── real_serial.py      # Real serial port wrapper (pyserial)
│   └── scan.py             # Serial port scanning (cross-platform)
├── virtual_serial/
│   ├── base.py             # Virtual serial port abstract base
│   ├── factory.py          # Platform-adaptive factory
│   ├── linux_pty.py        # Linux PTY implementation
│   ├── windows_com0com.py  # Windows com0com implementation
│   └── windows_installer.py# com0com installation detection & guidance
├── logging/
│   └── service.py          # Logging service (runtime log + data log)
├── dependencies/
│   └── checker.py          # Platform detection + dependency status check
└── ui/
    ├── main_window.py       # Main window (mode switching + layout)
    ├── host_widget.py       # Host panel
    ├── client_widget.py     # Client panel
    ├── viewmodels.py        # MVVM view models
    ├── tray.py              # System tray
    ├── log_viewer.py        # Live log viewer
    ├── debug_panel.py       # HEX debug panel
    └── collapsible_box.py   # Collapsible container widget
```

## Changelog

See [CHANGELOG.md](CHANGELOG.md)

## License

This project is licensed under [GPL-3.0](LICENSE).
