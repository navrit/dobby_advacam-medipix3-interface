# (pixetpro) PS C:\Software\Navrit\dobby\dobby\detectors\advacam_medipix3\related_tests>
#                                       python .\test_readout_and_preview_both_channels_SPM_SRW.py
"""
The point is to readout 2 channels and show both of them
"""

import sys
from datetime import datetime
import time

from matplotlib import pyplot as plt
import numpy as np

sys.path.append(r"C:\Software\Advacam\pixetpro_py")
import pypixet  # type: ignore # noqa

dev = None
pixet = None
# last_frame_data = None
# frame = None
global_frame_count = 0
STOP_ACQ = False

last_frame_thl0 = None # type: ignore
last_frame_thl1 = None # type: ignore


def sense(DEVICE):
    bias_V = DEVICE.biasVoltageSense()
    leakage_current_uA = DEVICE.biasCurrentSense()
    pars = DEVICE.parameters()
    temp = pars.get("Temperature").getDouble()
    temp1 = pars.get("Temp1").getString()
    temp2 = pars.get("Temp2").getString()
    print(datetime.now(), temp, temp1, temp2, bias_V, leakage_current_uA, sep=" | ")


def init_pypixet():
    """ Initialise pixet core """

    print("pixet core is initialising...")
    pypixet.start()  # Starting the python pixet
    pixet = pypixet.pixet  # Initializing pixet
    devices_avail = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3)  # Get the MPX3 devices connected
    print(f"Total devices connected: {len(devices_avail)}")
    for i in range(0, len(devices_avail)):
        dev_full_name = devices_avail[i].fullName()
        if dev_full_name == "WidePIX D05-W0652-10":
            dev = devices_avail[i]
            print(f"{dev.fullName()} is connected....")
            return dev, pixet
        else:
            print(f"Unexpected device found: {dev_full_name}")
    raise Exception("Could not find any devices, another process may be connected to the detector already.")


def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f"{dev.fullName()} device disconnected...")
    print("Exiting Python pixetpro...")
    pypixet.exit()


def ACQ_FINISHED(local_frame_counter: int) -> None:
    global dev
    global global_frame_count
    global STOP_ACQ

    global last_frame_thl0
    global last_frame_thl1

    global_frame_count += 1
    # if local_frame_counter == 0 or local_frame_counter % 100 == 0:
    print(f"{datetime.now()} - {local_frame_counter} | {global_frame_count}")

    assert dev is not None
    frame = dev.lastAcqFrameRefInc()

    if frame.subFrameCount() > 0:
        for idx, sfr in enumerate(frame.subFrames()):  # type: ignore
            print(" Subframe:", sfr.frameName(), " | min", sfr.min(), 'median', sfr.median(), 'max', sfr.max())
            data = sfr.data()
            if idx == 0:
                last_frame_thl0 = data
            elif idx == 1:
                last_frame_thl1 = data
            else:
                raise Exception("Fuuuu, idx = ", idx)
            sfr.destroy()
    else:
        print("No subframes")

    frame.destroy()

    if STOP_ACQ:
        print(f"[CALLBACK] STOPPING ON THIS ITERATION: {local_frame_counter} | {global_frame_count}")
        dev.abortOperation()


def ACQ_SERIE_FINISHED(N_finished_series):
    print(f"ACQ_SERIE_FINISHED at {datetime.now()} | {N_finished_series}")


def ACQ_MEAS_FINISHED(return_value):
    print(f"ACQ_MEAS_FINISHED at {datetime.now()}")
    if return_value != 0:
        # Acquisition aborted - not exactly an error is it
        if return_value == -1007:
            return
        print(f"Error code = {return_value}")


def ACQ_ABORTING(return_value):
    """ Is actually called when interrupting the acquisition by a keyboard interrupt """
    print(f"ACQ_ABORTING at {datetime.now()} | {return_value}")
    if return_value != 0:
        print(f"Error code = {return_value}")


def ACQ_ABORTED(return_value):
    print(f"ACQ_ABORTED at {datetime.now()} | {return_value}")
    if return_value != 0:
        print(f"Error code = {return_value}")


