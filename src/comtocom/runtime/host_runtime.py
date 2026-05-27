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

    def __init__(self, config: HostServiceConfig, serial_factory: Callable[[HostServiceConfig], Any]):
        """初始化 Host 运行时，保存配置并创建会话策略对象。"""
        self.config = config
        self.serial_factory = serial_factory
        self.policy = HostSessionPolicy(config)
        self.serial_port = None
        self._server_socket: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._session_conn: socket.socket | None = None
        self._running = False
        self._listening_port: int = 0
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
        """持续从 socket 接收数据帧并写入串口，直到连接断开或服务停止。"""
        from comtocom.network.socket_frames import recv_frame
        from comtocom.protocol.frames import DataFrame
        from comtocom.runtime.bridge_worker import bridge_network_to_serial

        while self._running:
            # 接收网络数据帧
            frame = recv_frame(sock)
            if isinstance(frame, DataFrame):
                # 将数据帧载荷写入串口
                bridge_network_to_serial(frame, self.serial_port, self.log_service)

    def run_serial_to_network(self, sock) -> None:
        """持续从串口读取数据并封装为数据帧发送到 socket，直到读取为空或异常。"""
        from comtocom.runtime.bridge_worker import bridge_serial_to_network

        while self._running:
            # 从串口读取数据并发送到网络
            written = bridge_serial_to_network(sock, self.serial_port, "device_to_client", self.log_service)
            if written == 0:
                # 串口无数据，退出循环
                break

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
        # 记录会话建立
        if self.log_service is not None:
            self.log_service.write_runtime("会话建立，开始双向桥接")
        self._session_conn = sock
        serial_thread = None
        try:
            # 启动串口→网络方向的后台线程
            serial_thread = threading.Thread(target=self.run_serial_to_network, args=(sock,), daemon=True)
            serial_thread.start()
            # 当前线程处理网络→串口方向
            self.run_network_to_serial(sock)
        except (ConnectionError, OSError):
            pass
        finally:
            # 等待串口线程退出
            if serial_thread is not None:
                serial_thread.join(timeout=2)
            # 清理会话状态
            self.mark_disconnected()
            self._session_conn = None
            sock.close()
            # 记录会话结束
            if self.log_service is not None:
                self.log_service.write_runtime("会话结束")

    def start_listening(self) -> None:
        """启动 TCP 监听服务，在后台线程中接受客户端连接。"""
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind(("0.0.0.0", self.config.listen_port))
        self._listening_port = self._server_socket.getsockname()[1]
        self._server_socket.listen(1)
        self._running = True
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

    def stop(self) -> None:
        """停止监听服务：关闭 socket 并等待接受线程结束。"""
        self._running = False
        # 关闭活跃会话连接，使会话线程中的 recv_frame 退出
        if self._session_conn:
            try:
                self._session_conn.close()
            except OSError:
                pass
            self._session_conn = None
        # 关闭服务端 socket，中断 accept 阻塞
        if self._server_socket:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None
        # 等待接受线程安全退出
        if self._accept_thread and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=2)
        self.mark_disconnected()
