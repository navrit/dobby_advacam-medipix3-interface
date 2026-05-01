import os
import sys
import time
from datetime import datetime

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
    # print(dev.acqFrameCount())
    # time.sleep(1)
    frame = dev.lastAcqFrameRefInc()
    frame.save(os.path.join(
        baseFolder, f'frame_{cnt}.txt'), pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_FRAMESAVE_SUBFRAMES_SAVEMAINFRAME)
    # print('framecount= ',frame.subFrameCount(), frame.isLocked(), frame.byteSize())
    # data = frame.data()
    # print("  Px val min:", min(data), ", max:", max(data), data.shape)
    # print("ACQ_FINISHED", cnt)

    print(cnt, datetime.now().strftime('%H:%M:%S.%f'))

    # frame = dev.acqFrameRefInc(1)

    # np.save(os.path.join(baseFolder, 'proj_'+str(acq_nr).zfill(3)+'.npy'),data)
    acq_nr += 1
    frame.destroy()


def clbACQ_MEAS_STARTED(cnt):
    print("ACQ_MEAS_STARTED", cnt)
    curr_time = datetime.now()
    formatted_time = curr_time.strftime('%H:%M:%S.%f')
    print(formatted_time)


ntriggers = 5
exposureTime = 0.2
# projections = 5
buffCount = 10
acq_nr = 0
# baseFolder = os.path.join('F:\\','jasper', 'data', '20230815_pypixet_triggertest')
baseFolder = os.path.join('F:\\', 'jasper', 'data',
                          '20230907_pypixet_continuous_test', 'test_cntmode')
if not os.path.exists(baseFolder):
    os.makedirs(baseFolder)

dev, pixet = initialize_pypixet()
dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
# dev.setGain(pixet.PX_MPX3_GAIN_HIGH)
dev.setContinuousReadWrite(1)
dev.setCounterDepth(2)

dev.setThreshold(pixet.PX_CHIP_ALL, 0, 7.0, pixet.PX_THLFLG_ENERGY)
# dev.setThreshold(pixet.PX_CHIP_ALL,1,9.0,pixet.PX_THLFLG_ENERGY)
# outputFile = os.path.join(baseFolder, 'testprojection.txt')
dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, clbACQ_FINISHED)
print('I am at step 1')
# dev.registerEvent(pixet.PX_EVENT_ACQ_MEAS_STARTED, 0, clbACQ_MEAS_STARTED)
# print('I am at step 2')
rc = dev.doContinuousAcquisition(
    buffCount, exposureTime, pixet.PX_ACQTYPE_FRAMES)
# rc = dev.doSimpleAcquisition(ntriggers, exposureTime, pixet.PX_FTYPE_NONE, "")

print("dev.doSimpleAcquisition - end:", rc)
# for i in range(0,1):
#     print('I am in the loop')
#     rc = dev.doSimpleAcquisition(ntriggers, exposureTime, pixet.PX_ACQTYPE_FRAMES, "")
#     # rc = dev.doAdvancedIntegralAcquisition(ntriggers, exposureTime, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
#     #                             pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
time.sleep(30)
# print('I am outside the loop')
disconnect_pypixet(dev, pixet)
