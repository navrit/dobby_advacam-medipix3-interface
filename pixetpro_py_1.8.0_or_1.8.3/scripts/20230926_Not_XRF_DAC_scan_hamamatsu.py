import os
import sys
import time
import json
import numpy as np
from superdict import SuperDict  # type: ignore

sys.path.append(r'C:\Software\Advacam\pixetpro_py')

import pypixet  # type: ignore # noqa
import helper_functions as h  # type: ignore # noqa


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
            dev.setOperationMode(pixet.PX_MPX3_OPM_CSM)
            print('Setting in 2CH mode')
            # dev.setCounterDepth(3)
            print(f'{dev.fullName()} is connected....')
            break
    return dev, pixet


def detector_ASI():
    detectorspecs = SuperDict()
    detectorspecs['type'] = "ASI_medipix3"
    detectorspecs['n_chips'] = 4
    detectorspecs['n_counters'] = 2
    detectorspecs['layout'] = [[0, 1], [3, 2]]
    detectorspecs['dimensions_y_x_px'] = [512, 512]
    detectorspecs['pixel_pitch_mm'] = 0.055
    detectorspecs['gap_size_px'] = 4
    detectorspecs['rotation_correction_xy_yz_zx_degrees'] = [0.0, 0.0, 0.0]
    detectorspecs['offset_from_central_axis_x_y_z_mm'] = [0.0, 0.0, 0.0]
    return detectorspecs


def detector_ADVACAM():
    detectorspecs = SuperDict()
    detectorspecs['type'] = "ADVACAM_widepix"
    detectorspecs['n_chips'] = 4
    detectorspecs['n_counters'] = 2
    # [[6, 8, 0, 2, 4], [7, 9, 1, 3, 5]]
    detectorspecs['layout'] = [[5, 3, 1, 6, 8], [4, 2, 0, 7, 9]]
    detectorspecs['dimensions_y_x_px'] = [512, 512]
    detectorspecs['pixel_pitch_mm'] = 0.055
    detectorspecs['gap_size_px'] = 2
    detectorspecs['rotation_correction_xy_yz_zx_degrees'] = [0.0, 0.0, 0.0]
    detectorspecs['offset_from_central_axis_x_y_z_mm'] = [0.0, 0.0, 0.0]
    return detectorspecs


def scan_setup(detector, xray_source: str, kVp: float, uA: float):
    scan_setup_dict = SuperDict()
    if detector == "ASI":
        scan_setup_dict["detector"] = detector_ASI()
    elif detector == "ADVACAM":
        scan_setup_dict["detector"] = detector_ADVACAM()

    scan_setup_dict["xray_source"] = SuperDict()
    scan_setup_dict["xray_source"]["type"] = xray_source
    scan_setup_dict["xray_source"]["kVp"] = kVp
    scan_setup_dict["xray_source"]["uA"] = uA

    return scan_setup_dict


