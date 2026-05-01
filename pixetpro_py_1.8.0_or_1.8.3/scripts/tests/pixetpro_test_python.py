import time
import os
import sys

sys.path.append(r'C:\Software\Advacam\pixetpro_py')

import pypixet  # type: ignore # noqa

if __name__ == '__main__':
    save_path = r'F:\Jasper\Data\20230814_pypixet_test\advanced_acq'
    ###################################################################################
    #                        '''SIMPLE ACQUISITION'''
    ###################################################################################
    # print("pixet core init...")
    # pypixet.start()
    # pixet = pypixet.pixet
    # devices = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3)
    # dev = devices[0]
    # dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
    # print("dev.doSimpleAcquisition (3 frames @ 1 sec) - start")
    # start_time = time.time()
    # # print(f'start_time:{start_time}')
    # # rc = dev.doSimpleAcquisition(1, 0.5, pixet.PX_FTYPE_ASCII_FRAME, os.path.join(save_path,"test.txt"))
    # rc = dev.doSimpleAcquisition(1, 0.5, pixet.PX_FTYPE_AUTODETECT, os.path.join(save_path,"test.pbf"))
    # print(f'End_time:{time.time() - start_time} seconds')
    # # rc = dev.doSimpleAcquisition(3, 0.1, pixet.PX_EXT_BINARY_FRAME, "test.pbf")
    # print("dev.doSimpleAcquisition - end:", rc, "(0 is OK)")
    # pixet.exitPixet()  # save settings, correct stop devices and core exit
    # pypixet.exit()
    ###################################################################################
    ###################################################################################

    ###################################################################################
    #                        '''ADVANCED ACQUISITION'''
    ###################################################################################
    # print("pixet core init...")
    # pypixet.start()
    # pixet = pypixet.pixet
    # devices = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3)
    # dev = devices[0]
    # dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
    # start_time = time.time()
    # test = dev.registerEvent(pixet.PX_EVENT_ACQ_FINISHED, 0, print('Acq Started'))
    # print(test)
    # rc = dev.doAdvancedAcquisition(1, 0.1, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
    #                              pixet.PX_FTYPE_ASCII_FRAME, 0, os.path.join(save_path,"test.txt"))
    # rc = dev.doAdvancedAcquisition(1, 0.5, pixet.PX_ACQTYPE_FRAMES,pixet.PX_ACQMODE_NORMAL, pixet.PX_FTYPE_AUTODETECT,
    #                                pixet.PX_FRAMETYPE_U32, os.path.join(save_path,"test.pbf"))
    # print(f'End_time:{time.time() - start_time} seconds')
    # rc = dev.doSimpleAcquisition(3, 0.1, pixet.PX_EXT_BINARY_FRAME, "test.pbf")
    # print("dev.doSimpleAcquisition - end:", rc, "(0 is OK)")
    # pixet.exitPixet()  # save settings, correct stop devices and core exit
    # pypixet.exit()
    ###################################################################################
    ###################################################################################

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
    print(f'Supported Modes: {dev.supportedAcqModes()}')
    print(f'Supported Acq Types: {dev.supportedAcqTypes()}')
    print(f'Shortest Acq Time: {dev.acqTimeMin()}')
    print(f'Longest Acq Time: {dev.acqTimeMax()}')
    print(f'Sensor thickness: {dev.sensorThickness(0)}')
    print(f'Sensor pitch: {dev.sensorPitch(0)}')
    print(f'Sensor type: {dev.sensorType(0)}')

    print(f'Device status {dev.deviceStatusText()}')
    print(f'Is Interpolation: {dev.isInterpolationOfMaskedPixelsEnabled()}')

    pxcfg = dev.pixCfg()
    print(pxcfg.thl(0))
    print(pxcfg.thl(1))
    for i in range(0, 1):
        start_time = time.time()
        rc = dev.doAdvancedIntegralAcquisition(5, 0.1, pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                                               pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, os.path.join(save_path, "test_4550_integrate_adv.txt"))
        # rc = dev.doAdvancedAcquisition(1, 0.5, pixet.PX_ACQTYPE_FRAMES,pixet.PX_ACQMODE_NORMAL, pixet.PX_FTYPE_AUTODETECT,
        #                                pixet.PX_FRAMETYPE_U32, os.path.join(save_path,"test.pbf"))
        print(f'End_time:{time.time() - start_time} seconds')
    # rc = dev.doSimpleAcquisition(3, 0.1, pixet.PX_EXT_BINARY_FRAME, "test.pbf")
    # print("dev.doSimpleAcquisition - end:", rc, "(0 is OK)")

    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()
