import logging as l
import random
import sys
from time import sleep

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QTcpSocket, QHostAddress, QAbstractSocket
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QComboBox,
    QWidget,
)


class TCPSocketTest(QWidget):
    logger: l.Logger
    TCP_HOST = QHostAddress.SpecialAddress.LocalHost
    TCP_SEND_TO_PORT = 26969
    socket = QTcpSocket()
    last_message: str = ""

    def __init__(self, logger, parent=None) -> None:
        self.logger = logger
        self.logger.critical("INIT")
        super().__init__(parent)
        self.socket.connectToHost(self.TCP_HOST, self.TCP_SEND_TO_PORT)
        self.socket.readyRead.connect(self.slotReadData)
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        # self.pSocket.errorOccurred.connect(self.on_error)

        # self.timer = QTimer(self)
        # self.timer.timeout.connect(self.send_message)
        # self.timer.start(50)
        self.connect_to_server()

    def on_connected(self) -> None:
        self.logger.critical(f"Connected! is socket open: {self.socket.isOpen()}")

        # Start the spam chain
        self.send_message()

    def on_disconnected(self) -> None:
        self.logger.critical("disconnected, try to reconnect forever")
        self.socket = QTcpSocket()
        # self.timer.stop()
        self.connect_to_server()

    def on_error(self, error) -> None:
        self.logger.critical("error")
        if error == QAbstractSocket.SocketError.ConnectionRefusedError:
            self.logger.critical(
                'Unable to send data to port: "{}"'.format(
                    self.TCP_SEND_TO_PORT
                )
            )
        self.connect_to_server()

    def connect_to_server(self) -> None:
        while self.socket.state() not in [QAbstractSocket.SocketState.ConnectedState, QAbstractSocket.SocketState.ConnectingState]:
            try:
                self.socket.connectToHost(
                    self.TCP_HOST, self.TCP_SEND_TO_PORT)
            except Exception as e:
                self.logger.critical(f"Tried to reconnect, could not: {e}")

    def send_message(self) -> None:
        # self.connect_to_server()

        # self.logger.critical("on connected")
        cmds = ["START", "HI", "END"]
        cmd = random.choice(cmds)
        # self.logger.critical("Sending:", cmd)
        ucmd = str.encode(cmd, "utf-8")
        self.logger.critical("Sending: %s", cmd)
        try:
            if self.socket.state() == QAbstractSocket.SocketState.ConnectedState:
                self.socket.write(ucmd)
                self.socket.flush()
            else:
                self.logger.error(f"Not actually connected, state = {self.socket.state()}")
        except Exception as e:
            self.logger.error(e)
            pass

    def __del__(self) -> None:
        self.socket.disconnectFromHost()

    def slotReadData(self) -> None:
        msg_bytes = self.socket.readAll()
        msg = str(msg_bytes.data(), encoding="utf-8")
        self.logger.critical(f"Reading data: {msg}")
        self.last_message = msg

        # Sustain the spam chain - reply to every message
        self.send_message()


if __name__ == "__main__":
    logger: l.Logger = l.getLogger(__name__)
    app = QApplication(sys.argv)
    widget = TCPSocketTest(logger)
    widget.setFixedWidth(300)
    widget.setWindowTitle("QTCPSocket test")
    layout = QHBoxLayout()
    combobox = QComboBox()
    combobox.addItems(["Responsiveness test:", "scroll between",
                      "these to check", "it is still processing events"],)
    layout.addWidget(combobox)
    widget.setLayout(layout)
    widget.show()
    widget.send_message()
    sys.exit(app.exec())