def get_dac_values(dev, pixet, threshold_counter):
    thX_0 = dev.threshold(0, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_1 = dev.threshold(1, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_2 = dev.threshold(2, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_3 = dev.threshold(3, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_4 = dev.threshold(4, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_5 = dev.threshold(5, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_6 = dev.threshold(6, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_7 = dev.threshold(7, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_8 = dev.threshold(8, threshold_counter, pixet.PX_THLFLG_NONE)
    thX_9 = dev.threshold(9, threshold_counter, pixet.PX_THLFLG_NONE)
    return [thX_0, thX_1, thX_2, thX_3, thX_4, thX_5, thX_6, thX_7, thX_8, thX_9]


def acquire_proj_images(dev, pixet, DAC: bool, lowThresh=[], highThresh=[], ntriggers=[], exposureTime=[], image_set=0):
    scan_dict = SuperDict()
    assert len(
        lowThresh) > 0, (f"Low threshold list should be at least 1 long! -->: {lowThresh}")
    assert len(lowThresh) == len(
        exposureTime), (f"Low threshold list should be the same length as the exposure time --> {len(lowThresh)} : {len(exposureTime)}")
    counter = 0

    for binCount in range(0, len(lowThresh)):
        if DAC:
            h.set_DAC_all_chips(pixet, dev, 0, lowThresh[binCount])
            h.set_DAC_all_chips(pixet, dev, 1, highThresh[binCount])
            # dev.setThreshold(pixet.PX_CHIP_ALL,0,lowThresh[binCount],pixet.PX_THLFLG_NONE)
            # dev.setThreshold(pixet.PX_CHIP_ALL,1,highThresh[binCount],pixet.PX_THLFLG_NONE)
        else:
            h.set_keV_all_chips(pixet, dev, 0, lowThresh[binCount])
            h.set_keV_all_chips(pixet, dev, 1, highThresh[binCount])
            # dev.setThreshold(pixet.PX_CHIP_ALL,0,lowThresh[binCount],pixet.PX_THLFLG_ENERGY)
            # dev.setThreshold(pixet.PX_CHIP_ALL,1,highThresh[binCount],pixet.PX_THLFLG_ENERGY)

        cur_img = SuperDict()
        threshold_dict = SuperDict()
        th0 = SuperDict()
        th1 = SuperDict()

        cur_img['acq_nr'] = int(binCount)
        cur_img['exposure_time'] = exposureTime[binCount]
        cur_img['nr_of_images'] = ntriggers[binCount]

        # th0['keV'] = dev.threshold(pixet.PX_CHIP_ALL,0,pixet.PX_THLFLG_ENERGY)
        # th1['keV'] = dev.threshold(pixet.PX_CHIP_ALL,1,pixet.PX_THLFLG_ENERGY)
        th0['keV'] = h.get_keV_all_chips(pixet, dev, 0)
        th1['keV'] = h.get_keV_all_chips(pixet, dev, 1)

        # th0['dacs'] = get_dac_values(dev, pixet,0)
        # th1['dacs'] = get_dac_values(dev, pixet,1)
        th0['dacs'] = h.get_all_th_DACS(pixet, dev, 0)
        th1['dacs'] = h.get_all_th_DACS(pixet, dev, 1)
        # th0['dacs'] = [th0_0, th0_1, th0_2, th0_3, th0_4, th0_5, th0_6, th0_7, th0_8, th0_9]

        filenameslow = SuperDict()
        filenameshigh = SuperDict()
        # filenameslow["name"] = 'proj_'+str(image_set).zfill(2)+'_'+str(
        #     lowThresh[binCount]).zfill(4)+'_'+str(highThresh[binCount]).zfill(4)+'_'+str(ntriggers[binCount]).zfill(6)+'_THL0.txt'
        # filenameshigh["name"] = 'proj_'+str(image_set).zfill(2)+'_'+str(
        #     lowThresh[binCount]).zfill(4)+'_'+str(highThresh[binCount]).zfill(4)+'_'+str(ntriggers[binCount]).zfill(6)+'_THL1.txt'
        filenameslow["name"] = h.make_image_file_name(
            "scan", image_set, lowThresh[binCount], highThresh[binCount], ntriggers[binCount], "_THL0", "txt")
        filenameshigh["name"] = h.make_image_file_name(
            "scan", image_set, lowThresh[binCount], highThresh[binCount], ntriggers[binCount], "_THL1", "txt")

        th0["filenames"] = SuperDict()
        th0["filenames"]["{:02d}".format(0)] = filenameslow
        th1["filenames"] = SuperDict()
        th1["filenames"]["{:02d}".format(0)] = filenameshigh

        threshold_dict['000'] = th0
        threshold_dict['001'] = th1
        cur_img['th_counters'] = threshold_dict
        scan_dict["{:05d}".format(counter)] = cur_img
        # outputFile = os.path.join(baseFolder, 'proj_'+str(image_set).zfill(2)+'_'+str(lowThresh[binCount]).zfill(4)+'_'+str(highThresh[binCount]).zfill(4)+'_'+ str(ntriggers[binCount]).zfill(6)+'.txt')
        image_file_name: str = h.make_image_file_name(
            "scan", image_set, lowThresh[binCount], highThresh[binCount], ntriggers[binCount], "", "txt")
        outputFile = os.path.join(baseFolder, image_file_name)
        start_time = time.time()
        rc = dev.doAdvancedIntegralAcquisition(
            ntriggers[binCount], exposureTime[binCount], pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
            pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
        t = np.round(time.time() - start_time, 3)
        print(f'acquired proj image {outputFile}, took {t} seconds')
        # now rotate the sample stage to the next angle
        counter += 1
    return scan_dict


def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()


###############################################################################################
# this is the part where you can adapt the parameters to your liking for acquisition of scans #
###############################################################################################
# baseFolder = os.path.join('F:\\','jasper', 'data', '20230926_XRF_Advacam','keV','Ta')
baseFolder = os.path.join('F:\\', 'jasper', 'data',
                          '20230926_XRF_Advacam', 'DAC_CSM', 'Au')
if not os.path.exists(baseFolder):
    os.makedirs(baseFolder)
print(baseFolder)
kVp = 90.0
uA = 89.0

######### SPM keV ##########
# DAC = False
# lowThresh =    np.arange(75,40,-0.5, dtype=np.float32) # in keV
# highThresh =   np.arange(76,41,-0.5, dtype=np.float32) # in keV

######### SPM DAC ##########
# DAC = True
# lowThresh =   np.arange(360,220,-1, dtype=np.uint8) # in DAC [30]*len(highThresh)#
# highThresh =   np.arange(365,225,-1, dtype=np.uint8) # in DAC

############ CSM #############
DAC = True
highThresh = np.arange(250, 140, -1, dtype=np.uint8)  # in DAC
lowThresh = [30]*len(highThresh)
##############################

ntriggers = [1]*len(lowThresh)
exposureTime = [4.0]*len(lowThresh)
nr_open_images = 1

overalljsonfile = os.path.join(baseFolder, 'Scan_settings.json')
spectralscan = SuperDict()
spectralscan["scan_setup"] = scan_setup(
    "ADVACAM", "Hamamatsu", kVp=kVp, uA=uA)
spectralscan["acquisition_protocol"] = "XRF_Measurement"
spectralscan["version"] = 1.0
spectralscan["projections"] = SuperDict()


dev, pixet = initialize_pypixet()

# print('I am sleeping for 300s... DO NOT DISTURB before taking XRF data')
# time.sleep(300)

image_set = 0

proj_image_dict = acquire_proj_images(dev, pixet, DAC=DAC, lowThresh=lowThresh, highThresh=highThresh,
                                      ntriggers=ntriggers, exposureTime=exposureTime, image_set=image_set)
spectralscan["projections"][str(image_set).zfill(2)] = proj_image_dict
with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
    json.dump(spectralscan, file, indent=4)

disconnect_pypixet(pixet, dev)
