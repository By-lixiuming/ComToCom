from __future__ import annotations

import socket
import threading
from collections.abc import Callable
from typing import Any

from comtocom.domain.models import HostServiceConfig
from comtocom.logging.service import LogService
from comtocom.network.host_server import HandshakeRequest, HostSessionPolicy


class HostRuntime:
    """Host 端运行时，负责 TCP 监听、串口管理与握手验证。"""

    def __init__(self, config: HostServiceConfig, serial_factory: Callable[[HostServiceConfig], Any],
                 on_serial_data: Callable[[bytes, str], None] | None = None,
                 on_network_data: Callable[[bytes, str], None] | None = None):
        """初始化 Host 运行时，保存配置并创建会话策略对象。"""
        self.config = config
        self.serial_factory = serial_factory
        self.policy = HostSessionPolicy(config)
        self.serial_port = None
        self._server_socket: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._serial_thread: threading.Thread | None = None
        self._session_conn: socket.socket | None = None
        self._running = False
        self._listening_port: int = 0
        self._on_serial_data = on_serial_data
        self._on_network_data = on_network_data
        # 根据配置决定是否启用数据日志
        self.log_service = self._create_log_service()

    @property
    def listening_port(self) -> int:
        """返回实际绑定的监听端口号。"""
        return self._listening_port

    def _create_log_service(self) -> LogService | None:
        """根据配置创建日志服务，未启用日志时返回 None。"""
        # 未启用数据日志时直接返回
        if not self.config.log_data:
            return None
        from pathlib import Path

        # 确定日志目录
        if self.config.data_log_dir:
            log_dir = Path(self.config.data_log_dir)
        else:
            log_dir = Path.home() / ".comtocom" / "logs"
        return LogService(
            runtime_log_path=log_dir / "runtime.log",
            data_log_dir=log_dir / "data",
            enable_data_log=True,
        )

    def open_serial(self):
        """打开串口（若未打开则通过工厂创建），返回串口对象。"""
        # 如果串口尚未创建则通过工厂方法创建
        if self.serial_port is None:
            self.serial_port = self.serial_factory(self.config)
        return self.serial_port

    def validate_handshake(self, *, baudrate: int, data_bits: int, parity: str, stop_bits: int) -> tuple[bool, str]:
        """验证客户端发来的握手参数是否满足策略要求，返回 (是否接受, 原因)。"""
        request = HandshakeRequest(
            baudrate=baudrate,
            data_bits=data_bits,
            parity=parity,
            stop_bits=stop_bits,
        )
        return self.policy.validate(request)

    def mark_connected(self) -> None:
        """将会话策略标记为已连接状态。"""
        self.policy.active_connection = True

    def mark_disconnected(self) -> None:
        """将会话策略标记为断开状态。"""
        self.policy.active_connection = False

    def handle_handshake_socket(self, sock) -> None:
        """处理单个握手连接：接收握手请求、验证并返回结果。"""
        from comtocom.network.socket_frames import recv_frame, send_frame
        from comtocom.protocol.frames import ControlFrame

        request_frame = recv_frame(sock)
        payload = request_frame.payload
        try:
            accepted, reason = self.validate_handshake(
                baudrate=payload["baudrate"],
                data_bits=payload["data_bits"],
                parity=payload["parity"],
                stop_bits=payload["stop_bits"],
            )
        except (KeyError, TypeError):
            # 如果请求载荷缺少必要字段或类型错误，视为无效握手
            accepted, reason = False, "无效的握手请求"
        response = ControlFrame(command="handshake_result", payload={"accepted": accepted, "reason": reason})
        send_frame(sock, response)

    def run_network_to_serial(self, sock) -> None:
        """死循环从 socket 接收数据帧并写入串口，仅在连接真正断开时退出。"""
        from comtocom.network.socket_frames import recv_frame
        from comtocom.protocol.frames import DataFrame
        from comtocom.runtime.bridge_worker import bridge_network_to_serial

        while self._running:
            try:
                frame = recv_frame(sock)
            except TimeoutError:
                # 读超时不代表连接断开，继续等待
                continue
            except (ConnectionError, OSError) as exc:
                if self.log_service:
                    self.log_service.write_runtime(f"TCP 连接断开: {exc}")
                break
            if isinstance(frame, DataFrame):
                bridge_network_to_serial(frame, self.serial_port, self.log_service)
                if self._on_network_data:
                    self._on_network_data(frame.payload, "Rx")
                if self._on_serial_data:
                    self._on_serial_data(frame.payload, "Tx")

    def handle_session_socket(self, sock) -> None:
        """处理单会话连接：握手成功后启动双向桥接线程。"""
        from comtocom.network.socket_frames import recv_frame, send_frame
        from comtocom.protocol.frames import ControlFrame

        # 接收客户端握手请求
        request_frame = recv_frame(sock)
        payload = request_frame.payload
        try:
            # 校验串口参数是否匹配
            accepted, reason = self.validate_handshake(
                baudrate=payload["baudrate"],
                data_bits=payload["data_bits"],
                parity=payload["parity"],
                stop_bits=payload["stop_bits"],
            )
        except (KeyError, TypeError):
            accepted, reason = False, "无效的握手请求"

        # 发送握手结果
        send_frame(sock, ControlFrame(command="handshake_result", payload={"accepted": accepted, "reason": reason}))
        if not accepted:
            # 记录握手失败
            if self.log_service is not None:
                self.log_service.write_runtime(f"握手被拒绝: {reason}")
            sock.close()
            return

        # 握手成功，打开串口并标记连接
        self.open_serial()
        self.mark_connected()
        if self.log_service is not None:
            self.log_service.write_runtime("会话建立，开始双向桥接")
        # 配置 socket keepalive + 超时，及时检测死连接
        from comtocom.network.socket_frames import configure_session_socket
        configure_session_socket(sock)
        # 记录活跃连接，_serial_read_loop 会自动将串口数据转发到此 socket
        self._session_conn = sock
        if self.log_service is not None:
            self.log_service.write_runtime("TCP 会话已建立，等待串口数据...")
        try:
            # 当前线程处理网络→串口方向
            self.run_network_to_serial(sock)
        except (ConnectionError, OSError):
            pass
        finally:
            self.mark_disconnected()
            self._session_conn = None
            sock.close()
            if self.log_service is not None:
                self.log_service.write_runtime("会话结束")

    def _serial_read_loop(self) -> None:
        """后台线程：死循环持续读取真实串口，读到数据后分发给 UI 回调和 TCP 会话。"""
        import time

        while self._running:
            if self.serial_port is None:
                break
            payload = self.serial_port.read(4096)
            if not payload:
                time.sleep(0.001)
                continue
            # 数据日志
            if self.log_service:
                self.log_service.write_data("device_rx", payload)
            # UI 回调（串口收发面板显示）
            if self._on_serial_data:
                self._on_serial_data(payload, "Rx")
            # TCP 转发（Client 已连接时，将串口数据发给服务机）
            if self._session_conn:
                try:
                    from comtocom.network.socket_frames import send_frame
                    from comtocom.protocol.frames import DataFrame
                    send_frame(self._session_conn, DataFrame(direction="device_to_client", payload=payload))
                    if self.log_service:
                        self.log_service.write_runtime(f"TCP→服务机 {len(payload)}B")
                    if self._on_network_data:
                        self._on_network_data(payload, "Tx")
                except (ConnectionError, OSError) as exc:
                    if self.log_service:
                        self.log_service.write_runtime(f"TCP发送失败: {exc}")

    def start_listening(self) -> None:
        """启动 TCP 监听服务并立即打开真实串口。"""
        # 若已有监听在运行，先停止并等待端口释放
        if self._running:
            self.stop()
            import time
            time.sleep(0.1)
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._server_socket.bind(("0.0.0.0", self.config.listen_port))
        except OSError:
            # 端口可能仍被占用，等待后重试一次
            self._server_socket.close()
            import time
            time.sleep(0.5)
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_socket.bind(("0.0.0.0", self.config.listen_port))
        self._listening_port = self._server_socket.getsockname()[1]
        self._server_socket.listen(1)
        self._running = True
        # 启动时立即打开真实串口，供本地调试发送使用
        self.open_serial()
        # 启动串口读取线程，持续轮询串口数据并上报回调
        self._serial_thread = threading.Thread(target=self._serial_read_loop, daemon=True)
        self._serial_thread.start()
        self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._accept_thread.start()

    def _accept_loop(self) -> None:
        """后台线程循环：持续接受客户端连接并触发会话处理。"""
        # 持续接受客户端连接，直到服务停止
        while self._running:
            try:
                # 接受新客户端连接
                conn, _addr = self._server_socket.accept()
            except OSError:
                # 服务端 socket 关闭时退出循环
                break
            except Exception:
                # 捕获其他异常，防止单次连接错误导致整个监听线程退出
                continue
            # 连接生命周期由 handle_session_socket 管理，不在此处关闭
            try:
                self.handle_session_socket(conn)
            except Exception:
                # 单个会话异常不应影响后续连接接受
                pass

    def send_to_serial(self, data: bytes) -> int:
        """手动向真实串口写入数据，返回写入字节数。"""
        if self.serial_port:
            result = self.serial_port.write(data)
            if self._on_serial_data:
                self._on_serial_data(data, "Tx")
            return result
        return 0

    def send_to_network(self, data: bytes) -> None:
        """手动通过 TCP 发送数据给对端。"""
        from comtocom.network.socket_frames import send_frame
        from comtocom.protocol.frames import DataFrame

        if self._session_conn:
            send_frame(self._session_conn, DataFrame(direction="debug_send", payload=data))
            if self._on_network_data:
                self._on_network_data(data, "Tx")

    def stop(self) -> None:
        """停止监听服务：关闭串口、socket 并等待所有线程结束。"""
        self._running = False
        # 关闭活跃会话连接，使会话线程中的 recv_frame 退出
        if self._session_conn:
            try:
                self._session_conn.close()
            except OSError:
                pass
            self._session_conn = None
        # 关闭真实串口，释放端口资源（同时使串口读取线程退出）
        if self.serial_port is not None:
            try:
                self.serial_port.close()
            except OSError:
                pass
            self.serial_port = None
        # 等待串口读取线程退出
        if self._serial_thread and self._serial_thread.is_alive():
            self._serial_thread.join(timeout=2)
            self._serial_thread = None
        # 关闭服务端 socket，中断 accept 阻塞
        if self._server_socket:
            try:
                # shutdown 强制中断 accept() 阻塞，确保线程立即退出
                self._server_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None
        # 等待接受线程安全退出
        if self._accept_thread and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=2)
        self.mark_disconnected()
