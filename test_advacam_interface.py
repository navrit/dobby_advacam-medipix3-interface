r"""
(base) PS C:\Software\Navrit\dobby\dobby\detectors\advacam_medipix3>
    cd dobby\detectors\advacam_medipix3
    C:\Users\Medipix3_Bois\miniconda3\envs\pixetpro\python.exe .\test_advacam_interface.py

NOTE: VS Code, pin Python extension to 2024.2.1 to use the debugger. Python 3.7 is EOL and new versions of extensions are broken for it.
"""

import logging as l
import os
import sys
from datetime import datetime
from time import sleep
from typing import List, Union
import coloredlogs
from PySide6.QtWidgets import QApplication

# sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) #noqa
from advacam_interface import (
    AdvacamMedipix3Interface,
    AdvacamMedipix3Window,
)

def do_continuous_acquisition_and_interrupt(
        logger: l.Logger,
        interface: AdvacamMedipix3Interface,
        exposure_time_s: float,
        frame_interrupt_N: int = 100,
        frame_buffer_N: int = 100000):

    assert interface.PIXET is not None
    acqMode = interface.PIXET.PX_ACQMODE_CONTINUOUS
    logger.info(
        f"Try to run a continuous acquisition: buffer size = {frame_buffer_N} | exp. time = {exposure_time_s} s")
    assert interface.DEVICE is not None, ("interface.DEVICE was None")

    while interface.DEVICE.isBusy():
        logger.info("Waiting for not busy...")
        sleep(1.0)
    logger.info(f"Device is ready to goooo!!! exposure_time_s = {exposure_time_s}")

    # BLOCKING
    # rc = interface.DEVICE.doSimpleAcquisition(50, exposure_time_s, interface.PIXET.PX_FTYPE_NONE, "") # count, time, fileType, fileName
    # NOT BLOCKING
    rc = interface.DEVICE.doContinuousAcquisition(frame_buffer_N, exposure_time_s, acqMode)
    logger.info("Continuous acq. DONE")
    # Actually is useful to check before and after doContinuousAcquisition in case it crashes in this call
    assert interface.DEVICE is not None, ("interface.DEVICE was None")
    logger.warning("Continuous acquisition running...")
    if rc != 0:
        logger.error(
            f"doContinuousAcquisition error | rc = {rc} | last error = {interface.DEVICE.lastError()}")

    cnt = 0
    assert interface.DEVICE is not None
    while (interface.DEVICE.isAcquisitionRunning()):
        if cnt < frame_interrupt_N:
            # logger.info("Waiting for end...")
            cnt += 1
            sleep(exposure_time_s)
        elif cnt == frame_interrupt_N:
            success = interface.abort_operation()
            if success:
                logger.info(f"Abort operation success: {success}")
            else:
                logger.error(f"Abort operation failed: {success}")
        else:
            logger.critical(
                f"Frame counter > frame_interrupt_N ({frame_interrupt_N}), should have exited by now. Force break, BAD, should never happen")
            break
    logger.warning(f"Stopped at {datetime.now()} | Acq. not running")

def do_SPM_then_CSM_acquisition_continuous_and_interrupt(
        logger: l.Logger,
        interface: AdvacamMedipix3Interface,
        img_set: int,
        exposure_time_s: float,
        frame_interrupt_N: int = 10) -> None:

    t_interrupt_after_s = exposure_time_s * frame_interrupt_N

    logger.warning("Set SPM")
    interface.set_CRW_CSM_OPM(CRW=True, CSM=False)
    success = interface.start_acquisition(img_set, "test_SPM")
    if not success:
        logger.error("Failed to start acquisition in SPM mode, exiting")
        return
    # do_continuous_acquisition_and_interrupt(
    #     logger, interface, exposure_time_s, frame_interrupt_N, frame_buffer_N)
    
    sleep(t_interrupt_after_s)
    interface.abort_operation()  # Ensure we stop the SPM acquisition before switching to CSM

    logger.warning("Set CSM")
    interface.set_CRW_CSM_OPM(CRW=True, CSM=True)
    # do_continuous_acquisition_and_interrupt(
    #     logger, interface, exposure_time_s, frame_interrupt_N, frame_buffer_N)
    success = interface.start_acquisition(img_set + 1, "test_CSM")
    if not success:
        logger.error("Failed to start acquisition in CSM mode, exiting")
        return
    sleep(t_interrupt_after_s)
    interface.abort_operation()

