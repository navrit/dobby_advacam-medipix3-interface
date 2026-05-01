import json
import logging
import os
import signal
import socket
import sys
import time
from datetime import datetime
from math import floor
from pathlib import Path
from typing import Any, List, Optional, Sequence, Union
import coloredlogs
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.figure import Figure
import traceback

from PySide6.QtCore import QMutex, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QPlainTextEdit,
    QStyle,
    QVBoxLayout,
    QWidget,
)

matplotlib.use("Qt5Agg")  # Qt5Agg -> PyQt5? - QtAgg -> Requires PyQt6, PySide6, PyQt5 or PySide2


from tcp_socket import TCP_Socket
from acquisition_common_submodule import scan_settings_json as SSJ  # noqa

# sys.path.append(os.path.join(Path(__file__).parent.resolve(), "pixetpro_py"))
# from pixetpro_py import pypixet
sys.path.append(r"C:\Program Files\PIXet Pro")  # noqa # Do check the folder exists before freaking out about import errors...
import pypixet  # type:ignore # noqa

""" NOTE: Come back to this if we want extra speeeeeeed """
# from dobby.detectors.advacam_medipix3.related_tests.save_integers_to_file import save_integers_to_file


class AdvacamMedipix3Window(QWidget):
    logger: logging.Logger = logging.Logger(__name__)
    plain_text_edit: QPlainTextEdit

    def __init__(self, app: QApplication, logger: Optional[logging.Logger] = None) -> None:
        if logger is not None:
            self.logger = logger
        super().__init__()
        self.logger.debug("Constructor called - AdvacamMedipix3Window")

        self.setWindowTitle("Dobby Advacam Medipix3 interface")
        rect_screen = app.primaryScreen().availableGeometry()
        self.setGeometry(
            QStyle.alignedRect(
                Qt.LayoutDirection.LeftToRight,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                QSize(600, 250),
                rect_screen,
            )
        )
        self.setWindowFlag(Qt.WindowType.Window)

        self.main_layout = QVBoxLayout(self)
        self.plain_text_edit = QPlainTextEdit(self)
        self.main_layout.addWidget(self.plain_text_edit)
        self.setLayout(self.main_layout)
        self.append_text_box("Initialising...")

        self.show()
        self.activateWindow()
        self.raise_()

    def __del__(self):
        self.logger.debug("Destructor called - AdvacamMedipix3Window")

    def append_text_box(self, message: str):
        assert self.plain_text_edit is not None
        assert isinstance(self.plain_text_edit, QPlainTextEdit)

        time_now = datetime.now().strftime("%H:%M:%S")

        # Colour code error messages
        if "ERR | " in message:
            colour = "red"
        else:
            colour = "white"

        self.plain_text_edit.appendHtml(
            f"<font color='{colour}'><{colour}>{time_now}: {message}</font>"
        )