def ACQ_FAILED(return_value):
    print(f"ACQ_FAILED at {datetime.now()} | {return_value}")
    if return_value != 0:
        # Acquisition aborted - not exactly an error is it
        if return_value == -1007:
            return
        print(f"Error code = {return_value}")
        assert dev is not None
        last_error = dev.lastError()
        print(f"Last error = {last_error}")


def last_error_checker(dev, error_0: str, source: str) -> str:
    error_1 = dev.lastError()
    if error_0 != error_1:
        print(f"Last error | {source} | {error_1} | Current status = {dev.deviceStatusText()}")
    return error_1


dev, pixet = init_pypixet()

n_triggers = 1
exposure_time_s = 0.02
THL = [7.0, 25.0]
CRW = False
OPM = pixet.PX_MPX3_OPM_SPM_2CH
acqMode = pixet.PX_ACQMODE_CONTINUOUS  # PX_ACQMODE_NORMAL


last_error: str = dev.lastError()
if last_error != "":
    print(f"init_pypixet() | Last error = {last_error}")

config_path = r"C:\Software\Advacam\pixetpro_py\ARCHIVE\factory\WidePIX-D05-W0652-10.xml"
print(f"Loading configuration from path: {config_path}")
dev.loadConfigFromFile(config_path)
last_error = last_error_checker(dev, last_error, "dev.loadConfigFromFile(config_path)")


dev.setContinuousReadWrite(CRW)
last_error = last_error_checker(dev, last_error, f"dev.setContinuousReadWrite({CRW})")
actual_state = bool(dev.isContinuousReadWriteEnabled())
print(f"Set CRW: {CRW} | actual state = {actual_state}")
if CRW != actual_state:
    raise Exception(f"Could not set CRW successfully,\nSet CRW: {CRW} | actual state = {actual_state}")

dev.setOperationMode(OPM)  # NOT SURE IF IT SHOULD BE 1CH or 2CH, bad documentation ##########
last_error = last_error_checker(dev, last_error, f"dev.setOperationMode({OPM})")

dev.setGain(pixet.PX_MPX3_GAIN_HIGH)
dev.setCounterDepth(2)
dev.setThreshold(pixet.PX_CHIP_ALL, 0, THL[0], pixet.PX_THLFLG_ENERGY)
dev.setThreshold(pixet.PX_CHIP_ALL, 1, THL[1], pixet.PX_THLFLG_ENERGY)

dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, ACQ_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_SERIE_FINISHED, 0, ACQ_SERIE_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_MEAS_FINISHED, 0, ACQ_MEAS_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_ABORTING, 0, ACQ_ABORTING)
dev.registerEvent(pixet.PX_EVENT_ACQ_ABORTED, 0, ACQ_ABORTED)
dev.registerEvent(pixet.PX_EVENT_ACQ_FAILED, 0, ACQ_FAILED)

sense(dev)
try:
    # rc = dev.doSimpleAcquisition(n_triggers, exposure_time_s,  pixet.PX_FTYPE_NONE,
    #                              "")  # count, time, fileType, fileName

    rc = dev.doContinuousAcquisition(1000, exposure_time_s, acqMode)
    time.sleep(1)
    dev.abortOperation()
    while dev.isAcquisitionRunning():
        time.sleep(1)
        STOP_ACQ = True
        print("Waiting...")

    if last_frame_thl0 is not None:
        plt.title("THL0")
        plt.imshow(np.array(last_frame_thl0).reshape(512, 1280))
        plt.show()
    if last_frame_thl1 is not None:
        plt.title("THL1")
        plt.imshow(np.array(last_frame_thl1).reshape(512, 1280))
        plt.show()
except Exception as e:
    print(f"{datetime.now()} - Exception = {e}")
    try:
        last_error = dev.lastError()
        print(f"Last error = {last_error}")
    except Exception as e1:
        print(e1)
finally:
    sense(dev)
    disconnect_pypixet(dev, pixet)
