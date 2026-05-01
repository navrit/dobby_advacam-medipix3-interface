import pandas as pd  # type: ignore
import numpy as np
import time
import os
import sys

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
        dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
        break
print(f'{dev.fullName()} is connected....')


int_img = 10
exp_time = 0.1
low_thresh = 7
high_thresh = 10
nr_imgs = 10

baseFolder = os.path.join('F:\\', 'jasper', 'data',
                          '20230907_speedtest', '10_2ch_12bit_10_3')
print('I am doing SPM 2 Channel')
# dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
dev.setContinuousReadWrite(1)
# dev.setGain(pixet.PX_MPX3_GAIN_HIGH)
dev.setThreshold(pixet.PX_CHIP_ALL, 0, low_thresh, pixet.PX_THLFLG_ENERGY)
dev.setThreshold(pixet.PX_CHIP_ALL, 1, high_thresh, pixet.PX_THLFLG_ENERGY)
dev.setCounterDepth(2)
overall_start_time = time.time()
data = []
for j in range(nr_imgs):
    save_file_name = os.path.join(
        baseFolder, 'proj_' + str(j).zfill(3) + '.txt')
    start_time = time.time()
    # dev.doAdvancedAcquisition(int_img, exp_time, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
    #                     pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, save_file_name)

    dev.doAdvancedIntegralAcquisition(int_img, exp_time, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_CONTINUOUS,
                                      pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, save_file_name)
    print(j, dev.isContinuousReadWriteEnabled())
    data.append(np.round(time.time() - start_time, 3))
data.append(np.round(time.time() - overall_start_time, 3))
df = pd.DataFrame(data)
df.to_excel(os.path.join(baseFolder, 'time.xlsx'), sheet_name='100_1ch_cont')
print('Sheet saved!!!')

pixet.exitPixet()  # save settings, correct stop devices and core exit
print(f'{dev.fullName()} device disconnected...')
print('Exiting Python pixetpro...')
pypixet.exit()
