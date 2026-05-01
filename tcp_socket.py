from __future__ import annotations
import ast
import logging as l
from pathlib import Path
import sys
import numpy as np

# Forward referencing
from typing import TYPE_CHECKING, List

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QAbstractSocket as qas, QHostAddress, QTcpSocket
from PySide6.QtWidgets import QWidget

if TYPE_CHECKING:
    # import os
    # sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) #noqa
    from advacam_interface import AdvacamMedipix3Interface


class TCP_Socket(QWidget):
    """ NOTE: Seems to rely on relatively new (3.10+) dependencies effectively """
    logger: l.Logger
    TCP_HOST = QHostAddress.SpecialAddress.LocalHost
    TCP_SEND_TO_PORT = 26969
    socket = QTcpSocket()
    last_message: str = ""
    # NOTE: using a FORWARD REFERENCE, see "PEP 484 - Type Hints" or https://stackoverflow.com/questions/39740632/python-type-hinting-without-cyclic-imports
    parent: AdvacamMedipix3Interface
    timer: QTimer

    first_attempt: bool = True
    END_MESSAGE_CHAR: str = '\x00'
    VALUE_SEPARATION_CHAR: str = ';'

    def __init__(self, logger: l.Logger, interface: AdvacamMedipix3Interface, parent=None) -> None:
        self.logger = logger
        self.logger.debug("Constructor called - TCP_Socket")
        self.parent = interface
        super().__init__(parent)
        assert isinstance(self.socket, QTcpSocket)
        self.socket.readyRead.connect(self.on_read_data)
        self.socket.connected.connect(self.on_connected)
        self.socket.disconnected.connect(self.on_disconnected)
        # self.socket.errorOccurred.connect(self.on_error)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.connect_to_server)
        self.timer.start(100)  # ms
        # self.connect_to_server()

    def on_disconnected(self) -> None:
        self.logger.warning("disconnected, try to reconnect forever")
        # try:
        #     self.socket.abort()
        # except Exception as e:
        #     self.logger.error(f"When disconnecting, the socket could not be aborted, error: {e}")

        # Try to reconnect again
        self.first_attempt = True
        self.timer.start()
        # self.connect_to_server()

    def on_error(self, error) -> None:
        """ CANNOT reconnect on error: 
        https://bugreports.qt.io/browse/QTBUG-18082?focusedCommentId=170619&page=com.atlassian.jira.plugin.system.issuetabpanels%3Acomment-tabpanel#comment-170619 """
        self.logger.critical("error")
        if error == qas.SocketError.ConnectionRefusedError:
            self.logger.critical(
                'Unable to send data to port: "{}"'.format(
                    self.TCP_SEND_TO_PORT
                )
            )
        else:
            self.logger.critical(f"Error: {error}")

    def on_connected(self) -> None:
        is_socket_open = self.socket.isOpen()
        if is_socket_open:
            self.logger.debug(
                f"Advacam application connected = {self.socket.isOpen()}")
        else:
            self.logger.error(
                f"Advacam application connected = {self.socket.isOpen()}")

        # Summarise the attempt, stop trying to reconnect
        state = self.socket.state()
        if state == qas.SocketState.ConnectedState:
            self.logger.info(
                f"Connected to server at {self.TCP_HOST}:{self.TCP_SEND_TO_PORT}")
            self.timer.stop()
        elif state == qas.SocketState.UnconnectedState:
            raise ConnectionError("Somehow connected then became unconnected very rapidly")
        else:
            raise ConnectionError(
                f"Did not actually connect to the server after connecting somehow: state = {state}")

    def connect_to_server(self) -> None:
        state = self.socket.state()
        if state not in [qas.SocketState.ConnectedState, qas.SocketState.ConnectingState]:
            try:
                self.socket.connectToHost(
                    self.TCP_HOST, self.TCP_SEND_TO_PORT)
            except Exception as e:
                self.logger.critical(f"Tried to reconnect, could not: {e}")
        else:
            if self.first_attempt:
                self.logger.warning(f"Trying to connect when connected/connecting: {state}")
                self.first_attempt = False

    def send_message(self, _msg: str) -> None:
        # self.connect_to_server()
        # self.logger.critical("Sending:", _msg)
        ucmd = str.encode(_msg, "utf-8")
        # self.logger.critical("Sending (encoded):", _msg)
        try:
            self.socket.write(ucmd)
            self.socket.flush()
            self.logger.debug(f"Sent (unencoded): {_msg}")
        except Exception as e:
            self.logger.error(
                f"Could not send a message, connected state = {self.socket.state()}, exception = {e}")

    def __del__(self) -> None:
        try:
            if isinstance(self.socket, QTcpSocket):
                # self.socket.disconnected.deleteLater()
                if self.socket.isOpen():
                    self.socket.disconnectFromHost()
        except Exception as e:
            """ Mainly because of this message that I do not care about:
            RuntimeError: Internal C++ object (PySide6.QtNetwork.QTcpSocket) already deleted. """
            if "Internal C++ object (PySide6.QtNetwork.QTcpSocket) already deleted" not in str(e):
                self.logger.error(
                    f"Exception when trying to delete this object and disconnect from the socket, exception = {e}")
                raise e

    def on_read_data(self) -> None:
        msg_bytes = self.socket.readAll()
        data = str(msg_bytes.data(), encoding="utf-8")
        # These can be multiple messages or one, depends on the client behaviour
        # Messages will be separated by (NUL) characters or whatever is specified
        self.logger.debug(f"Reading data: {data}")
        self.last_message = data

        # NOTE: Using the string in msg pattern because messages can
        #   and do arrive smashed together sometimes
        for msg in data.split(self.END_MESSAGE_CHAR):
            split_msg = msg.split(self.VALUE_SEPARATION_CHAR)
            self.logger.info(f"Received message: {split_msg}")

            if "set_exposure_time_s" in msg:
                exposure_time_s: float = float(split_msg[-1])
                self.logger.info(
                    f"Setting exposure time to: {exposure_time_s} s")
                self.parent.set_exposure_time_s(exposure_time_s)

            elif "set_n_triggers" in msg:
                n_triggers: int = int(split_msg[-1])
                self.logger.info(f"Setting N triggers to: {n_triggers}")
                self.parent.set_n_triggers(n_triggers)

            elif "set_save_path" in msg:
                save_path: str = split_msg[-1]
                self.logger.info(f"Setting save path to: {save_path}")
                self.parent.set_save_path(save_path)

            elif "start_acquisition" in msg:
                img_set = int(split_msg[1])
                filename_postfix = str(split_msg[2])
                # filename_ext = str(split_msg[3]) #  | NOT USED {filename_ext} | NOT USED save_single_frames={save_single_frames}
                # save_single_frames = bool(split_msg[4] == "True")
                continuous_acquisition: bool = bool(split_msg[3] == "True")
                n_super_acq_str_current: str = str(split_msg[4])
                b_write_scan_settings_json: bool = bool(split_msg[5] == "True")
                sense_temperatures_and_bias: bool = bool(split_msg[6] == "True")

                self.logger.debug(f"msg = {msg} \nsplit_msg = {split_msg}")
                self.logger.info(
                    f"START ACQ., {img_set} | " + 
                    f"{filename_postfix} | " +
                    f"continuous_acquisition={continuous_acquisition} | " +
                    f"n_super_acq_str_current={n_super_acq_str_current} | " +
                    f"b_write_scan_settings_json={b_write_scan_settings_json} | " +
                    f"sense_temperatures_and_bias={sense_temperatures_and_bias}"
                )

                success = self.parent.start_acquisition(
                    img_set,
                    filename_postfix,
                    preview=False,
                    continuous_acquisition=continuous_acquisition,
                    n_super_acq_str_current=n_super_acq_str_current,
                    b_write_scan_settings_json=b_write_scan_settings_json,
                    sense_temperatures_and_bias=sense_temperatures_and_bias,
                    use_callbacks=True)

                # """ NOTE Could probably make this clever with signals and slots """
                # self.logger.warning("TESTING | send_message(is_acquisition_running;False)")
                self.send_message("is_acquisition_running;False")

                self.logger.info(
                    f"END ACQ., {img_set} | {filename_postfix} | " +
                    f"success = {success}")

            elif "set_DAC_all_chips" in msg:
                n_chips = int(split_msg[1])
                dac_values_str = str(split_msg[2])
                dac_values: List[int] = []
                self.logger.info(f"set_DAC_all_chips dac_values = {dac_values_str} | n_chips = {n_chips}")
                for v in dac_values_str.split(";"):
                    if v != '':
                        dac_values.append(int(v))

                assert len(dac_values) == 2 or len(
                    dac_values) == 8, (f"We do not own combinations other than these... len(dac_values) = {len(dac_values)}, {dac_values}")
                assert n_chips == 4 or n_chips == 10, (
                    f"We do not own combinations other than these... n_chips = {n_chips}")

                self.parent.set_DAC_all_chips(dac_values)
                self.logger.info(f"set_DAC_all_chips dac_values = {dac_values} | n_chips = {n_chips} - DONE")

            elif "set_DAC_chip_th" in msg:
                chip_index = int(split_msg[1])
                threshold_idx = int(split_msg[2])
                DAC_value = int(split_msg[3])

                assert chip_index >= 0 and chip_index < 10, (chip_index)
                assert threshold_idx >= 0 and threshold_idx < 2, (threshold_idx)
                assert DAC_value >= 0 and DAC_value < 512, (DAC_value)

                self.parent.set_DAC_chip_th(chip_index, threshold_idx, DAC_value)

                self.logger.info("update_internal_DACs_lists running")
                self.parent.get_all_th_DACS(0)
                self.parent.get_all_th_DACS(1)

                self.logger.info(
                    f"set_DAC_chip_th chip_index = {chip_index} | threshold_idx = {threshold_idx} | DAC_value = {DAC_value} - DONE")

            elif "set_keV_all_chips_per_th" in msg:
                n_chips = int(split_msg[1])
                keV = float(split_msg[2])
                threshold_idx = int(split_msg[3])

                self.logger.debug(
                    f"set_keV_all_chips_per_th keV = {keV} | threshold_idx = {threshold_idx} | n_chips = {n_chips}")

                assert keV > 0. and keV < 200., (f"Really??? Requested = {keV} keV")
                assert n_chips == 4 or n_chips == 10, (
                    f"We do not own combinations other than these... n_chips = {n_chips}")

                self.parent.set_keV_all_chips(keV, threshold_idx)

                self.logger.info("update_internal_DACs_lists running")
                self.parent.get_all_th_DACS(0)
                self.parent.get_all_th_DACS(1)

                self.logger.info(
                    f"set_keV_all_chips_per_th keV = {keV} | threshold_idx = {threshold_idx} | n_chips = {n_chips} - DONE")

            elif "set_CRW_CSM" in msg:
                crw_state = True if split_msg[1] == "True" else False
                csm_state = True if split_msg[2] == "True" else False
                self.logger.info(f"Set Continuous R/W mode to {crw_state}, Charge Summing Mode (CSM) mode = {csm_state}")
                self.parent.set_CRW_CSM_OPM(CRW=crw_state, CSM=csm_state)

            elif "preview" in msg:
                self.logger.info("Start preview")
                # NOTE: non-blocking
                self.parent.preview()

            elif "abort_operation" in msg:
                self.logger.info("Aborting continuous acquisition")
                success = self.parent.abort_operation()
                self.logger.info(f"Aborting continuous acquisition - success = {success}")

            elif "is_acquisition_running" in msg:
                # Mean time = 561 us

                if self.parent.DEVICE is None:
                    acq_state = "Unknown"
                    self.logger.error("Device is None, cannot tell if the acquisition is running")
                else:
                    acq_state = str(self.parent.DEVICE.isAcquisitionRunning())

                self.logger.debug(f"is_acquisition_running = {acq_state}")
                self.send_message(f"is_acquisition_running;{acq_state}")

            elif "restart_pypixet" in msg:
                """ NOTE: Not used, I think it might crash the program also - consider removing """
                self.parent.__del__()
                self.parent.init_pypixet()

            elif "update_internal_DACs_lists" in msg:
                self.logger.info("update_internal_DACs_lists running")
                self.parent.get_all_th_DACS(0)
                self.parent.get_all_th_DACS(1)
            
            elif "do_threshold_scan_th0_keV_SPM" in msg:
                self.logger.debug(f"do_threshold_scan_th0_keV_SPM: msg = {msg}")
                keVs_list: str = split_msg[1]
                keVs_arr = np.asarray(ast.literal_eval(keVs_list), dtype=np.float32)
                exposure_time_s = float(split_msg[2])
                n_triggers = int(split_msg[3])
                output_path = Path(split_msg[4])
                self.logger.info(f"do_threshold_scan_th0_keV_SPM: keVs = {keVs_arr} |  exposure_time_s = {exposure_time_s} | n_triggers = {n_triggers} | output_path = {output_path}")
                success = self.parent.do_threshold_scan_th0_keV_SPM(keVs_arr, exposure_time_s, n_triggers, output_path)
                self.send_message(f"do_threshold_scan_th0_keV_SPM;{success}")
            
            elif "do_threshold_scan_th1_keV_CSM" in msg:
                self.logger.debug(f"do_threshold_scan_th1_keV_CSM: msg = {msg}")
                keVs_list: str = split_msg[1]
                keVs_arr = np.asarray(ast.literal_eval(keVs_list), dtype=np.float32)
                exposure_time_s = float(split_msg[2])
                n_triggers = int(split_msg[3])
                output_path = Path(split_msg[4])
                self.logger.info(f"do_threshold_scan_th1_keV_CSM: keVs = {keVs_arr} |  exposure_time_s = {exposure_time_s} | n_triggers = {n_triggers} | output_path = {output_path}")
                success = self.parent.do_threshold_scan_th1_keV_CSM(keVs_arr, exposure_time_s, n_triggers, output_path)
                self.send_message(f"do_threshold_scan_th1_keV_CSM;{success}")

            else:
                if msg != '':
                    raise Exception(f"FUUUUUUUUUUUUUUUUUU: {msg}")


if __name__ == "__main__":
    logger = l.getLogger(__name__)
    l.basicConfig(level=l.INFO)
    logger.critical(
        "See tcp_socket_test.py for a relevant test for this file in combination with the client, testing this on it's own is not really useful.")
    sys.exit(1)
