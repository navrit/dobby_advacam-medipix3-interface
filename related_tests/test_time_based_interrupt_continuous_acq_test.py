r"""
Windows 10 powershell
(pixetpro) PS C:\Software\Advacam> python .\pixetpro_py\scripts\tests\test_infinite_continuous_acq_test.py
"""

import random
import sys
import time
from typing import Any
from datetime import datetime, timedelta

sys.path.append(r"C:\Software\Advacam\pixetpro_py")
import pypixet  # type: ignore # noqa

dev = None
pixet = None
# last_frame_data = None
# frame = None
global_frame_count = 0
STOP_ACQ = False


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

    global_frame_count += 1
    if local_frame_counter == 0 or local_frame_counter % 100 == 0:
        print(f"{datetime.now()} - {local_frame_counter} | {global_frame_count}")

    assert dev is not None
    frame = dev.lastAcqFrameRefInc()
    # data = frame.data()
    frame.destroy()

    if STOP_ACQ:
        print(f"[CALLBACK] STOPPING ON THIS ITERATION: {local_frame_counter} | {global_frame_count}")
        dev.abortOperation()
        # raise Exception("Manual interrupt test with an exception") # Does nothing
        # dev.unregisterEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, ACQ_FINISHED) # Callbacks stop, acquisition continues
        # dev.unlock(True)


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


def last_error_checker(dev: Any, error_0: str, source: str) -> str:
    error_1 = dev.lastError()
    if error_0 != error_1:
        print(f"Last error | {source} | {error_1} | Current status = {dev.deviceStatusText()}")
    return error_1


def start_acquisition(dev: Any, exposure_time_s: float, acqMode: int, N: int) -> None:
    global STOP_ACQ
    global global_frame_count

    T_0 = datetime.now()
    DT = random.randint(10, 60)
    T_1 = T_0 + timedelta(seconds=DT)
    # dev.lockDevice()
    frame_buffer_N = 1000
    print(
        f"-----------\nPlanning to stop at {T_1}\nN={N} | Running acq. - exposure time = {exposure_time_s} s - frame buffer N = {frame_buffer_N}")
    rc = dev.doContinuousAcquisition(frame_buffer_N, exposure_time_s, acqMode)
    # n_triggers = 100000
    # rc = dev.doSimpleAcquisition(n_triggers, exposure_time_s, pixet.PX_FTYPE_NONE, "")
    if rc != 0:
        print(f"[ERROR] in acq. | rc = {rc}")

    time.sleep(exposure_time_s)  # Wait for the acquisition to actually start
    print("Waiting now...")
    while dev.isAcquisitionRunning():
        time.sleep(0.001)
        if datetime.now() >= T_1:
            # Runs once, the first iteration
            if not STOP_ACQ:
                print(f"[MAIN] Request stop at {datetime.now()}")
            # Actual stop condition, this is a global variable
            STOP_ACQ = True
    print(f"[MAIN] Stopped at {datetime.now()} | Acq. not running")
    # while dev.isBusy():
    #     time.sleep(0.001)
    # print("Not busy")

    print("[ACQ. DONE]")
    STOP_ACQ = False
    global_frame_count = 0


dev, pixet = init_pypixet()


# 100k x 0.02 s ~= 30 mins
n_triggers = 100000
exposure_time_s = 0.02
THL = [7.0]
CRW = True
OPM = pixet.PX_MPX3_OPM_SPM_2CH
acqMode = pixet.PX_ACQMODE_CONTINUOUS


last_error: str = dev.lastError()
if last_error != "":
    print(f"init_pypixet() | Last error = {last_error}")

is_connected = dev.isConnected()
last_error = last_error_checker(dev, last_error, "dev.isConnected()")
is_busy = dev.isBusy()
last_error = last_error_checker(dev, last_error, "dev.isBusy()")
is_device_locked = dev.isDeviceLocked()
last_error = last_error_checker(dev, last_error, "dev.isDeviceLocked()")

assert is_connected == True
assert is_busy == False
if is_device_locked:
    print(f"Device was locked, trying to unlock without force")
    force = False
    dev.unlockDevice(force)
    last_error = last_error_checker(dev, last_error, "dev.unlockDevice(force=False)")
    if dev.isDeviceLocked():
        last_error = last_error_checker(dev, last_error, "dev.isDeviceLocked()")
        print(f"Failed to unlock without force, trying with force")
        force = True
        dev.unlockDevice(force)
        last_error = last_error_checker(dev, last_error, "dev.unlockDevice(force=True)")
    assert is_device_locked == False
    if force:
        print(f"Successfully unlocked a locked device with FORCE")
    else:
        print(f"Successfully unlocked a locked device, NO force used")

config_path = r"C:\Software\Advacam\pixetpro_py\ARCHIVE\factory\WidePIX-D05-W0652-10.xml"
print(f"Loading configuration from path: {config_path}")
dev.loadConfigFromFile(config_path)
last_error = last_error_checker(dev, last_error, "dev.loadConfigFromFile(config_path)")


print("Aborting operation, just in case a long acquisition is still running on the detector")
dev.abortOperation()
last_error = last_error_checker(dev, last_error, "dev.abortOperation()")


dev.setContinuousReadWrite(CRW)
last_error = last_error_checker(dev, last_error, f"dev.setContinuousReadWrite({CRW})")
actual_state = bool(dev.isContinuousReadWriteEnabled())
print(f"Set CRW: {CRW} | actual state = {actual_state}")
if CRW != actual_state:
    raise Exception(f"Could not set CRW successfully,\nSet CRW: {CRW} | actual state = {actual_state}")

dev.setOperationMode(OPM)  # NOT SURE IF IT SHOULD BE 1CH or 2CH, bad documentation ##########
last_error = last_error_checker(dev, last_error, f"dev.setOperationMode({OPM})")

# dev.setGain(pixet.PX_MPX3_GAIN_HIGH)
# dev.setCounterDepth(2)
# dev.setThreshold(pixet.PX_CHIP_ALL, 0, THL[0], pixet.PX_THLFLG_ENERGY)

dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, ACQ_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_SERIE_FINISHED, 0, ACQ_SERIE_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_MEAS_FINISHED, 0, ACQ_MEAS_FINISHED)
dev.registerEvent(pixet.PX_EVENT_ACQ_ABORTING, 0, ACQ_ABORTING)
dev.registerEvent(pixet.PX_EVENT_ACQ_ABORTED, 0, ACQ_ABORTED)
dev.registerEvent(pixet.PX_EVENT_ACQ_FAILED, 0, ACQ_FAILED)

sense(dev)
try:
    for i in range(4):
        start_acquisition(dev, exposure_time_s, acqMode, i)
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
