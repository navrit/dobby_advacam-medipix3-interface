import os
import sys
import time
from datetime import datetime
import numpy as np

sys.path.append(r'C:\Software\Advacam\pixetpro_py')


import pypixet  # type: ignore # noqa


def initialize_pypixet():
    '''Initialize pixet core'''
    print('pixet core is initializing...')
    pypixet.start()  # Starting the python pixet
    pixet = pypixet.pixet  # Initializing pixet
    devices_avail = pixet.devicesByType(
        pixet.PX_DEVTYPE_MPX3)  # Get the MPX3 devices connected
    print(f'total devices connected: {len(devices_avail)}')
    for i in range(0, len(devices_avail)):
        if devices_avail[0].fullName() == 'WidePIX B09-W0652-10':
            dev = devices_avail[0]
            # dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
            break
    print(f'{dev.fullName()} is connected....')
    return dev, pixet


def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()


def clbACQ_FINISHED(cnt):
    # print("ACQ_FINISHED", cnt)
    frame = dev.lastAcqFrameRefInc()
    # data = frame.data()
    # print(" Px val mean:", np.mean(data), ", max:", max(data), len(data))
    frame.save(os.path.join(baseFolder, "test-"+str(cnt)+".png"),
               pixet.PX_FTYPE_AUTODETECT, 0)
    curr_time = datetime.now()
    formatted_time = curr_time.strftime('%H:%M:%S.%f')
    print(cnt, formatted_time)
    frame.destroy()


dev, pixet = initialize_pypixet()
dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, clbACQ_FINISHED)
baseFolder = os.path.join('F:\\', 'jasper', 'data',
                          '20230815_pypixet_triggertest')
acq_nr = 0
print("dev.doSimpleAcquisition (5 frames per 1 sec) - start")
# rc = dev.doSimpleAcquisition(5, 0.1, pixet.PX_FTYPE_NONE, "")
rc = dev.doContinuousAcquisition(50, 1, pixet.PX_FTYPE_NONE)
time.sleep(10)
print("dev.doSimpleAcquisition - end:", rc)

disconnect_pypixet(dev, pixet)
