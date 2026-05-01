import os
import sys
import time
from datetime import datetime
import numpy as np
import pandas as pd  # type: ignore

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
        if devices_avail[i].fullName() == 'WidePIX B09-W0652-10':
            dev = devices_avail[i]
            dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
            break
    print(f'{dev.fullName()} is connected....')
    return dev, pixet


def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()


ntriggers = 1
exposureTime = 1.0

THL = [8.0]


baseFolder = os.path.join('F:\\', 'jasper', 'data',
                          '20230911_xray_source_test_cold')
if not os.path.exists(baseFolder):
    os.makedirs(baseFolder)
# time.sleep(60)
for k in range(0, 2):
    outFolder = os.path.join(baseFolder, f'meas_{k}')
    if not os.path.exists(outFolder):
        os.makedirs(outFolder)

    dev, pixet = initialize_pypixet()
    dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
    dev.setCounterDepth(3)
    dev.setThreshold(pixet.PX_CHIP_ALL, 0, THL[0], pixet.PX_THLFLG_ENERGY)
    data = []
    data.append(['proj', 'time', 'acqtime', 'temp',
                'temp1', 'temp2', 'bias_V', 'bias_uA'])
    print('proj', 'time', 'acqtime', 'temp', 'temp1',
          'temp2', 'bias_V', 'bias_uA', sep=';')
    for j in range(0, 500):
        outputFile = os.path.join(
            outFolder, f'projection_{str(j).zfill(5)}_{THL[0]}.txt')
        start_time = time.time()
        rc = dev.doSimpleAcquisition(
            ntriggers, exposureTime, pixet.PX_FTYPE_ASCII_FRAME, outputFile)  # type: ignore
        # rc = dev.doSimpleIntegralAcquisition(ntriggers, exposureTime, pixet.PX_FTYPE_BINARY_FRAME, outputFile)  # type: ignore
        # rc = dev.doAdvancedAcquisition(
        #                 ntriggers, exposureTime, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
        #                             pixet.PX_FTYPE_BINARY_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
        # rc = dev.doAdvancedIntegralAcquisition(
        #                 ntriggers, exposureTime, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
        #                             pixet.PX_FTYPE_BINARY_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore

        # rc = dev.doAdvancedIntegralAcquisition(
        #                 ntriggers, exposureTime, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
        #                             pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
        acqTime = np.round(time.time() - start_time, 3)
        curr_time = datetime.now()
        formatted_time = curr_time.strftime('%H:%M:%S.%f')
        bias_V = dev.biasVoltageSense()
        bias_uA = dev.biasCurrentSense()
        pars = dev.parameters()  # .params()
        temp = pars.get("Temperature").getDouble()
        temp1 = pars.get("Temp1").getString()
        temp2 = pars.get("Temp2").getString()
        data.append([str(j), formatted_time, acqTime, temp,
                    temp1, temp2, bias_V, bias_uA])
        print(j, formatted_time, acqTime, temp,
              temp1, temp2, bias_V, bias_uA, sep=';')
        # time.sleep(0.1)

    df = pd.DataFrame(data)
    df.to_excel(os.path.join(baseFolder, f'data_{k}.xlsx'))
    print('Sheet saved!!!')
    disconnect_pypixet(dev, pixet)
    if k < 1:
        time.sleep(60)