if __name__ == "__main__":
    logger = l.getLogger(__name__)
    coloredlogs.install(level=l.INFO, logger=logger,
                        fmt="%(asctime)s TEST %(lineno)d — %(message)s")

    logger.critical("Testing the Advacam Medipix3 interface!")
    logger.critical(
        r"Python SDK manual: D:\Documentation\Advacam_USB\Documentation\SDKPythonManual.pdf")
    logger.critical(
        f"Default host: {AdvacamMedipix3Interface.HOST}")
    
    sys.argv += ["-platform", "windows:darkmode=2"]
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.processEvents()
    adv_window = AdvacamMedipix3Window(app, logger)

    # Configuration variables
    save_path: str = "D:\\Data\\"
    filename_prefix: str = os.path.join(
        save_path, "ACQUISITION_TEST")
    save_single_frames: bool = False

    # Define keV or DAC lists per threshold
    keV: bool = True

    th_list: List[Union[int, float]] = [-1, -1]
    if keV:
        # keV according to Advacam's internal calibration numbers
        th_list = [7.0, 10.0]
    else:
        # Direct, uncalibrated DAC units
        th_list = [39, 69]

    n_triggers: int = 1
    exposure_time_s: float = 0.1
    n_chips: int = 10
    n_thresholds: int = 2
    # n_open_images: int = 3
    CRW: bool = False

    # Connect to the detector
    adv_window.append_text_box("Loading PIXet...")
    ADV = AdvacamMedipix3Interface(logger)
    adv_window.append_text_box("Finished loading PIXet...")
    # TODO specify which configuration to load somehow?

    adv_window.append_text_box("Test: Get DACs")
    logger.debug(f"Starting DACs, th0 = {ADV.get_all_th_DACS(0)}")
    logger.debug(f"Starting DACs, th1 = {ADV.get_all_th_DACS(1)}")
    adv_window.append_text_box("Test: Set DACs")

    for c in range(n_chips):
        for th in range(len(th_list)):
            dac_value = int(th_list[th])
            ADV.set_DAC_chip_th(c, th, dac_value)

    adv_window.append_text_box("Test: Get DACs")
    logger.debug(f"Starting DACs, th0 = {ADV.get_all_th_DACS(0)}")
    logger.debug(f"Starting DACs, th1 = {ADV.get_all_th_DACS(1)}")

    adv_window.append_text_box("Test: Get DACs")
    logger.debug(f"Starting DACs, th0 = {ADV.get_all_th_DACS(0)}")
    logger.debug(f"Starting DACs, th1 = {ADV.get_all_th_DACS(1)}")
    adv_window.append_text_box("Test: Set DACs")

    ADV.set_DAC_all_chips([33, 44])  # NOTE: HAS BEEN UPDATED - CHECK IF THIS IS CORRECT

    adv_window.append_text_box("Test: Get DACs")
    logger.debug(f"Starting DACs, th0 = {ADV.get_all_th_DACS(0)}")
    logger.debug(f"Starting DACs, th1 = {ADV.get_all_th_DACS(1)}")

    adv_window.append_text_box("Test: Set and get DACs")
    ADV.test_set_and_get_DAC()
    """ TODO Other tests """

    # Configure the detector and setup the acquisition
    ADV.set_save_path(filename_prefix)
    os.makedirs(filename_prefix, exist_ok=True)

    ADV.set_n_triggers(n_triggers)
    ADV.set_exposure_time_s(exposure_time_s)
    ADV.set_save_single_frames(save_single_frames)
    if keV:
        for th, keV_value in enumerate(th_list):
            ADV.set_keV_all_chips(keV_value, th)
    else:
        # NOTE: HAS BEEN UPDATED - CHECK IF THIS IS CORRECT
        ADV.set_DAC_all_chips(th_list)  # type: ignore

    msg = "Ready for connection from Dobby"
    adv_window.append_text_box(msg)
    logger.warning(msg)

    msg = "Starting with acquisition now"
    adv_window.append_text_box(msg)
    logger.warning(msg)

    # a.preview()
    
    app.processEvents()

    do_continuous_acquisition_and_interrupt(logger, ADV, exposure_time_s)
    
    app.processEvents()
    sleep(2.0)
    app.processEvents()

    do_continuous_acquisition_and_interrupt(logger, ADV, exposure_time_s)

    app.processEvents()

    for i in range(0, 10, 2):
        logger.warning(f"Test {i} | Set SPM/CSM, continuous acquisition and interrupt")
        do_SPM_then_CSM_acquisition_continuous_and_interrupt(
            logger, ADV, i, exposure_time_s, frame_interrupt_N=100)
        app.processEvents()
    logger.info("SPM/CSM continuous acquistion test finished.")

    logger.info("Executing GUI application now")
    sys.exit(app.exec())
