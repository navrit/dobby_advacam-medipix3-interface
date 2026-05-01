import os
import sys

import time
import numpy as np
import pandas as pd  # type: ignore

sys.path.append(r'C:\Software\Advacam\pixetpro_py')
import pypixet  # type: ignore # noqa

print('pixet core is initializing...')
pypixet.start()  # Starting the python pixet
pixet = pypixet.pixet  # Initializing pixet
devices_avail = pixet.devicesByType(
    pixet.PX_DEVTYPE_MPX3)  # Get the MPX3 devices connected
print(f'total devices connected: {len(devices_avail)}')
for i in range(0, len(devices_avail)):
    if devices_avail[0].fullName() == 'WidePIX B09-W0652-10':
        dev = devices_avail[0]
        dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
        break
print(f'{dev.fullName()} is connected....')

mode = ['SPM_1CH', 'SMP_2CH']
int_img = [1, 5, 10, 20, 40, 80, 160]
exp_time = 0.2
low_thresh = 7
high_thresh = 10

for i in range(0, len(mode)):
    baseFolder = os.path.join('F:\\', 'jasper', 'data',
                              '20230822_pypixet_modes_test_1Gbit', mode[i])
    if i == 0:
        dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
        dev.setThreshold(pixet.PX_CHIP_ALL, 0, low_thresh,
                         pixet.PX_THLFLG_ENERGY)
    elif i == 1:
        print('I am doing SPM 2 Channel')
        dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
        dev.setThreshold(pixet.PX_CHIP_ALL, 0, low_thresh,
                         pixet.PX_THLFLG_ENERGY)
        dev.setThreshold(pixet.PX_CHIP_ALL, 1, high_thresh,
                         pixet.PX_THLFLG_ENERGY)
    elif i == 2:
        dev.setContinuousReadWrite(1)
        dev.setThreshold(pixet.PX_CHIP_ALL, 0, low_thresh,
                         pixet.PX_THLFLG_ENERGY)
        dev.setThreshold(pixet.PX_CHIP_ALL, 1, high_thresh,
                         pixet.PX_THLFLG_ENERGY)
    data = []
    for j in range(0, 4):
        print(f'Current Depth Counter:{j}')
        dev.setCounterDepth(j)
        for k in range(0, len(int_img)):
            print(f'Currently in k: {k+1} of {len(int_img)}')
            save_file_name = os.path.join(
                baseFolder, mode[i] + '_bit_depth' + str(j) + '_integrate_' + str(k) + '.txt')
            start_time = time.time()
            dev.doAdvancedIntegralAcquisition(int_img[k], exp_time, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                                              pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, save_file_name)
            data.append(np.round(time.time() - start_time, 3))
    df = pd.DataFrame(data)
    df.to_excel(os.path.join(baseFolder, mode[i]+'.xlsx'), sheet_name=mode[i])
    print('Sheet saved!!!')


pixet.exitPixet()  # save settings, correct stop devices and core exit
print(f'{dev.fullName()} device disconnected...')
print('Exiting Python pixetpro...')
pypixet.exit()
