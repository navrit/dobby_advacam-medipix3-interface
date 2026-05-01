r""" Testing the communication between AdvacamTcpInterface and TCP_Socket 

cd C:\Software\Navrit\dobby\dobby\detectors\advacam_medipix3\tcp_socket_tests\
conda deactivate && conda activate pixetpro
python .\receiver.py
"""

import logging as l
import sys

from detectors.advacam_medipix3.advacam_interface import (
    AdvacamMedipix3Interface,
    TCP_Socket,
)
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
)


class SenderTest(QWidget):
    logger: l.Logger
    socket: TCP_Socket

    def __init__(self, logger: l.Logger, parent=None):
        self.logger = logger
        super().__init__(parent)

        interface = AdvacamMedipix3Interface(logger)
        self.socket = interface.tcp_socket


if __name__ == "__main__":
    logger = l.getLogger(__name__)
    l.basicConfig(level=l.DEBUG)
    logger.critical("RECEIVER 3.7")

    # (pixetpro) python .\tcp_socket.py

    app = QApplication(sys.argv)

    widget = SenderTest(logger)
    widget.setFixedWidth(300)
    widget.setWindowTitle("Receiver test")
    # layout = QHBoxLayout()
    # widget.setLayout(layout)
    widget.show()

    sys.exit(app.exec())
