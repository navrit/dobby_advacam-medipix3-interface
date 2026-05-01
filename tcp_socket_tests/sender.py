r""" Testing the communication between AdvacamTcpInterface and TCP_Socket 

cd C:\Software\Navrit\dobby\dobby\detectors\advacam_medipix3\tcp_socket_tests\
conda deactivate && ..\..\..\..\env\Scripts\Activate.ps1
python .\sender.py
"""

import logging as l
import sys
import time
from typing import Optional

from detectors.advacam_medipix3.advacam_tcp_client_interface_and_worker import (
    AdvacamTcpClient,
    AdvacamTcpInterface,
)
from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QHostAddress, QTcpServer
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
)


class StrippedDownAdvacamTCPInterface(QObject):
    logger: l.Logger
    TCP_LISTEN_TO_PORT = 26969
    client: Optional[AdvacamTcpClient] = None
    server = QTcpServer()
    acquisition_running_signal = Signal(bool)
    message_signal = Signal(str)

    MESSAGE_new_connection = "New connection :)"

    ERROR_client_does_not_exist = "ERR | Client does not exist (was None)"
    ERROR_preview_fail_client_not_connected = "ERR | Could not start preview because the client is not connected, current state = "
    ERROR_tried_to_request_preview_window = "ERR | Tried to request a preview window, error = "

    def __init__(self, logger, parent=None) -> None:
        self.logger = logger
        super().__init__(parent)
        self.server.newConnection.connect(self.on_new_connection)
        success = self.start_server()
        self.logger.debug(f"Initialised AdvacamTcpInterface Server, success = {success}")

    def start_server(self) -> bool:
        if self.server.listen(
            QHostAddress.SpecialAddress.LocalHost, self.TCP_LISTEN_TO_PORT
        ):
            self.logger.info(
                "Server is listening on port: {}".format(
                    self.TCP_LISTEN_TO_PORT
                )
            )
            return True
        else:
            self.logger.critical(f"Advacam TCP interface could not bind to localhost:{self.TCP_LISTEN_TO_PORT}")
            return False

    def on_new_connection(self) -> None:
        while self.server.hasPendingConnections():
            self.client = AdvacamTcpClient(self.logger)
            self.client.set_socket(self.server.nextPendingConnection())
            self.client.socket.errorOccurred.connect(self.handle_error)

            self.message_signal.emit(self.MESSAGE_new_connection)

    def handle_error(self, socket_error):
        self.logger.error(f"Socket error occurred, message: {socket_error}")
        if self.client is not None:
            self.logger.error(f"Socket error occurred, error string: {self.client.socket.errorString()}")

    # def send_message(self, message):
    #     bytes_to_send = message.encode(
    #         encoding="utf-8", errors="strict")
    #     self.logger.debug(
    #         f"Sending some bytes: {bytes_to_send.decode()}")

    #     if self.client is not None:
    #         self.client.socket.write(bytes_to_send)
    #         """ NOTE: non-blocking socket writing for GUI responsiveness,
    #         therefore we need message end characters, I'm using a NUL char because I
    #         am very special (and I like Linux).
    #         """
    #         self.client.socket.flush()
    #     else:
    #         raise Exception("FUUU")


class SenderTest(QWidget):
    logger: l.Logger
    interface: AdvacamTcpInterface  # StrippedDownAdvacamTCPInterface

    def __init__(self, logger: l.Logger, parent=None):
        self.logger = logger
        super().__init__(parent)
        self.interface = AdvacamTcpInterface(logger, parent=app)
        self.interface.message_signal.connect(self.handle_message)

    def handle_message(self, msg: str) -> None:
        if self.interface.MESSAGE_new_connection in msg:
            logger.info("New connection, let us send a response now!")
            success = self.interface.set_exposure_time_s(0.2)
            logger.info(f"Success = {success}")
            success = self.interface.set_n_triggers(5)
            logger.info(f"Success = {success}")
            # Overwriting/ignoring the N triggers set here with the Cont. R/W setting below

            logger.info(f"Is acq. running? = {self.interface.is_acquisition_running()}")

            success = self.interface.start_acquisition(
                img_set=69,
                filename_postfix="TEST",
                continuous_acquisition=True,
                b_write_scan_settings_json=False)

            time.sleep(2.0)

            logger.info("Requesting preview")
            self.interface.request_preview()

            logger.info(f"Is acq. running? = {self.interface.is_acquisition_running()}")

            # self.interface.send_message("TEST")
        else:
            logger.info(f"Unhandled message: {msg}")


if __name__ == "__main__":
    logger = l.getLogger(__name__)
    l.basicConfig(level=l.DEBUG)
    logger.critical("SENDER 3.10 - binds ")

    # (base) python .\tcp_socket.py

    app = QApplication(sys.argv)

    widget = SenderTest(logger)
    widget.setFixedWidth(300)
    widget.setWindowTitle("Sender test")
    # layout = QHBoxLayout()
    # widget.setLayout(layout)
    widget.show()
    # widget.send_message()

    sys.exit(app.exec())
