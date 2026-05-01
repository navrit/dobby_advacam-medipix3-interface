import logging as l
import sys

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QTcpServer, QHostAddress
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QComboBox,
    QWidget,
)


class TCPServerTest(QWidget):
    logger: l.Logger
    TCP_LISTEN_TO_PORT = 26969
    server = QTcpServer()

    def __init__(self, logger, parent=None) -> None:
        self.logger = logger
        super().__init__(parent)
        self.server.newConnection.connect(self.on_new_connection)
        self.StartServer()

    def on_new_connection(self) -> None:
        while self.server.hasPendingConnections():
            self.logger.critical("Incoming Connection...")
            self.client = TCPClient(self.logger)
            self.client.SetSocket(self.server.nextPendingConnection())

    def StartServer(self) -> None:
        if self.server.listen(
            QHostAddress.SpecialAddress.LocalHost, self.TCP_LISTEN_TO_PORT
        ):
            self.logger.critical(
                "Server is listening on port: {}".format(
                    self.TCP_LISTEN_TO_PORT
                )
            )
        else:
            self.logger.critical("Server couldn't wake up")


class TCPClient(QObject):
    logger: l.Logger

    def __init__(self, logger) -> None:
        self.logger = logger
        self.logger.critical("INIT client")

    def SetSocket(self, socket) -> None:
        self.socket = socket
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        self.socket.readyRead.connect(self.on_readyRead)
        self.logger.critical(
            f"Client connected from IP {self.socket.peerAddress().toString()}"
        )

    def on_connected(self) -> None:
        self.logger.critical("Client connected")

    def on_disconnected(self) -> None:
        self.logger.critical("Client disconnected")

    def on_readyRead(self) -> None:
        msg_raw = self.socket.readAll()
        msg_str = str(msg_raw.data(), encoding="utf-8")
        self.logger.critical(msg_str)
        self.socket.write(msg_raw)


if __name__ == "__main__":
    logger: l.Logger = l.getLogger(__name__)
    app = QApplication(sys.argv)
    widget = TCPServerTest(logger)
    widget.setFixedWidth(300)
    widget.setWindowTitle("QTCPServer test")
    layout = QHBoxLayout()
    combobox = QComboBox()
    combobox.addItems(["Responsiveness test:", "scroll between",
                      "these to check", "it is still processing events"],)
    layout.addWidget(combobox)
    widget.setLayout(layout)
    widget.show()
    sys.exit(app.exec())