class AdvacamMedipix3Interface:
    """Currently limited to python 3.7 only because of the available Windows PyPIXet version.
    switch/case statements and pipes are not supported in this file at least..."""

    logger: logging.Logger = logging.Logger(__name__)

    DEVICE: Optional[Any] = None
    PIXET: Optional[Any] = None
    DETECTOR_FULL_NAME: str = 'WidePIX C08-W0686-10' # OLD: 'WidePIX B09-W0652-10' - OLD OLD:'WidePIX D05-W0652-10' - OLD OLD OLD : 'B09-W0652-10'
    # NOTE: OPM is defined in init_pypixet()

    PORT: int = 26969  # The port used by the server
    HOST = "localhost"  # The server's hostname or IP address

    n_chips: int = int(10)
    n_counters: int = 2
    n_triggers: Optional[int] = None
    exposure_time_s: Optional[float] = None
    prefix: Optional[str] = None
    last_file_saved: Optional[str] = None
    save_single_frames: bool = True
    selected_counter: int = 0  # 0 = SPM 1CH, 1 = CSM, 2 = SPM 2CH

    acq_mutex = QMutex()

    keV_list: List[float] = [-1.0] * n_counters
    actual_dacs_list: List[List[int]] = [
        [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1],
        [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1],
    ]
    actual_DACs_th0: Sequence[Union[int, float]] = [
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
    ]
    actual_DACs_th1: Sequence[Union[int, float]] = [
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
    ]

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket: TCP_Socket
    preview_figure: Optional[Figure] = None
    # current_preview_frame: np.ndarray = np.ndarray([])

    frame: Any = None  # Actually a IMpxFrame but I don't know where that actually comes from right now
    D_Y: int = 512
    D_X: int = 1280
    last_frame_thl0: List[int] = [-1] * D_Y * D_X
    last_frame_thl1: List[int] = [-1] * D_Y * D_X
    last_frame_time: float = np.nan
    last_last_frame_time: float = last_frame_time
    global_frame_count: int = 0
    acq_counter: int = -1
    previous_postfix: str = ""
    buffer_frame_count: int = 0
    last_frame_displayed_count: int = 0
    frame_times: List[float] = []
    error_img: np.ndarray = -1 * np.ones((D_Y, D_X))
    image_set: int = 0
    filename_postfix: str = ""
    preview_mode: bool = True
    # Fixed buffer size, 12.21 GB = 5000 (frame_buffer_N) * 512 * 1280 * 32 / 8 / 1024 / 1024 / 1024 / 1024
    frame_buffer_N: int = 1000
    frame_stats_reset_N: int = 100000
    semi_arbitrary_critical_temperature_C: int = 50
    last_error: str = ""

    temperature_C_0: float = -1.0
    temperature_C_1: float = -1.0
    temperature_C_2: float = -1.0
    bias_V: float = -1.0
    leakage_current_uA: float = -1.0

    STOP_ACQ: bool = False
    PREVIEW_VMAX: float = 99.0
    PREVIEW_VMIN: float = 0.01
    OPM: int = -1  # primarily self.PIXET.PX_MPX3_OPM_SPM_1CH, self.PIXET.PX_MPX3_OPM_SPM_2CH - can be others, see SDK Python manual pg. 12 6.5. Constants: Operation modes
    TWO_CH_READOUT_OPMS: List[int] = []
    T0: int = 0

    b_write_scan_settings_json: bool = True

    scan_settings_dict: Union[dict, None] = None
    scan_settings_json_path: Union[Path, str, None] = None
    n_super_acq_str_current: Union[str, None] = None

    window: Optional[AdvacamMedipix3Window] = None

    def __init__(
        self,
        logger: Optional[logging.Logger] = None,
        window: Optional[AdvacamMedipix3Window] = None,
    ) -> None:
        if logger is not None:
            self.logger = logger
        self.logger.debug("Constructor called - AdvacamMedipix3Interface")

        self.window = window

        os.environ["QT_FATAL_WARNINGS"] = "0"  # Disable QT warnings being fatal - crashes app otherwise

        try:
            self.set_maximum_priority()
            self.init_pypixet()
        except Exception as e:
            traceback.print_exc()  # logged if console present

            with open("error.log", "w") as f:
                traceback.print_exc(file=f)

            self.logger.error(
                "Could not initialise the ADVACAM Medipix3 interface object"
                + f" for some reason!\nReason = {e}"
            )
            raise e

        self.start_client(self.logger)

    def __del__(self) -> None:
        self.logger.debug("Destructor called - AdvacamMedipix3Interface")
        self.logger.info("Shutting down interface - AdvacamMedipix3Interface")

        if self.PIXET is not None:
            self.PIXET.exitPixet()  # save settings, correct stop devices and core exit
            self.logger.info("Exiting Pixet pro...")
        if self.DEVICE is not None:
            
            T0 = time.perf_counter_ns()
            full_name = self.DEVICE.fullName()
            self.wait_for_command_to_finish_and_check_error("fullName()", T0)
            self.logger.info(f"{full_name} device disconnected...")
            try:
                self.sense_temperatures_and_bias(exit_on_too_hot=False)
            except Exception:
                pass
        
        pypixet.exit()

    def append_text_box(self, msg: str):
        if isinstance(self.window, AdvacamMedipix3Window):
            self.window.append_text_box(msg)
        else:
            # self.logger.debug(f"Could not update window text label because self.window was not AdvacamMedipix3Window | msg = {msg}")
            pass

    def init_pypixet(self) -> None:
        """Initialise pixet core"""

        msg = "Loading PIXet..."
        self.logger.info(msg)
        self.append_text_box(msg)

        pypixet.start()  # Starting the python pixet
        self.PIXET = pypixet.pixet  # Initialising pixet
        assert self.PIXET is not None, self.PIXET
        self.logger.critical(f"PIXET version: {self.PIXET.pixetVersion()}\nAPI version: {self.PIXET.pixetAPIVersion()}\nconfig directory: {self.PIXET.configsDir()}\nappDataDir: {self.PIXET.appDataDir()}\nappDir: {self.PIXET.appDir()}")
        
        gain_mode = self.PIXET.PX_MPX3_GAIN_HIGH
        counter_depth = 2

        devices_avail: List[Any] = self.PIXET.devicesByType(
            self.PIXET.PX_DEVTYPE_MPX3
        )  # Get the MPX3 devices connected
        if devices_avail == []:
            raise ConnectionError(
                "Cannot find any devices\n 1. The detector is powered off\n 2. PIXet could be open\n 3. Another program is connected to the detector"
            )
        self.logger.debug(f"Total devices connected: {len(devices_avail)}")

        for dev in devices_avail:
            if dev is not None and dev.fullName() == self.DETECTOR_FULL_NAME:
                self.logger.debug(f"Connected device: {dev.fullName()}")
                self.DEVICE = dev
                assert self.DEVICE is not None

                self.last_error = self.DEVICE.lastError()
                # if self.last_error != "":
                    # self.logger.error(f"init_pypixet() | Last error = {self.last_error}")

                self.logger.info("Aborting any existing acquisition / operation...")
                T0 = time.perf_counter_ns()
                self.DEVICE.abortOperation()
                self.wait_for_command_to_finish_and_check_error("abortOperation()", T0)

                T0 = time.perf_counter_ns()
                self.DEVICE.resetMedipix()
                self.wait_for_command_to_finish_and_check_error("resetMedipix()", T0, threshold_time_ms=150)

                self.sense_temperatures_and_bias()
            else:
                if dev is not None:
                    self.logger.critical(
                        f"Found a device which IS NOT the requested one...: {dev.fullName()},\
                        the requested one was: {self.DETECTOR_FULL_NAME}"
                    )
                    os._exit(1)
                else:
                    raise Exception("WTF even...")
        assert self.DEVICE is not None, self.DEVICE
        assert self.PIXET is not None, self.PIXET

        T0 = time.perf_counter_ns()
        is_connected: bool = bool(self.DEVICE.isConnected())
        self.wait_for_command_to_finish_and_check_error("isConnected()", T0)
        
        T0 = time.perf_counter_ns()
        is_busy: bool = bool(self.DEVICE.isBusy())
        self.wait_for_command_to_finish_and_check_error("isBusy()", T0)

        T0 = time.perf_counter_ns()
        is_device_locked: bool = bool(self.DEVICE.isDeviceLocked())
        self.wait_for_command_to_finish_and_check_error("isDeviceLocked()", T0)

        assert is_connected is True
        assert is_busy is False
        if is_device_locked:
            self.logger.warning("Device was locked, trying to unlock without force")
            force = False

            T0 = time.perf_counter_ns()
            self.DEVICE.unlockDevice(force)
            self.wait_for_command_to_finish_and_check_error("unlockDevice(force=False)", T0)
            
            T0 = time.perf_counter_ns()
            if bool(self.DEVICE.isDeviceLocked()):
                self.wait_for_command_to_finish_and_check_error("isDeviceLocked()", T0)

                self.logger.warning("Failed to unlock without force, trying with force")
                force = True
                T0 = time.perf_counter_ns()
                self.DEVICE.unlockDevice(force)
                self.wait_for_command_to_finish_and_check_error("unlockDevice(force=True)", T0)
            assert not is_device_locked
            if force:
                self.logger.warning("Successfully unlocked a locked device with FORCE")
            else:
                self.logger.warning(
                    "Successfully unlocked a locked device, NO force used"
                )

        self.logger.info("Setting HIGH gain mode")
        T0 = time.perf_counter_ns()
        self.DEVICE.setGain(gain_mode)
        self.wait_for_command_to_finish_and_check_error(f"setGain({gain_mode})", T0, threshold_time_ms=80) # Max seen 65 ms

        self.logger.info(
            f"Setting counter depth to {counter_depth} (N=2 is 12 bits)"
        )
        T0 = time.perf_counter_ns()
        self.DEVICE.setCounterDepth(counter_depth)
        self.wait_for_command_to_finish_and_check_error(f"setCounterDepth({counter_depth})", T0, threshold_time_ms=50) # Max seen 31 ms

        # NOTE: IMPORTANT
        self.set_CRW_CSM_OPM(CRW=True, CSM=True)

        for idx, E in enumerate(self.keV_list):
            # Let's not try to set non existent thresholds...
            if E > 0 and idx >= 0 and idx < self.n_counters:
                self.logger.warning(
                    f"Setting threshold to {E} keV (according to Advacam's calibration)"
                )
                T0 = time.perf_counter_ns()
                self.DEVICE.setThreshold(
                    self.PIXET.PX_CHIP_ALL, idx, E, self.PIXET.PX_THLFLG_ENERGY
                )
                self.wait_for_command_to_finish_and_check_error(f"setThreshold THL({E})", T0)

        self.register_events(True)

        msg = f"Loading PIXet configuration from {self.PIXET.configsDir()}"
        self.logger.info(msg)
        self.append_text_box(msg)

        # ---- From test script
        # config_path = r"C:\Users\acquisition\AppData\Local\PixetPro\configs\"
        # self.logger.info(f"Loading configuration from path: {config_path}")
        # self.DEVICE.loadConfigFromFile(config_path)
        # self.wait_for...("loadConfigFromFile(config_path)")

        self.TWO_CH_READOUT_OPMS = [
            self.PIXET.PX_MPX3_OPM_SPM_2CH,
            self.PIXET.PX_MPX3_OPM_SPM_2CH_COLOR,
        ]  # NOTE: Maybe PX_MPX3_OPM_CUSTOM also IDFK

        self.append_text_box("Loading PIXet... - DONE")

    def register_events(self, state: bool) -> None:
        assert self.DEVICE is not None, self.DEVICE
        assert self.PIXET is not None, self.PIXET

        if state:
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_FINISHED, 0, self.ACQ_FINISHED
            )
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_SERIE_FINISHED, 0, self.ACQ_SERIE_FINISHED
            )
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_MEAS_FINISHED, 0, self.ACQ_MEAS_FINISHED
            )
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_ABORTING, 0, self.ACQ_ABORTING
            )
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_ABORTED, 0, self.ACQ_ABORTED
            )
            self.DEVICE.registerEvent(
                self.PIXET.PX_EVENT_ACQ_FAILED, 0, self.ACQ_FAILED
            )
        else:
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_FINISHED, 0, self.ACQ_FINISHED
            )
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_SERIE_FINISHED, 0, self.ACQ_SERIE_FINISHED
            )
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_MEAS_FINISHED, 0, self.ACQ_MEAS_FINISHED
            )
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_ABORTING, 0, self.ACQ_ABORTING
            )
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_ABORTED, 0, self.ACQ_ABORTED
            )
            self.DEVICE.unregisterEvent(
                self.PIXET.PX_EVENT_ACQ_FAILED, 0, self.ACQ_FAILED
            )        
 
    def sense_temperatures_and_bias(self, exit_on_too_hot: bool = True):
        """~3-200 ms
        NOTE: Code from SDK Python manual Pg. 18 does not work for IDevMpx3 objects
        """
        assert self.DEVICE is not None
        T0 = time.perf_counter_ns()
        pars = self.DEVICE.parameters()
        self.wait_for_command_to_finish_and_check_error("parameters()", T0)
        T0 = time.perf_counter_ns()
        bias_V = self.DEVICE.biasVoltageSense()
        self.wait_for_command_to_finish_and_check_error("biasVoltageSense()", T0, threshold_time_ms=200) # Max seen 174 ms
        T0 = time.perf_counter_ns()
        leakage_current_uA = self.DEVICE.biasCurrentSense()
        self.wait_for_command_to_finish_and_check_error("biasCurrentSense()", T0, threshold_time_ms=160) # Max seen 138 ms

        self.temperature_C_0 = pars.get("Temperature").getDouble()
        self.temperature_C_1 = float(pars.get("Temp1").getString())
        self.temperature_C_2 = float(pars.get("Temp2").getString())
        self.bias_V = bias_V
        self.leakage_current_uA = leakage_current_uA
        self.logger.info(
            f"TEMPERATURES | T0 {'{:.1f}'.format(self.temperature_C_0)} | T1 {self.temperature_C_1} | T2 {self.temperature_C_2} | {bias_V} V | {leakage_current_uA} uA"
        )

        if leakage_current_uA > 10:
            self.logger.warning(f"\nCHECK LEAKAGE CURRENT: {leakage_current_uA} uA\n")
        elif leakage_current_uA > 100:
            self.logger.error(f"\nSTOPPING - DETECTOR MAY NEED SERVICING / REPLACING - HIGH LEAKAGE CURRENT: {leakage_current_uA} uA\n")
            self.exit_right_now()
        
        if bias_V > 152 or bias_V < 148:
            self.logger.error(f"Unexpected sensor bias voltage: {bias_V} V - FIX IT NOW!")
            self.exit_right_now()

        T = self.semi_arbitrary_critical_temperature_C
        if (
            self.temperature_C_0 > T
            or self.temperature_C_1 > T
            or self.temperature_C_2 > T
        ):
            self.logger.critical("\nDETECTOR IS TOO HOT - FIX IT NOW!!!\n")

            if exit_on_too_hot:
                self.exit_right_now()
                
    def exit_right_now(self):
        try:
            # Windows
            os._exit(1)
        except Exception:
            # Unix
            os.kill(os.getpid(), signal.SIGTERM)

    def set_maximum_priority(self):
        """Set the priority of the process to MAXIMUM - realtime ideally."""

        import sys

        try:
            sys.getwindowsversion()
        except AttributeError:
            isWindows = False
        else:
            isWindows = True

        if isWindows:
            # Based on:
            #   "Recipe 496767: Set Process Priority In Windows" on ActiveState
            #   http://code.activestate.com/recipes/496767/
            import win32api
            import win32con
            import win32process

            pid = win32api.GetCurrentProcessId()
            handle = win32api.OpenProcess(win32con.PROCESS_ALL_ACCESS, True, pid)
            win32process.SetPriorityClass(handle, win32process.REALTIME_PRIORITY_CLASS)
        else:
            self.logger.error("\n\nCHECK PRIORITY SETTING WORKS ON LINUX!!!\n\n")
            import psutil  # type: ignore

            p = psutil.Process(os.getpid())
            p.nice(1)

    def set_counter(self, counter: int) -> None:
        """Set the counter to use for acquisition.
        0 = SPM 1CH, 1 = CSM, 2 = SPM 2CH
        It appears that 2CH CSM i.e. SPMa + CSM read out is possible but is unclear from the documentation so we're skipping that
        """
        assert self.DEVICE is not None
        assert self.PIXET is not None
        assert isinstance(counter, int), f"Counter should be an int! - was {type(counter)}"
        assert counter in [0, 1, 2], f"Counter should be 0, 1 or 2! - was {counter}"
        
        # Get currently selected counter
        T0 = time.perf_counter_ns()
        current_counter = self.DEVICE.selectedCounter()
        self.wait_for_command_to_finish_and_check_error("selectedCounter()", T0)
        self.logger.info(f"Current counter: {current_counter}")

        # Set the counter
        self.logger.info(f"Setting counter to {counter}")
        T0 = time.perf_counter_ns()
        self.DEVICE.setSelectCounter(counter)
        self.wait_for_command_to_finish_and_check_error(f"setSelectCounter({counter})", T0, threshold_time_ms=50)
        
        # Check if it was set correctly, print an error if not
        T0 = time.perf_counter_ns()
        current_counter = self.DEVICE.selectedCounter()
        self.wait_for_command_to_finish_and_check_error("selectedCounter()", T0)
        if current_counter != counter:
            self.logger.error(
                f"Could not set counter to {counter} successfully,\nCurrent counter = {current_counter}")
        
        self.selected_counter = counter

    def set_DiscCsmSpm(self, discCsmSpm: int) -> None:
        """Set the DiscCsmSpm flag to enable CSM or SPM.
        CSM is useable for SRW and CRW apparently - this contradicts my understanding
        """
        assert self.DEVICE is not None
        assert self.PIXET is not None
        assert isinstance(discCsmSpm, int), f"discCsmSpm should be a int! - was {type(discCsmSpm)}"

        self.logger.info(f"Trying to turn DiscCsmSpm to {discCsmSpm}")

        # Get currently selected counter
        T0 = time.perf_counter_ns()
        isDiscCsmSpmEnabled = self.DEVICE.isDiscCsmSpmEnabled()
        self.wait_for_command_to_finish_and_check_error("isDiscCsmSpmEnabled()",T0)
        self.logger.info(f"is DiscCsmSpm Enabled: {isDiscCsmSpmEnabled}")

        # Set DiscCsmSpm
        T0 = time.perf_counter_ns()
        self.DEVICE.setDiscCsmSpm(discCsmSpm)
        self.wait_for_command_to_finish_and_check_error(f"setDiscCsmSpm({discCsmSpm})", T0)

        # Check if it was set correctly, print an error if not
        T0 = time.perf_counter_ns()
        isDiscCsmSpmEnabled: int = self.DEVICE.isDiscCsmSpmEnabled()
        self.wait_for_command_to_finish_and_check_error("isDiscCsmSpmEnabled()", T0)
        if isDiscCsmSpmEnabled != discCsmSpm:
            self.logger.error(
                f"Could not set DiscCsmSpm successfully,\nSet DiscCsmSpm: {discCsmSpm} | actual state = {isDiscCsmSpmEnabled}"
            )
        
    def wait_for_command_to_finish_and_check_error(self, caller: str, T0: int, threshold_time_ms: int = 10, wait: bool = True) -> str:
        """ Should be called after EVERY command that calls DEVICE methods - we have no idea how long they take, it is not documented. """
        assert self.DEVICE is not None
       
        if wait:
            while bool(self.DEVICE.isBusy() or self.DEVICE.isAcquisitionRunning()):
                time.sleep(0.001) # 1 ms
                QApplication.processEvents()
            T1 = time.perf_counter_ns() - T0
            if T1 / 1_000_000 > threshold_time_ms:
                self.logger.warning(
                    f"'{caller}' took more than {threshold_time_ms} ms, this is slow (could be nominal) - time = {T1 / 1_000_000} ms"
                )
        
        # Last error checker
        error_0: str = self.last_error
        error_1: str = self.DEVICE.lastError()
        device_status_text = self.DEVICE.deviceStatusText()
        if error_0 != error_1:
            # 'Acquisition aborted.' with 'No Error' is not actually an error, according to me!
            # We trigger this 'error' every time we do any continuous acquisition and then interrupt it, i.e. every non-open image acquisition currently
            if "Acquisition aborted." in error_1 and "No Error" in device_status_text:
                pass
            else:
                msg = f"ERR | Last error | {caller} | {error_1} | Current status = {device_status_text}"
                self.logger.error(msg)
                self.append_text_box(msg)
        return error_1

    def set_CRW_CSM_OPM(self, CSM: bool, CRW: bool = True, n_counters: int = 1) -> None:
        """ 
        SRW and CRW
        ----------------------------
                COUNTER  DISCCSMSPM
        SPM 1CH     0         0
        SPM 2CH     2         0
        CSM         1         1

        For 200 x 0.05 s runs, 1 repeat:
            CRW
            -----
            SPM 1CH = +0.2s | SAME
            SPM 2CH = N/A   | SAME
            CSM     = +0.3s | SAME (CNT 1 DISC 1)

            SRW
            -----
            SPM 1CH = +0.2s | SAME
            SPM 2CH = +4.1s | +0.4s
            CSM     = +2.2s | SAME
        
        NOTE: Come back to implementing SPM 2CH, we are not using it 
            because it's that slow currently. Maybe it's useful later?
        """
        assert self.DEVICE is not None
        assert self.PIXET is not None
        assert isinstance(CRW, bool), f"CRW should be a boolean! - was {type(CRW)}"
        assert isinstance(CSM, bool), f"CSM should be a boolean! - was {type(CSM)}"

        if CRW:
            n_counters = 1
        
        if CSM:
            self.logger.warning("Manual override, CRW is True because CSM is True. Advacam's read out system supports this.")
            CRW = True

            # CSM mode (CRW or SRW)
            self.set_counter(1)
            self.set_DiscCsmSpm(1)
            self.OPM = self.PIXET.PX_MPX3_OPM_CSM
            OPM_label = "CSM"
        else:
            # SPM 1CH or 2CH mode (CRW or SRW)

            if n_counters == 1:
                self.set_counter(0)
                self.OPM = self.PIXET.PX_MPX3_OPM_SPM_1CH
                OPM_label = "SPM_1CH"
            elif n_counters == 2:
                self.set_counter(2)
                self.OPM = self.PIXET.PX_MPX3_OPM_SPM_2CH
                OPM_label = "SPM_2CH"
            self.set_DiscCsmSpm(0)

        
        self.logger.info(f"Setting OPM to: {self.OPM} = {OPM_label}")
        T0 = time.perf_counter_ns()
        self.DEVICE.setOperationMode(self.OPM)
        self.wait_for_command_to_finish_and_check_error(f"setOperationMode({self.OPM})", T0, threshold_time_ms=300) # Max seen 249 ms

        T0 = time.perf_counter_ns()
        self.DEVICE.setContinuousReadWrite(CRW)
        self.wait_for_command_to_finish_and_check_error(f"setContinuousReadWrite({CRW})", T0)

        T0 = time.perf_counter_ns()
        actual_state = bool(self.DEVICE.isContinuousReadWriteEnabled())
        self.wait_for_command_to_finish_and_check_error("isContinuousReadWriteEnabled()", T0)

        self.logger.info(
            f"Set CRW: {CRW} | actual state = {actual_state}"
        )
        if CRW != actual_state:
            self.logger.error(
                f"Could not set CRW successfully,\nSet CRW: {CRW} | actual state = {actual_state}"
            )

    def set_DAC_chip_th(
        self, chip_index: int, threshold_idx: int, DAC_value: int
    ) -> None:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        assert threshold_idx == 0 or threshold_idx == 1
        
        T0 = time.perf_counter_ns()
        self.DEVICE.setThreshold(
            chip_index, threshold_idx, DAC_value, self.PIXET.PX_THLFLG_NONE
        )
        self.wait_for_command_to_finish_and_check_error(f"set_DAC_chip_th({chip_index}, {threshold_idx}, {DAC_value})", T0)

    def set_DAC_all_chips(
        self, _dac_values: Sequence[int], _verify: bool = True
    ) -> None:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        # assert isinstance(th, int) or np.issubdtype(
        #     th, np.integer), ("th should be an int!")
        # assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")
        for _d in _dac_values:
            assert isinstance(_d, int) or np.issubdtype(_d, np.integer), (
                "dac should be an int!"
            )
            assert _d >= 0 and _d < 512, (
                f"DAC values for thresholds only go from 0-511... --> {_d}"
            )
        assert self.n_chips >= 1 and self.n_chips <= 10, (
            f"We have up to 10 chips! --> {self.n_chips}"
        )

        # pixet.PX_CHIP_ALL does not work here apparently, did it ever??
        # dev.setThreshold(pixet.PX_CHIP_ALL, th, dac_value, pixet.PX_THLFLG_NONE)

        # self.logger.info(f"chip\tth\tDAC")
        for c in range(self.n_chips):
            for th in range(len(_dac_values)):
                d = int(_dac_values[th])
                # self.logger.info(f"{c}\t{th}\t{d}")
                self.set_DAC_chip_th(c, th, d)
        self.logger.info(f"Set DACs to {_dac_values} | n_chips = {self.n_chips}")

        if _verify:
            self.actual_DACs_th0 = self.get_all_th_DACS(0)
            self.actual_DACs_th1 = self.get_all_th_DACS(1)
            assert all(i == self.actual_DACs_th0[0] for i in self.actual_DACs_th0), (
                self.actual_DACs_th0
            )
            assert all(i == self.actual_DACs_th1[0] for i in self.actual_DACs_th1), (
                self.actual_DACs_th1
            )
            assert self.actual_DACs_th0[0] == _dac_values[0], (
                self.actual_DACs_th0[0],
                _dac_values[0],
            )
            assert self.actual_DACs_th1[0] == _dac_values[1], (
                self.actual_DACs_th1[1],
                _dac_values[1],
            )

            self.actual_dacs_list = np.vstack(
                [self.actual_DACs_th0, self.actual_DACs_th1]
            ).tolist()  # type: ignore

    def set_keV_all_chips(self, keV: float, th: int) -> None:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        assert isinstance(th, int) or np.issubdtype(th, np.integer), (
            "th should be an int!"
        )
        assert th >= 0 and th <= 1, f"We only have two thresholds! --> {th}"
        assert isinstance(keV, float) or np.issubdtype(keV, np.floating), (  # type: ignore
            "energy should be a float!"
        )  # type: ignore
        assert keV > 0 and keV <= 90, (
            f"Energy values in keV for thresholds should probably only be 0---90... --> {keV}"
        )

        T0 = time.perf_counter_ns()
        self.DEVICE.setThreshold(
            self.PIXET.PX_CHIP_ALL, th, keV, self.PIXET.PX_THLFLG_ENERGY
        )
        self.wait_for_command_to_finish_and_check_error(f"setThreshold({keV}, th={th})", T0)
        self.keV_list[th] = keV

        self.logger.info(f"Current keV list: {self.keV_list} | th = {th} | keV = {keV}")

    def get_DAC(self, chip: int, th: int) -> int:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        assert isinstance(chip, int) or np.issubdtype(chip, np.integer), (
            "chip should be an int!"
        )
        assert isinstance(th, int) or np.issubdtype(th, np.integer), (
            "th should be an int!"
        )
        assert chip >= 0 and chip < 10, f"We have up to 10 chips! --> {chip}"
        assert th >= 0 and th <= 1, f"We only have two thresholds! --> {th}"

        T0 = time.perf_counter_ns()
        DAC = int(self.DEVICE.threshold(chip, th, self.PIXET.PX_THLFLG_NONE))
        self.wait_for_command_to_finish_and_check_error(f"get_DAC(chip={chip}, th={th})", T0)

        return DAC

    def get_all_th_DACS(self, th: int) -> List[int]:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        assert isinstance(th, int) or np.issubdtype(th, np.integer), (
            "th should be an int!"
        )
        assert self.n_chips >= 1 and self.n_chips <= 10, (
            f"We have up to 10 chips! --> {self.n_chips}"
        )
        assert th >= 0 and th <= 1, f"We only have two thresholds! --> {th}"

        dac_list: List[int] = []
        for c in range(self.n_chips):
            dac_list.append(self.get_DAC(chip=c, th=th))

        if th == 0:
            self.actual_DACs_th0 = dac_list
        elif th == 1:
            self.actual_DACs_th1 = dac_list
        else:
            raise Exception(f"Unexpected number of thresholds: {th}")
        if len(self.actual_DACs_th0) == len(self.actual_DACs_th1):
            self.actual_dacs_list = np.vstack(
                [self.actual_DACs_th0, self.actual_DACs_th1]
            ).tolist()  # type: ignore
            self.logger.debug(f"Updated actual DACs list to: {self.actual_dacs_list}")
        else:
            self.logger.critical(
                f"Could not updated actual DACs list (yet): {len(self.actual_DACs_th0)} != {len(self.actual_DACs_th1)} | th0= {len(self.actual_DACs_th0)} | th1= {len(self.actual_DACs_th1)}"
            )

        return dac_list

    def get_keV_all_chips(self, th: int) -> float:
        assert self.PIXET is not None
        assert self.DEVICE is not None
        assert isinstance(th, int) or np.issubdtype(th, np.integer), (
            "th should be an int!"
        )
        assert th >= 0 and th <= 1, f"We only have two thresholds! --> {th}"
        
        T0 = time.perf_counter_ns()
        keV_all_chips = self.DEVICE.threshold(
            self.PIXET.PX_CHIP_ALL, th, self.PIXET.PX_THLFLG_ENERGY
        )
        self.wait_for_command_to_finish_and_check_error(f"get_keV_all_chips(th={th})", T0)

        return float(keV_all_chips)  # type: ignore

    def format_th_for_filenames(self, value: Union[int, float]) -> str:
        value_str: str = ""
        assert isinstance(value, int) or isinstance(value, float), type(value)
        if isinstance(value, int):  # type:ignore
            value_str = "{:03d}".format(value)  # type:ignore
        elif isinstance(value, float):
            value_str = "{:04.1f}".format(value)
        else:
            raise NotImplementedError(
                "Go fuck yourself https://www.youtube.com/watch?v=HiLkMgYQ2qM"
            )
        return value_str

    def make_image_file_name(
        self,
        T0: int,
        path: str,
        image_set: int,
        th0: Union[int, float],
        th1: Union[int, float],
        postfix: str,
        file_extension: str = "pbf",
    ) -> str:
        th0_str = self.format_th_for_filenames(th0)

        # E.g. F:\Jasper\Data\my_special_dataset_folder
        path = self.fix_path_ending(path)

        time_offset_ms_str = ''
        th1_str = self.format_th_for_filenames(th1)
        time_offset_ms_str = str(floor(time.perf_counter_ns() / 1_000_000) - T0).zfill(
            9
        )
        return "{:s}{:s}_{:s}_{:s}_t{:s}_{:s}.{:s}".format(
            path,
            str(image_set).zfill(6),
            th0_str,
            th1_str,
            time_offset_ms_str,  # str(nTriggers).zfill(6),
            postfix,
            file_extension
        )
    
    def make_image_file_name_threshold_scan_th0(self,
        path: str,
        image_set: int,
        th0: Union[int, float],
        file_extension: str = "pbf",
    ) -> str:
        
        th0_str = self.format_th_for_filenames(th0)

        # E.g. F:\Jasper\Data\my_special_dataset_folder
        path = self.fix_path_ending(path)

        return "{:s}{:s}_th0_{:s}keV.{:s}".format(
            path,
            str(image_set).zfill(3),
            th0_str,
            file_extension
        )

    def test_set_and_get_DAC(self) -> None:
        self.logger.info("Set and get DAC test")
        dac_values: List[int] = [50, 80]
        th: int = 0

        assert self.PIXET is not None
        assert self.DEVICE is not None

        self.set_DAC_all_chips(dac_values)

        dac_list: List[int] = self.get_all_th_DACS(th)
        for d in dac_list:
            assert d >= 0, d
            assert d == dac_list[th], (
                f"The set DAC value != the read DAC value... --> {dac_values} != {d}"
            )

    def set_n_triggers(self, n_triggers: int) -> None:
        assert isinstance(n_triggers, int) or np.issubdtype(n_triggers, np.integer), (
            f"n_triggers should be an int! Actually is {type(n_triggers)}"
        )
        self.n_triggers = n_triggers

    def set_exposure_time_s(self, exposure_time_s: float) -> None:
        assert isinstance(exposure_time_s, float) or np.issubdtype(
            exposure_time_s,  # type: ignore
            np.floating,
        ), f"exposure_time_s should be a float! Actually is {type(exposure_time_s)}"  # type: ignore
        self.exposure_time_s = exposure_time_s

    def set_save_single_frames(self, save_single_frames: bool) -> None:
        assert isinstance(save_single_frames, bool), (
            f"save_single_frames should be a bool! Actually is {type(save_single_frames)}"
        )
        self.save_single_frames = save_single_frames

    def fix_path_ending(self, path: str) -> str:
        """Clean the filename prefix up, platform specific since we are not necessarily saving to the same platform that we're running on,
        we cannot use the normal good ways to do this"""

        if path[-1] != "\\" or path[-1] != "/":
            if "\\" in path:
                return path + "\\"
            elif "/" in path:
                return path + "/"
            else:
                raise Exception(f"Go fuck yourself, _path = {path}")
        else:
            return path

    def set_save_path(self, save_path: Union[str, Path]) -> None:
        save_path = self.fix_path_ending(str(save_path))
        self.prefix = save_path
        msg = f"Set filename prefix to {save_path}"
        self.logger.debug(msg)
        self.append_text_box(msg)

        # NOTE: This may not be necessary
        self.scan_settings_json_path = os.path.join(self.prefix, "Scan_settings.json")

    def ACQ_FINISHED(self, local_frame_count: int) -> None:
        """Related to the PX_EVENT_ACQ_FINISHED event - e.g. dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, clbACQ_FINISHED)

        NOTE:
            This is speed optimised, you HAVE to check when variables are updated, e.g. self.actual_dacs_list

        See Page 21 of the Pixet Pro Python SDK for details and other options: SDKPythonManual.pdf
        See page 44 for interesting details

        NOTE:
            frame.data() - Takes mostly 3-4 ms
            self.DEVICE.lastAcqFrameRefInc() - Basically instant

            Could set to appropriate size later
                ####################################################################################################
                # 24 bit frames need to be in 32 bit format
                # 12 bit --> 16 bit
                # 6 and 1 bit, who cares. Could go in 8 bits or boolean arrays but we do not use them ever
                # img = np.array(frame.data(), dtype=np.int32).reshape(self.D_Y, self.D_X)
                # if np.max(img) < 4096:
                #     img.astype(np.int16, copy=False, casting="same_kind")
                ####################################################################################################
        """

        assert self.prefix is not None, self.prefix
        assert self.n_triggers is not None, self.n_triggers
        assert self.n_triggers > 0, self.n_triggers
        assert self.DEVICE is not None, self.DEVICE
        assert self.PIXET is not None, self.PIXET
        # self.logger.debug(f"ACQ_FINISHED # = {local_frame_count} | {self.global_frame_count}")

        # NOTE: The location of this within this function is debatable
        if self.STOP_ACQ:
            self.logger.warning(
                f"[CALLBACK] Stopping on this iteration: {local_frame_count} | {self.global_frame_count}"
            )
            T0 = time.perf_counter_ns()
            self.DEVICE.abortOperation()
            self.wait_for_command_to_finish_and_check_error("abortOperation()", T0, wait=False)

        # acq_frame_cnt = self.DEVICE.acqFrameCount()
        # NOTE: 1 frame can have subframes, e.g. SRW 2CH readout mode
        T0 = time.perf_counter_ns()
        self.frame = self.DEVICE.lastAcqFrameRefInc()  # self.DEVICE.acqFrameRefInc(acq_frame_cnt) # self.DEVICE.lastAcqFrameRefInc()
        self.wait_for_command_to_finish_and_check_error("lastAcqFrameRefInc()", T0, wait=False)

        # Read all thresholds
        sfr_count = self.frame.subFrameCount()
        if sfr_count > 0:
            # sfr_count == 2 for 2CH readout, SPM. We don't have a colour mode detector but this would work for that too
            for idx, sfr in enumerate(self.frame.subFrames()):  # type: ignore
                if idx == 0:
                    self.last_frame_thl0 = sfr.data()
                elif idx == 1:
                    self.last_frame_thl1 = sfr.data()
                else:
                    raise Exception(
                        "Fuuuu UNEXPECTED threshold (colour mode?), idx = ", idx
                    )
                # sfr.destroy() # Done later because it is necessary...
        elif sfr_count == 0:
            self.last_frame_thl0 = self.frame.data()
        else:
            self.logger.warning(
                f"Unexpected subframe count, expected 0 or 1! Got {sfr_count}"
            )

        self.global_frame_count += 1
        self.last_last_frame_time = self.last_frame_time
        self.last_frame_time = time.time()
        self.buffer_frame_count = local_frame_count

        postfix_changed_since_last_acq_finished = (
            True if self.filename_postfix != self.previous_postfix else False
        )
        if postfix_changed_since_last_acq_finished:
            self.acq_counter = -1
        self.acq_counter += 1
        self.previous_postfix = self.filename_postfix

        # Reset statistic at beginning and every N frames
        if local_frame_count == 0 or local_frame_count % self.frame_stats_reset_N == 0:
            self.frame_times = []

        """ DEBUG: print last N frame times. Weird frame time distribution for Cont. acq. """
        # if cnt % 1000 == 0:
        #     self.logger.warning(self.frame_times[-100:-1])

        dT = self.last_frame_time - self.last_last_frame_time
        # Covers all valid combinations to correct the (sub)frame timings
        if sfr_count == 2 or sfr_count == 4 or sfr_count == 8:
            dT /= sfr_count
        if dT > 0 and local_frame_count > 3:
            # Start counting when > 0 OR   not 0 (first time) and after N frames
            self.frame_times.append(dT)
            # self.logger.debug("dT = {:.2f} ms".format(dT*1000))#--> Frame times = {self.frame_times}")

        # self.logger.debug("ACQ_FINISHED time from last frame = {:.2f} ms | frame counter = {:d}".format(
        #     (time.time() - self.last_frame_time) * 1000, cnt))

        if not self.preview_mode:
            file_extension: str = self.PIXET.PX_EXT_BINARY_FRAME  # pbf
            output_file_abs_full_path = self.make_image_file_name(
                self.T0,
                self.prefix,
                self.image_set,
                self.keV_list[0],
                self.keV_list[1],
                self.filename_postfix,
                file_extension,
            )  # self.n_triggers

            self.last_file_saved = output_file_abs_full_path
            # self.logger.debug(
            #     f"Not preview mode, going to try to save files now to: {output_file_abs_full_path}"
            # )

            # Check if the requested file was actually saved, we do not get error propagation from pypixet
            two_ch_readout_abs_path_thl0 = output_file_abs_full_path.replace(
                f".{file_extension}", f"_THL0.{file_extension}"
            )
            two_ch_readout_abs_path_thl1 = output_file_abs_full_path.replace(
                f".{file_extension}", f"_THL1.{file_extension}"
            )
            expected_file_which_should_exist = (
                two_ch_readout_abs_path_thl0
                if self.OPM in self.TWO_CH_READOUT_OPMS
                else output_file_abs_full_path
            )
            try:
                self.frame.save(
                    output_file_abs_full_path, self.PIXET.PX_FTYPE_BINARY_FRAME, 0
                )  # PX_FTYPE_BINARY_FRAME PX_FTYPE_AUTODETECT

                if os.path.isfile(expected_file_which_should_exist):
                    # self.logger.debug(
                    #     f"Successfully saved to: {output_file_abs_full_path}"
                    # )
                    pass
                else:
                    msg = f"ERR | Failed saving to: {output_file_abs_full_path}"
                    self.logger.error(msg)
                    self.append_text_box(msg)

            except Exception as e:
                # Never actually seen this triggered during testing
                msg = f"ERR | Failed saving image: {output_file_abs_full_path}\nError = {e}"
                self.logger.error(msg)
                self.append_text_box(msg)

            if self.b_write_scan_settings_json:
                self.write_scan_settings_json(two_ch_readout_abs_path_thl0, two_ch_readout_abs_path_thl1, output_file_abs_full_path, dT)

        # NOTE: Leaks memory like a biatch (proportional/equal to data rate) otherwise
        if sfr_count > 0:
            for sfr in self.frame.subFrames():  # type: ignore
                sfr.destroy()
        if self.frame is not None:
            self.frame.destroy()
        # self.logger.debug("End acq. callback")

    def write_scan_settings_json(self,
                                # sfr_count: int, 
                                two_ch_readout_abs_path_thl0: str,
                                two_ch_readout_abs_path_thl1: str,
                                output_file_abs_full_path: str,
                                dT: float) -> None:
        """ Try to update the Scan_settings.json file
        We save when the acquisition is finished to minimise relatively slow IO operations """
        assert self.prefix is not None

        try:
            self.scan_settings_json_path = os.path.join(self.prefix, "Scan_settings.json")
            # Open it once at the beginning
            if self.scan_settings_dict is None:
                with open(self.scan_settings_json_path) as json_file:
                    self.scan_settings_dict = json.load(json_file)
                    assert isinstance(self.scan_settings_dict, dict)
            
            # Could also find out using the OPM I suppose
            nr_of_images = 1 if self.selected_counter < 2 else 2
            counters: List[int] = list(range(nr_of_images))

            # self.keV_list could contain 8 thresholds if we changed detectors, then this needs to change to just keVs = self.keV_list
            if self.selected_counter == 0:
                # SPM 1CH readout mode
                keVs = [self.keV_list[0]]
            elif self.selected_counter == 1:
                # CSM readout mode
                keVs = [self.keV_list[1]]
            elif self.selected_counter == 2:
                # SPM 2CH readout mode
                keVs = [self.keV_list[0], self.keV_list[1]]
            else:
                raise Exception(
                    f"Unexpected (impossible) selected_counter: {self.selected_counter}"
                )
            # self.logger.critical(
            #     f"keVs to JSON = {keVs} | actual keV list = {self.keV_list}"
            # )
            filenames: List[str]
            if nr_of_images == 2:
                two_ch_readout_filename_thl0 = Path(
                    two_ch_readout_abs_path_thl0
                ).name
                two_ch_readout_filename_thl1 = Path(
                    two_ch_readout_abs_path_thl1
                ).name
                filenames = [
                    two_ch_readout_filename_thl0,
                    two_ch_readout_filename_thl1,
                ]
            elif nr_of_images == 1:
                output_filename = Path(output_file_abs_full_path).name
                filenames = [output_filename]
            else:
                raise Exception(f"Unxpected number of images: {nr_of_images}")
            # self.logger.debug(f"filenames = {filenames}")

            # JSON top level key
            projections_or_flatfield: str
            if self.filename_postfix == "projections":
                projections_or_flatfield = self.filename_postfix
            elif self.filename_postfix == "open_before":
                projections_or_flatfield = "flat_fields"
            elif self.filename_postfix == "open_after":
                projections_or_flatfield = "flat_fields"
            else:
                raise Exception(
                    f"Unexpected value (self.filename_postfix): {self.filename_postfix}"
                )

            frame_time_difference_s = dT if np.isfinite(dT) and dT > 0 else -1.0
            exposure_time_s = (
                self.exposure_time_s if self.exposure_time_s is not None else -1.0
            )

            # NOTE can compare against DSC files, in particular for the DACs!
            current_img_dict = SSJ.make_current_img_dict(
                SSJ.CurrentImg(
                    acq_nr=0,  # E.g. for step and shoot scanning through energies per angle
                    exposure_time_s=exposure_time_s,
                    frame_time_difference_s=frame_time_difference_s,
                    nr_of_images=nr_of_images,
                    detector_x=-1.0,  # In case we move the sample/detector during a scan
                    detector_y=-1.0,
                    detector_z=-1.0,
                    sample_x=-1.0,
                    sample_y=-1.0,
                    sample_z=-1.0,
                    sample_r=-1.0,  # Will be changing every n_angle
                    temperature_C_0=self.temperature_C_0,
                    temperature_C_1=self.temperature_C_1,
                    temperature_C_2=self.temperature_C_2,
                    bias_V=self.bias_V,
                    leakage_current_uA=self.leakage_current_uA,
                    th_counters=SSJ.THCounters(
                        counters=counters,
                        keVs=keVs,
                        dacs_list=self.actual_dacs_list,
                        filenames=filenames,
                    ),
                )
            )

            n_angle_str = str(self.acq_counter).zfill(5)
            if self.scan_settings_dict is None:
                self.logger.error(
                    "Could not update scan_settings_dict, it was None!"
                )
            elif self.n_super_acq_str_current is None:
                self.logger.error(
                    "Could not update scan_settings_dict, n_super_acq_str_current was None!"
                )
            else:
                if projections_or_flatfield not in self.scan_settings_dict:
                    self.scan_settings_dict[projections_or_flatfield] = {}
                if (
                    self.n_super_acq_str_current
                    not in self.scan_settings_dict[projections_or_flatfield]
                ):
                    self.scan_settings_dict[projections_or_flatfield][
                        self.n_super_acq_str_current
                    ] = {}
                if (
                    n_angle_str
                    not in self.scan_settings_dict[projections_or_flatfield][
                        self.n_super_acq_str_current
                    ]
                ):
                    self.scan_settings_dict[projections_or_flatfield][
                        self.n_super_acq_str_current
                    ][n_angle_str] = {}

                self.scan_settings_dict[projections_or_flatfield][
                    self.n_super_acq_str_current
                ][n_angle_str] = current_img_dict

            # if self.scan_settings_dict is not None:
            #     self.logger.debug(
            #         f"len(scan_settings_dict[projections_or_flatfield]) = {len(self.scan_settings_dict[projections_or_flatfield])}")

        except Exception as e:
            msg = f"ERR | Failed saving Scan_settings.json: {self.scan_settings_json_path}\nError = {e}"
            self.logger.error(msg)
            self.append_text_box(msg)
            raise Exception(e)

    def ACQ_SERIE_FINISHED(self, N_finished_series):
        self.logger.info(
            f"ACQ_SERIE_FINISHED at {datetime.now()} | {N_finished_series}"
        )

    def ACQ_MEAS_FINISHED(self, return_value) -> None:
        self.logger.info(f"ACQ_MEAS_FINISHED at {datetime.now()}")
        if return_value != 0:
            # Acquisition aborted - not exactly an error is it
            if return_value == -1007:
                return
            self.logger.warning(f"ERR | MEAS. FIN. | Error code = {return_value}")

        if self.b_write_scan_settings_json:
            self.reset_for_next_measurement()

        self.STOP_ACQ = False

    def ACQ_ABORTING(self, return_value):
        """Is actually called when interrupting the acquisition by a keyboard interrupt"""
        self.logger.info(f"ACQ_ABORTING at {datetime.now()} | {return_value}")
        if return_value != 0:
            msg = f"ERR | ABORTING | Error code = {return_value}"
            self.logger.warning(msg)
            self.append_text_box(msg)
        assert self.DEVICE is not None

        T0 = time.perf_counter_ns()
        is_acquisition_aborting = self.DEVICE.isAcquisitionAborting()
        self.wait_for_command_to_finish_and_check_error("isAcquisitionAborting()", T0, wait=False)
        
        T0 = time.perf_counter_ns()
        is_acquisition_running = self.DEVICE.isAcquisitionRunning()
        self.wait_for_command_to_finish_and_check_error("isAcquisitionRunning()", T0, wait=False)

        self.logger.info(
            f"is aborting = {is_acquisition_aborting} | is_acquisition_running = {is_acquisition_running}"
        )

        self.STOP_ACQ = False

    def ACQ_ABORTED(self, return_value):
        self.logger.warning(f"ACQ_ABORTED at {datetime.now()} | {return_value}")
        if return_value != 0:
            msg = f"ERR | ABORTED | Error code = {return_value}"
            self.logger.warning(msg)
            self.append_text_box(msg)

        self.STOP_ACQ = False

    def ACQ_FAILED(self, return_value):
        if return_value != -1007:
            self.logger.warning(f"ACQ_FAILED at {datetime.now()} | {return_value}")
        if return_value != 0:
            # Acquisition aborted - not exactly an error is it
            if return_value == -1007:
                return

            msg = f"ERR | ACQ. FAILED | Error code = {return_value}"
            self.logger.warning(msg)
            self.append_text_box(msg)

            assert self.DEVICE is not None
            T0 = time.perf_counter_ns()
            last_error = self.DEVICE.lastError()
            self.wait_for_command_to_finish_and_check_error("lastError()", T0)

            msg = f"ERR | Last error = {last_error}"
            self.logger.warning(msg)
            self.append_text_box(msg)

        self.STOP_ACQ = False

    def reset_for_next_measurement(self) -> None:
        # Save Scan_settings.json when the measurement is finished only (once per acquisition)
        if self.scan_settings_dict is None:
            raise RuntimeError(
                "Could not reset_save_settings_for_next_measurement because scan_settings_dict was None"
            )
        elif self.scan_settings_json_path is None:
            self.logger.warning(
                "Could not reset_save_settings_for_next_measurement because scan_settings_json_path was None"
            )
        else:
            self.sense_temperatures_and_bias(exit_on_too_hot=False)

            SSJ.save_dict_as_json_to_path(
                self.logger, self.scan_settings_dict, self.scan_settings_json_path
            )
            # Reset for next run
            self.scan_settings_json_path = None
            self.scan_settings_dict = None
            self.n_super_acq_str_current = None

    def start_acquisition(
        self,
        image_set: int = 0,
        filename_postfix: str = "",
        preview: bool = False,
        continuous_acquisition: bool = True,
        b_write_scan_settings_json: bool = False,
        n_super_acq_str_current: Union[str, None] = None,
        sense_temperatures_and_bias: bool = True,
        use_callbacks: bool = True
    ) -> bool:

        assert self.DEVICE is not None, self.DEVICE
        assert self.PIXET is not None, self.PIXET
        assert self.n_triggers is not None, self.n_triggers
        assert self.exposure_time_s is not None, self.exposure_time_s
        assert self.prefix is not None

        # For use in the callback ACQ_FINISHED
        self.image_set = image_set
        self.n_super_acq_str_current = n_super_acq_str_current
        self.b_write_scan_settings_json = b_write_scan_settings_json

        self.previous_postfix = self.filename_postfix
        self.filename_postfix = filename_postfix

        success = False
        output_file: str = "UNINITIALISED"
        self.preview_mode = preview

        if not preview and self.preview_figure is not None:
            self.logger.error("Naughty naughty! You should have closed the preview window before starting an acquisition!!! I cannot recover gracefully from this, EXITING NOW - RESTART DOBBY")
            self.exit_right_now()

        # Used in the filenames
        self.T0 = floor(time.perf_counter_ns() / 1_000_000)

        if self.DEVICE is not None and self.PIXET is not None:
            # NOTE: Will add some time (~3-200 ms) to the time to actually start any measurement, worth it for continuous acquisitions not for non-continuous ones (e.g. doAdvancedAcquisition --> step and shoot)
            if sense_temperatures_and_bias:
                self.sense_temperatures_and_bias()
            
            T0 = time.perf_counter_ns()
            while bool(self.DEVICE.isAcquisitionRunning() or self.DEVICE.isBusy()):
                time.sleep(0.001)
                QApplication.processEvents()
            if time.perf_counter_ns() - T0 > 10_000_000:  # 10 ms
                self.logger.warning(
                    f"Before trying to start detector was busy for {round((time.perf_counter_ns() - T0) / 1_000_000, 2)} ms before starting the acquisition"
                )

            if preview:
                """ Page 28 SDK Python manual

                Number of buffers. After number of acquired frames reach buffCount, event
                DEV_STATUS_CHANGED occurs, frame count resets and start overwriting of previous frames stored
                in the memory.

                This method is 'callbacks-only'. Unlike the previously described methods, this terminates immediately after
                the 'ACQ_MEAS_STARTED' event. The process continues to run in the background and generating callbacks. In this
                time, program can do anything else or simply waiting, like as input(“Press enter to end”).

                Warning: Currently, this feature is somewhat experimental. For some devices, the acqMode parameter value has
                no effect. For future compatibility use the pixet.PX_ACQMODE_CONTINUOUS. On Tpx3 abort not working and this
                process cannot be terminated correctly. """
                self.acqMode = self.PIXET.PX_ACQMODE_CONTINUOUS
                self.logger.info(
                    f"Running preview {self.frame_buffer_N}, {self.exposure_time_s} s, PIXET.PX_ACQMODE_CONTINUOUS"
                )

                T0 = time.perf_counter_ns()
                rc = self.DEVICE.doContinuousAcquisition(
                    self.frame_buffer_N, self.exposure_time_s, self.acqMode
                )
                self.wait_for_command_to_finish_and_check_error(
                    f"doAdvancedAcquisition continuous_acquisition preview, rc = {rc}",
                    T0, wait=False
                )

            else:
                if continuous_acquisition:
                    # NOTE: File output from here in the callback ACQ_FINISHED
                    self.acqMode = self.PIXET.PX_ACQMODE_CONTINUOUS
                    self.logger.info(
                        f"Run a continuous acquisition: buffer size = {self.frame_buffer_N} | exp. time = {self.exposure_time_s} s"
                    )
                    T0 = time.perf_counter_ns()
                    rc = self.DEVICE.doContinuousAcquisition(
                        self.frame_buffer_N, self.exposure_time_s, self.acqMode
                    )
                    self.wait_for_command_to_finish_and_check_error(
                        f"doAdvancedAcquisition continuous_acquisition, rc = {rc}",
                        T0,
                        wait=False
                    )

                else:
                    if use_callbacks:
                        # if continuous_acquisition:
                        output_file = ""
                        # else:
                        #     # raise NotImplementedError("Non-continuous acquisition with callbacks is not implemented yet")
                        #     output_file = self.make_image_file_name(
                        #         T0=T0,
                        #         path=self.prefix,
                        #         image_set=self.image_set,
                        #         th0=float(self.keV_list[0]),
                        #         th1=float(self.keV_list[1]),
                        #         postfix=self.filename_postfix
                        #     )
                    else:
                        # Threshold scans
                        # NOTE: We are not using the callbacks for this acquisition mode
                        self.register_events(False)
                        output_file = self.make_image_file_name_threshold_scan_th0(path=self.prefix, image_set=self.image_set, th0=float(self.keV_list[0]))
                        self.logger.debug(f"Trying to save to {output_file}")

                    """ Pg. 13 6.6. Constants: File types, extensions and flags | File type constants
                    For us:
                        PX_FTYPE_AUTODETECT--> From file name extension
                        PX_FRAMESAVE_BINARY --> pbf
                        PX_FTYPE_BINARY_MULTIFRAME --> pmf
                        PX_FTYPE_MULTI_FRAME --> bmf
                    """
                    try:
                        acqType = self.PIXET.PX_ACQTYPE_FRAMES
                        self.acqMode = self.PIXET.PX_ACQMODE_NORMAL
                        # file_type = self.PIXET.PX_FTYPE_NONE  # (DO NOT USE EXCEPT FOR PREVIEW - Data stored only in memory - this affects callbacks also with a non obvious error about not being able to save files)
                        file_type = self.PIXET.PX_FTYPE_BINARY_FRAME
                        file_flags = self.PIXET.PX_FRAMESAVE_BINARY
                        self.logger.info(
                            f"Running an advanced NON-continuous acquisition: n_triggers = {self.n_triggers} | exp. time = {self.exposure_time_s} s | --> {output_file}"
                        )
                        T0 = time.perf_counter_ns()
                        rc = self.DEVICE.doAdvancedAcquisition(
                            self.n_triggers,
                            self.exposure_time_s,
                            acqType,
                            self.acqMode,
                            file_type,
                            file_flags,
                            output_file
                        )
                        # doAdvancedAcquisition actually blocks, so we will wait for it to finish
                        self.wait_for_command_to_finish_and_check_error(
                            f"doAdvancedAcquisition NON-continuous acquisition, rc = {rc}",
                            T0,
                            threshold_time_ms=self.n_triggers * self.exposure_time_s * 1000,  # We have ~150 ms per call to this function
                        )
                    finally:
                        if not use_callbacks:
                            self.register_events(True)

            self.logger.debug("Acquisition actually started")
            success = True
        else:
            self.logger.error(
                f"Unexpected None - device = {self.DEVICE}, pixet = {self.PIXET} , success = {success}"
            )

        return success

    def abort_operation(self, blocking: bool = True) -> bool:
        """NOTE: Will block until complete.
        This is now optional, you might want non-blocking depending on how the function is used and which thread it is running in.
        Currently no function uses the non blocking mode."""

        if not self.STOP_ACQ:
            self.logger.info(f"[MAIN] Request stop at {datetime.now()}")
        # Actual stop condition, this is a global variable
        self.STOP_ACQ = True

        self.logger.info("Aborting detector operation")
        assert self.DEVICE is not None

        if blocking:
            self.logger.warning("Will block until it is stopped, aborting should take ~1 s")
        else:
            self.logger.warning("NON-blocking mode")

        # We do not wait for an existing operation to finish, we just attempt to abort it
        self.DEVICE.abortOperation()
        self.logger.info(
            f"is aborting = {bool(self.DEVICE.isAcquisitionAborting())} | is_acquisition_running = {bool(self.DEVICE.isAcquisitionRunning())}"
        )

        if blocking:
            while bool(self.DEVICE.isAcquisitionRunning()):
                time.sleep(0.001)
                QApplication.processEvents()
            state_is_acq_running = bool(self.DEVICE.isAcquisitionRunning())
            if state_is_acq_running:
                self.logger.error("Failed to abort an operation")
            else:
                self.logger.info("Successfully aborted an operation")
            return not state_is_acq_running
        else:
            return True

    def preview(self) -> None:
        """See animation_test.py for basic animated plotting, useful for debugging."""

        if self.preview_figure is None:
            self.logger.info("Starting preview window")
        else:
            self.logger.warning("Preview window already open, doing nothing")
            return

        stop = False

        assert self.exposure_time_s is not None, (
            "Exposure time needs to be set before starting a preview!"
        )
        # Get the initial N triggers, to be reset at the end
        initial_n_triggers = self.n_triggers
        assert initial_n_triggers is not None, (
            "N triggers needs to be set before starting a preview!"
        )

        """ TODO: Add this back in? """
        # self.logger.debug(
        #     f"Setting N triggers for preview to 1")
        # self.set_n_triggers(1)

        def init():
            """
            This init function defines the initial plot parameter
            """
            # ax.set_xlim(0, 10)
            # ax.set_ylim(0, 10)
            return (draw_image,)

        def handle_close(event):
            stop = True  # noqa: F841
            self.preview_figure = None
            self.logger.debug(
                f"Restoring N triggers back to pre-preview state: {initial_n_triggers}"
            )
            self.set_n_triggers(initial_n_triggers)
            _ = self.abort_operation()
            self.frame_times = []

        def press(event):
            if event.key == "q":
                handle_close(event)

        def animate(frame):
            """
            This function will be called periodically by FuncAnimation.
            Frame parameter will be passed on each call as a counter.

            frame is necessary even though it is not used
            """
            if stop:
                raise SystemExit("Closed because stopped, could be from pressing q")

            img = np.array(self.last_frame_thl0, dtype=np.int32).reshape(
                self.D_Y, self.D_X
            )
            self.last_frame_displayed_count = self.global_frame_count

            draw_image.set_data(img)
            vmax = np.clip(float(np.percentile(img, self.PREVIEW_VMAX)), 1, None)
            draw_image.set_clim(float(np.percentile(img, self.PREVIEW_VMIN)), vmax)

            assert self.exposure_time_s is not None
            if len(self.frame_times) > 1:
                # MILLISECONDS
                # dT = 1000 * (self.frame_times[-1] - self.frame_times[-2])
                arr = 1000 * np.array(self.frame_times)
                median_frame_times = np.median(arr)
                mean_frame_times = np.mean(arr)
                min_frame_times = np.min(arr)
                max_frame_times = np.max(arr)
                FPS = 1000 / mean_frame_times
            else:
                (
                    median_frame_times,
                    mean_frame_times,
                    min_frame_times,
                    max_frame_times,
                ) = -1.0, -1.0, -1.0, -1.0
                FPS = -1.0

            if self.preview_figure is not None:
                self.preview_figure.canvas.manager.set_window_title(  # type: ignore
                    "[{:d} | buf:{:d}] | exp = {:.0f} ms, last {:d} f: MED {:.2f} ms | MEAN {:.2f} ms = {:.1f} FPS | MIN {:.2f} ms | MAX {:.2f} ms".format(
                        self.global_frame_count,
                        self.buffer_frame_count,
                        self.exposure_time_s * 1000,
                        self.frame_stats_reset_N,
                        median_frame_times,
                        mean_frame_times,
                        FPS,
                        min_frame_times,
                        max_frame_times,
                    )
                )
            else:
                self.logger.warning(
                    "Tried to set the preview figure title but the preview_figure was None!"
                )

            # fig.canvas.draw()
            return (draw_image,)

        self.preview_figure = plt.figure(figsize=(12, 12 / (self.D_X / self.D_Y)))
        _ = self.preview_figure.canvas.mpl_connect("key_press_event", press)
        _ = self.preview_figure.canvas.mpl_connect("close_event", handle_close)
        # plt.ion() is needed - Otherwise you get QCoreApplication::exec: The event loop is already running
        plt.ion()
        ax = plt.Axes(self.preview_figure, [0.0, 0.0, 1.0, 1.0])  # type: ignore
        ax.set_axis_off()
        self.preview_figure.add_axes(ax)
        self.preview_figure.canvas.manager.set_window_title(  # type: ignore
            "Live preview, exp = {:.0f} ms, first frame!".format(
                self.exposure_time_s * 1000
            )
        )

        success = self.start_acquisition(preview=True)
        if not success:
            self.logger.error("Could not start detector preview for some reason, return early")
            return
        img = self.error_img
        # vmax = np.clip(float(np.percentile(img, 99.9)), 1, None)
        draw_image = ax.imshow(
            img,
            vmin=-2,  # float(np.percentile(img, 0.01)),
            vmax=0,
            interpolation="none",
        )  # , aspect="equal")

        try:
            if self.preview_figure is not None:
                self.ani = FuncAnimation(
                    self.preview_figure, animate, interval=10, init_func=init, blit=True
                )
            else:
                self.logger.warning("Tried to animate but the preview_figure was None!")
        except Exception as e:
            self.logger.error(f"Animation fail: exception = {e}")
        plt.show()

    def start_client(self, logger: logging.Logger) -> None:
        self.tcp_socket = TCP_Socket(logger, self)
        self.append_text_box("Ready for connection from Dobby")
    
    def do_threshold_scan_th0_keV_SPM(self, keVs: np.ndarray, exposure_time_s: float,
                                  n_triggers: int, output_path: Path) -> bool:
        """ Maybe implement a DAC scan for more fine grain control """
        
        self.logger.info("Start of threshold scan in keV, th0 SPM")

        assert self.DEVICE is not None
        assert self.PIXET is not None

        assert isinstance(keVs, np.ndarray), type(keVs)
        assert keVs.ndim == 1, keVs.ndim
        assert keVs.dtype in [np.float16, np.float32, np.float64], keVs.dtype
        assert len(keVs) > 1, len(keVs)
        assert isinstance(exposure_time_s, float), type(exposure_time_s)
        assert exposure_time_s > 0.0, exposure_time_s
        assert isinstance(n_triggers, int), type(n_triggers)
        assert n_triggers > 0, n_triggers
        assert isinstance(output_path, Path), type(output_path)
        if not output_path.is_dir():
            output_path.mkdir(parents=True, exist_ok=True)
        assert output_path.is_dir(), output_path
        
        keV_diffs = np.diff(keVs)
        if len(keV_diffs[keV_diffs < 0.2]) > 0:
            self.logger.warning(f"Some ({len(keV_diffs[keV_diffs < 0.2])}) keV differences are small (< 0.2 keV), \
                                this might be a problem because we use HGM and that corresponds to ~0.2 keV step size per DAC unit: {keV_diffs}")
        th1_keV = np.max(keVs) + 5.0

        acquisition_sucesses: list[bool] = []
        self.b_write_scan_settings_json = False

        self.set_exposure_time_s(exposure_time_s)
        self.set_n_triggers(n_triggers)
        self.set_CRW_CSM_OPM(CRW=True, CSM=False)
        self.set_keV_all_chips(th1_keV, 1)
        self.set_save_path(output_path)

        self.sense_temperatures_and_bias(exit_on_too_hot=True)

        self.logger.info(f"Starting threshold scan in keV for THL0 | keVs = {keVs} | exposure_time_s = {exposure_time_s} | n_triggers = {n_triggers} | output_path = {output_path}")
        for idx, keV in enumerate(keVs):
            self.set_keV_all_chips(keV, 0) # THL0
            sense_temperatures_and_bias = True if idx == 0 else False
            success = self.start_acquisition(image_set=idx,
                                                preview=False,
                                                continuous_acquisition=False, 
                                                b_write_scan_settings_json=False,
                                                n_super_acq_str_current=None,
                                                sense_temperatures_and_bias=sense_temperatures_and_bias,
                                                use_callbacks=False)
            acquisition_sucesses.append(success)
            if not success:
                self.logger.error(f"Failed acquisition for {keV} keV - trying next one")
                continue

        if False in acquisition_sucesses:
            self.logger.error(f"{acquisition_sucesses.count(False)} of {len(acquisition_sucesses)} \
                              acquisitions were not successful.")
            return False

        return True

    def do_threshold_scan_th1_keV_CSM(self, keVs: np.ndarray, exposure_time_s: float,
                                  n_triggers: int, output_path: Path) -> bool:
        """ Maybe implement a DAC scan for more fine grain control """
        
        self.logger.info("Start of threshold scan in keV, th1 CSM")

        assert self.DEVICE is not None
        assert self.PIXET is not None

        assert isinstance(keVs, np.ndarray), type(keVs)
        assert keVs.ndim == 1, keVs.ndim
        assert keVs.dtype in [np.float16, np.float32, np.float64], keVs.dtype
        assert len(keVs) > 1, len(keVs)
        assert isinstance(exposure_time_s, float), type(exposure_time_s)
        assert exposure_time_s > 0.0, exposure_time_s
        assert isinstance(n_triggers, int), type(n_triggers)
        assert n_triggers > 0, n_triggers
        assert isinstance(output_path, Path), type(output_path)
        if not output_path.is_dir():
            output_path.mkdir(parents=True, exist_ok=True)
        assert output_path.is_dir(), output_path
        
        keV_diffs = np.diff(keVs)
        if len(keV_diffs[keV_diffs < 0.2]) > 0:
            self.logger.warning(f"Some ({len(keV_diffs[keV_diffs < 0.2])}) keV differences are small (< 0.2 keV), \
                                this might be a problem because we use HGM and that corresponds to ~0.2 keV step size per DAC unit: {keV_diffs}")

        acquisition_sucesses: list[bool] = []
        self.b_write_scan_settings_json = False

        self.set_exposure_time_s(exposure_time_s)
        self.set_n_triggers(n_triggers)
        self.set_CRW_CSM_OPM(CSM = True, CRW = True)
        th0_keV = 7.0
        self.set_keV_all_chips(th0_keV, 0) # THL
        self.set_save_path(output_path)

        self.sense_temperatures_and_bias(exit_on_too_hot=True)

        self.logger.info(f"Starting threshold scan in keV for THH | keVs = {keVs} | exposure_time_s = {exposure_time_s} | n_triggers = {n_triggers} | output_path = {output_path}")
        for idx, keV in enumerate(keVs):
            self.set_keV_all_chips(keV, 1) # THH
            sense_temperatures_and_bias = True if idx == 0 else False
            success = self.start_acquisition(image_set=idx,
                                                preview=False,
                                                continuous_acquisition=False, 
                                                b_write_scan_settings_json=False,
                                                n_super_acq_str_current=None,
                                                sense_temperatures_and_bias=sense_temperatures_and_bias,
                                                use_callbacks=False)
            acquisition_sucesses.append(success)
            if not success:
                self.logger.error(f"Failed acquisition for {keV} keV - trying next one")
                continue

        if False in acquisition_sucesses:
            self.logger.error(f"{acquisition_sucesses.count(False)} of {len(acquisition_sucesses)} \
                              acquisitions were not successful.")
            return False

        return True


    # def save_frame(self, output_file_path: str, frame: Any) -> None:  # List[int]   , Y: int, X: int
    #     t0 = time.time()

    #     # Page 44 - 12.1. Frame access and related methods
    #     # save(path, fType, flags)
    #     # Save the frame data to the specified file.
    #     #   path: File name or path.
    #     #   fType, flags: See Constants: File types, extensions and flags
    #     if self.PIXET is not None:
    #         frame.save(output_file_path, self.PIXET.PX_FTYPE_BINARY_FRAME, 0)
    #         self.logger.warning("Saved image to {:s} - THREAD: {:d} - save time = {:.1f} ms".format(
    #             output_file_path, threading.get_ident(), (time.time() - t0) * 1000))
    #     else:
    #         self.logger.error(f"PIXET was none - could not save frame to: {output_file_path}")

    #     # # <50 FPS (@H), 45 FPS (I)
    #     # # Open a binary file for writing
    #     # with open(output_file_path, 'wb') as f:
    #     #     # Write the integers as raw bytes
    #     #     f.write(struct.pack(f'@{len(frame)}H', *frame))

    #     # # <47.5 FPS (I), 35 FPS (H)
    #     # # Create memory-mapped file for writing
    #     # self.large_list = array.array('I', frame)  # 'I' is for unsigned integers https://docs.python.org/3/library/array.html
    #     # # Save to file (binary format)
    #     # with open(output_file_path, 'wb') as f:
    #     #     self.large_list.tofile(f)

    #     # 25 FPS
    #     # self.logger.warning(f"Trying to save to {output_file_path} - IN NEW THREAD")
    #     # img = np.array(frame).reshape(Y, X) # , dtype=np.int32
    #     # np.save(output_file_path, img, allow_pickle=False)

    #     # save_integers_to_file(frame, output_file_path, chunk_size=512)

if __name__ == "__main__":
    """ NOTE: See test_interface.py for the unit test style script. 
    This is called by AdvacamWorker in detectors/advacam_medipix3/advacam_tcp_server.py """

    logger = logging.getLogger(__name__)
    coloredlogs.install(
        level=logging.INFO,
        logger=logger,
        fmt="%(asctime)s ADVACAM %(levelname)s %(funcName)s:%(lineno)d — %(message)s",
    )
    # Create a file handler
    file_handler = logging.FileHandler("advacam_interface.log", mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    # Set a formatter (plain text)
    formatter = logging.Formatter('%(asctime)s ADVACAM %(levelname)s %(funcName)s:%(lineno)d — %(message)s')
    file_handler.setFormatter(formatter)
    # Add file handler to the logger
    logger.addHandler(file_handler)
    logger.critical("------------------------------")
    logger.critical("------------------------------")
    logger.critical("------------------------------")
    logger.critical("LOGGING STARTED")

    logger.debug("Starting the Advacam Medipix3 interface!")
    logger.debug(
        r"Python SDK manual: D:\Documentation\Advacam_USB\Documentation\SDKPythonManual.pdf"
    )
    logger.debug(f"Default host: {AdvacamMedipix3Interface.HOST}")

    sys.argv += ["-platform", "windows:darkmode=2"]
    app = QApplication(sys.argv)

    app_version: str = "1.1.8" # NOTE: This should be updated manually
    application_name: str = "Advacam Medipix3 interface"
    app_id: str = "dcpt.spectral_xray_ct.advacam_medipix3_interface.v" + app_version

    app.setApplicationDisplayName("v" + app_version) # Displays Dobby - vX.Y.Z in the task bar and in the title bar
    app.setApplicationName(application_name + " v" + app_version)
    app.setStyle("Fusion")
    
    app_icon = QIcon()
    app_icon.addFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "advacam.ico"))
    app.setWindowIcon(app_icon)
    
    try:
        from ctypes import windll  # Only exists on Windows...
        windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except ImportError:
        pass
    window = AdvacamMedipix3Window(app, logger)
    app.processEvents()  # Actually render the window contents before blocking
    
    # Connect to the detector
    a = AdvacamMedipix3Interface(logger, window)
    # TODO specify which configuration to load somehow?

    # a.set_exposure_time_s(0.1)
    # a.set_n_triggers(1)
    # a.set_CRW(True)
    # a.set_DAC_all_chips([40,50])
    # a.preview()
    # success = a.do_threshold_scan_th0_keV(np.array([7.0, 10.0, 13.0, 16.0, 19.0, 22.0, 25.0]), 2.0, 2, Path(r"D:\Data\threshold_scan_test"))

    logger.debug("Executing GUI application now")
    sys.exit(app.exec())
