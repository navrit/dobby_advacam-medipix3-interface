import os
import sys
import time
import json
import random
import socket
import numpy as np
from superdict import SuperDict  # type: ignore

sys.path.append(r'C:\Software\Advacam\pixetpro_py')

import pypixet

def initialize_pypixet():
    '''Initialize pixet core'''
    print('pixet core is initializing...')
    pypixet.start() # Starting the python pixet
    pixet = pypixet.pixet # Initializing pixet
    devices_avail = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3) # Get the MPX3 devices connected
    print(f'total devices connected: {len(devices_avail)}')
    for i in range(0,len(devices_avail)):
        if devices_avail[0].fullName() == 'WidePIX B09-W0652-10':
            dev = devices_avail[0]
            dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
            print('Setting in 2CH mode')
            # dev.setCounterDepth(3)
            break
    print(f'{dev.fullName()} is connected....')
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
    detectorspecs['layout'] = [[5, 3, 1, 6, 8], [4, 2, 0, 7, 9]] #[[6, 8, 0, 2, 4], [7, 9, 1, 3, 5]]
    detectorspecs['dimensions_y_x_px'] = [512, 512]
    detectorspecs['pixel_pitch_mm'] = 0.055
    detectorspecs['gap_size_px'] = 2
    detectorspecs['rotation_correction_xy_yz_zx_degrees'] = [0.0, 0.0, 0.0]
    detectorspecs['offset_from_central_axis_x_y_z_mm'] = [0.0, 0.0, 0.0]
    return detectorspecs

def scan_setup(detector, xray_source: str, kVp: float, uA: int, DSD_mm, DSO_mm: float):
    scan_setup_dict = SuperDict()
    if detector == "ASI":
        scan_setup_dict["detector"] = detector_ASI()
    elif detector == "ADVACAM":
        scan_setup_dict["detector"] = detector_ADVACAM()

    scan_setup_dict["xray_source"] = SuperDict()
    scan_setup_dict["xray_source"]["type"] = xray_source
    scan_setup_dict["xray_source"]["kVp"] = kVp
    scan_setup_dict["xray_source"]["uA"] = uA

    scan_setup_dict["DSD_mm"] = DSD_mm
    scan_setup_dict["DSO_mm"] = DSO_mm
    return scan_setup_dict

def get_dac_values(dev, pixet,threshold_counter):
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

def acquire_open_images(dev, pixet, nr_open_images=10, lowThresh=[], highThresh=[], ntriggers=[], exposureTime=[], image_set=0):
    scan_dict = SuperDict()
    assert len(lowThresh) == len(exposureTime)
    counter = 0

    # for the open images the stage and detector should not move during acquisition
    # so we only need to get the positions once
    detectorclient.sendall(bytes(DetectorStageMethods[3] + ";$", 'UTF-8'))
    detector_x = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[4] + ";$", 'UTF-8'))
    detector_y = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[5] + ";$", 'UTF-8'))
    detector_z = response_to_float(detectorclient.recv(128))

    # record the position of the sample stage
    samplestageclient.sendall(bytes(SampleStageMethods[3] + ";$", 'UTF-8'))
    sample_x_baseline = response_to_float(samplestageclient.recv(128))
    # bring the samplestage to zero
    samplestageclient.sendall(bytes(SampleStageMethods[11] + ";$", 'UTF-8'))
    sample_x = response_to_float(samplestageclient.recv(128))

    samplestageclient.sendall(bytes(SampleStageMethods[4] + ";$", 'UTF-8'))
    sample_y = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[5] + ";$", 'UTF-8'))
    sample_z = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[6] + ";$", 'UTF-8'))
    sample_r = response_to_float(samplestageclient.recv(128))

    for open_img in range(0, nr_open_images):
        for binCount in range(0, len(lowThresh)):
            
            dev.setThreshold(pixet.PX_CHIP_ALL,0,lowThresh[binCount],pixet.PX_THLFLG_ENERGY)
            dev.setThreshold(pixet.PX_CHIP_ALL,1,highThresh[binCount],pixet.PX_THLFLG_ENERGY)
            # dev.setThreshold(pixet.PX_CHIP_ALL,1,40,pixet.PX_THLFLG_ENERGY)
            
            cur_img = SuperDict()
            threshold_dict = SuperDict()
            th0 = SuperDict()
            th1 = SuperDict()

            cur_img['acq_nr'] = int(binCount)
            cur_img['exposure_time'] = exposureTime[binCount]
            cur_img['nr_of_images'] = ntriggers[binCount]

            th0['keV'] = dev.threshold(pixet.PX_CHIP_ALL,0,pixet.PX_THLFLG_ENERGY) # lowThresh[binCount]
            th1['keV'] = dev.threshold(pixet.PX_CHIP_ALL,1,pixet.PX_THLFLG_ENERGY)
            # th0_0 = dev.threshold(0, 0, pixet.PX_THLFLG_NONE)
            # th0_1 = dev.threshold(1, 0, pixet.PX_THLFLG_NONE)
            # th0_2 = dev.threshold(2, 0, pixet.PX_THLFLG_NONE)
            # th0_3 = dev.threshold(3, 0, pixet.PX_THLFLG_NONE)
            # th0_4 = dev.threshold(4, 0, pixet.PX_THLFLG_NONE)
            # th0_5 = dev.threshold(5, 0, pixet.PX_THLFLG_NONE)
            # th0_6 = dev.threshold(6, 0, pixet.PX_THLFLG_NONE)
            # th0_7 = dev.threshold(7, 0, pixet.PX_THLFLG_NONE)
            # th0_8 = dev.threshold(8, 0, pixet.PX_THLFLG_NONE)
            # th0_9 = dev.threshold(9, 0, pixet.PX_THLFLG_NONE)

            th0['dacs'] = get_dac_values(dev, pixet,0)
            th1['dacs'] = get_dac_values(dev, pixet,1)
            # th0['dacs'] = [th0_0, th0_1, th0_2, th0_3, th0_4, th0_5, th0_6, th0_7, th0_8, th0_9]

            cur_img['detector_x'] = detector_x
            cur_img['detector_y'] = detector_y
            cur_img['detector_z'] = detector_z
            cur_img['sample_x'] = sample_x
            cur_img['sample_y'] = sample_y
            cur_img['sample_z'] = sample_z
            cur_img['sample_r'] = sample_r
            filenameslow = SuperDict()
            filenameshigh = SuperDict()
            filenameslow["name"] = 'open_empty_'+str(image_set).zfill(2)+'_'+str(open_img).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL0.txt'
            filenameshigh["name"] = 'open_empty_'+str(image_set).zfill(2)+'_'+str(open_img).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL1.txt'
            th0["filenames"] = SuperDict()
            th0["filenames"]["{:02d}".format(0)] = filenameslow
            th1["filenames"] = SuperDict()
            th1["filenames"]["{:02d}".format(0)] = filenameshigh

            threshold_dict['000'] = th0
            threshold_dict['001'] = th1
            cur_img['th_counters'] = threshold_dict
            scan_dict["{:05d}".format(counter)] = cur_img

            outputFile = os.path.join(baseFolder, 'open_empty_'+str(image_set).zfill(2)+'_'+str(open_img).zfill(
                4)+'_'+str(lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'.txt')
            
            rc = dev.doAdvancedIntegralAcquisition(
                ntriggers[binCount], exposureTime[binCount], pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                            pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
            counter += 1
            print(f'acquired open image {outputFile}')

    # move the sample stage back to the original position
    samplestageclient.sendall(
        bytes(SampleStageMethods[7] + ";step="+str(sample_x_baseline)+"$", 'UTF-8'))
    sample_x = response_to_float(samplestageclient.recv(128))
    return scan_dict

def acquire_proj_images(dev, pixet, nr_projections=360, lowThresh=[],highThresh=[], ntriggers=[], exposureTime=[], move_detector=False, image_set=0):
    scan_dict = SuperDict()
    assert len(lowThresh) == len(exposureTime)
    counter = 0
    stepsize = 360.0 / nr_projections
    move_x_list = []
    move_y_list = []
    detector_base_x = 0.0
    detector_base_y = 0.0

    # get the starting positions for the detector and the sample stage
    detectorclient.sendall(bytes(DetectorStageMethods[3] + ";$", 'UTF-8'))
    detector_x = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[4] + ";$", 'UTF-8'))
    detector_y = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[5] + ";$", 'UTF-8'))
    detector_z = response_to_float(detectorclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[3] + ";$", 'UTF-8'))
    sample_x = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[4] + ";$", 'UTF-8'))
    sample_y = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[5] + ";$", 'UTF-8'))
    sample_z = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[6] + ";$", 'UTF-8'))
    sample_r = response_to_float(samplestageclient.recv(128))

    if move_detector:
        detector_base_x = detector_x
        detector_base_y = detector_y
        for projectionStep in range(0, nr_projections):
            if projectionStep == 0 or projectionStep == np.round(nr_projections/2)-1:
                shift_x_steps = 0
                shift_y_steps = 0
            else:
                shift_x_steps = get_random_shift_steps()
                shift_y_steps = get_random_shift_steps()
            move_x_list.append(shift_x_steps)
            move_y_list.append(shift_y_steps)

    # for the open images the stage and detector should not move during acquisition
    # so we only need to get the positions once
    for projectionStep in range(0, nr_projections):
        for binCount in range(0, len(lowThresh)):
            if (len(lowThresh)==1 and projectionStep == 0) or (len(lowThresh)>1):
                # set threshold of all chips to 5 keV
                # device.setThreshold(-1, 0,
                #                     lowThresh[binCount], pixet.PX_THLFLG_ENERGY)  # type: ignore
                dev.setThreshold(pixet.PX_CHIP_ALL,0,lowThresh[binCount],pixet.PX_THLFLG_ENERGY)
                dev.setThreshold(pixet.PX_CHIP_ALL,1,highThresh[binCount],pixet.PX_THLFLG_ENERGY)

                # th0_0 = dev.threshold(0, 0, pixet.PX_THLFLG_NONE)
                # th0_1 = dev.threshold(1, 0, pixet.PX_THLFLG_NONE)
                # th0_2 = dev.threshold(2, 0, pixet.PX_THLFLG_NONE)
                # th0_3 = dev.threshold(3, 0, pixet.PX_THLFLG_NONE)
                # th0_4 = dev.threshold(4, 0, pixet.PX_THLFLG_NONE)
                # th0_5 = dev.threshold(5, 0, pixet.PX_THLFLG_NONE)
                # th0_6 = dev.threshold(6, 0, pixet.PX_THLFLG_NONE)
                # th0_7 = dev.threshold(7, 0, pixet.PX_THLFLG_NONE)
                # th0_8 = dev.threshold(8, 0, pixet.PX_THLFLG_NONE)
                # th0_9 = dev.threshold(9, 0, pixet.PX_THLFLG_NONE)

                

            cur_img = SuperDict()
            threshold_dict = SuperDict()
            th0 = SuperDict()
            th1 = SuperDict()

            cur_img['acq_nr'] = int(binCount)
            cur_img['exposure_time'] = exposureTime[binCount]
            cur_img['nr_of_images'] = ntriggers[binCount]

            th0['keV'] = dev.threshold(pixet.PX_CHIP_ALL,0,pixet.PX_THLFLG_ENERGY)
            th1['keV'] = dev.threshold(pixet.PX_CHIP_ALL,1,pixet.PX_THLFLG_ENERGY) #lowThresh[binCount]
            th0['dacs'] = get_dac_values(dev, pixet,0)
            th1['dacs'] = get_dac_values(dev, pixet,1)
            # th0['dacs'] = [th0_0, th0_1, th0_2, th0_3, th0_4, th0_5, th0_6, th0_7, th0_8, th0_9]


            if move_detector:
                shift_x_steps = move_x_list[projectionStep]
                shift_y_steps = move_y_list[projectionStep]
                shift_x = get_needed_shift(
                    shift_x_steps, detector_x, detector_base_x)
                detectorclient.sendall(
                    bytes(DetectorStageMethods[6] + ";step="+str(shift_x)+"$", 'UTF-8'))
                detector_x = response_to_float(detectorclient.recv(128))
                shift_y = get_needed_shift(
                    shift_y_steps, detector_y, detector_base_y)
                detectorclient.sendall(
                    bytes(DetectorStageMethods[7] + ";step="+str(shift_y)+"$", 'UTF-8'))
                detector_y = response_to_float(detectorclient.recv(128))
            
            

            cur_img['detector_x'] = detector_x
            cur_img['detector_y'] = detector_y
            cur_img['detector_z'] = detector_z
            cur_img['sample_x'] = sample_x
            cur_img['sample_y'] = sample_y
            cur_img['sample_z'] = sample_z
            cur_img['sample_r'] = sample_r
            filenameslow = SuperDict()
            filenameshigh = SuperDict()
            filenameslow["name"] = 'proj_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL0.txt'
            filenameshigh["name"] = 'proj_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL1.txt'
            th0["filenames"] = SuperDict()
            th0["filenames"]["{:02d}".format(0)] = filenameslow
            th1["filenames"] = SuperDict()
            th1["filenames"]["{:02d}".format(0)] = filenameshigh

            threshold_dict['000'] = th0
            threshold_dict['001'] = th1
            cur_img['th_counters'] = threshold_dict
            scan_dict["{:05d}".format(counter)] = cur_img
            outputFile = os.path.join(baseFolder, 'proj_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(
                4)+'_'+str(lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'.txt')
            start_time = time.time()
            rc = dev.doAdvancedIntegralAcquisition(
                ntriggers[binCount], exposureTime[binCount], pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                            pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
            print(f'acquired proj image {outputFile}, took about {(time.time() - start_time)} seconds')
            # now rotate the sample stage to the next angle
            counter += 1
            

    # if the detector moved around, make sure it goes back to the start position
    if move_detector:
        shift_x_steps = 0
        shift_y_steps = 0
        shift_x = get_needed_shift(shift_x_steps, detector_x, detector_base_x)
        detectorclient.sendall(
            bytes(DetectorStageMethods[6] + ";step="+str(shift_x)+"$", 'UTF-8'))
        detector_x = response_to_float(detectorclient.recv(128))
        shift_y = get_needed_shift(shift_y_steps, detector_y, detector_base_y)
        detectorclient.sendall(
            bytes(DetectorStageMethods[7] + ";step="+str(shift_y)+"$", 'UTF-8'))
        detector_y = response_to_float(detectorclient.recv(128))
    return scan_dict

def acquire_proj_holder_images(dev, pixet, nr_projections=360, lowThresh=[],highThresh=[], ntriggers=[], exposureTime=[], move_detector=False, image_set=0):
    scan_dict = SuperDict()
    assert len(lowThresh) == len(exposureTime)
    counter = 0
    stepsize = 360.0 / nr_projections
    move_x_list = []
    move_y_list = []
    detector_base_x = 0.0
    detector_base_y = 0.0

    # get the starting positions for the detector and the sample stage
    detectorclient.sendall(bytes(DetectorStageMethods[3] + ";$", 'UTF-8'))
    detector_x = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[4] + ";$", 'UTF-8'))
    detector_y = response_to_float(detectorclient.recv(128))
    detectorclient.sendall(bytes(DetectorStageMethods[5] + ";$", 'UTF-8'))
    detector_z = response_to_float(detectorclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[3] + ";$", 'UTF-8'))
    sample_x = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[4] + ";$", 'UTF-8'))
    sample_y = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[5] + ";$", 'UTF-8'))
    sample_z = response_to_float(samplestageclient.recv(128))
    samplestageclient.sendall(bytes(SampleStageMethods[6] + ";$", 'UTF-8'))
    sample_r = response_to_float(samplestageclient.recv(128))

    if move_detector:
        detector_base_x = detector_x
        detector_base_y = detector_y
        for projectionStep in range(0, nr_projections):
            if projectionStep == 0 or projectionStep == np.round(nr_projections/2)-1:
                shift_x_steps = 0
                shift_y_steps = 0
            else:
                shift_x_steps = get_random_shift_steps()
                shift_y_steps = get_random_shift_steps()
            move_x_list.append(shift_x_steps)
            move_y_list.append(shift_y_steps)

    # for the open images the stage and detector should not move during acquisition
    # so we only need to get the positions once
    for projectionStep in range(0, nr_projections):
        for binCount in range(0, len(lowThresh)):
            if (len(lowThresh)==1 and projectionStep == 0) or (len(lowThresh)>1):
                # set threshold of all chips to 5 keV
                # device.setThreshold(-1, 0,
                #                     lowThresh[binCount], pixet.PX_THLFLG_ENERGY)  # type: ignore
                dev.setThreshold(pixet.PX_CHIP_ALL,0,lowThresh[binCount],pixet.PX_THLFLG_ENERGY)
                dev.setThreshold(pixet.PX_CHIP_ALL,1,highThresh[binCount],pixet.PX_THLFLG_ENERGY)

                # th0_0 = dev.threshold(0, 0, pixet.PX_THLFLG_NONE)
                # th0_1 = dev.threshold(1, 0, pixet.PX_THLFLG_NONE)
                # th0_2 = dev.threshold(2, 0, pixet.PX_THLFLG_NONE)
                # th0_3 = dev.threshold(3, 0, pixet.PX_THLFLG_NONE)
                # th0_4 = dev.threshold(4, 0, pixet.PX_THLFLG_NONE)
                # th0_5 = dev.threshold(5, 0, pixet.PX_THLFLG_NONE)
                # th0_6 = dev.threshold(6, 0, pixet.PX_THLFLG_NONE)
                # th0_7 = dev.threshold(7, 0, pixet.PX_THLFLG_NONE)
                # th0_8 = dev.threshold(8, 0, pixet.PX_THLFLG_NONE)
                # th0_9 = dev.threshold(9, 0, pixet.PX_THLFLG_NONE)

                

            cur_img = SuperDict()
            threshold_dict = SuperDict()
            th0 = SuperDict()
            th1 = SuperDict()

            cur_img['acq_nr'] = int(binCount)
            cur_img['exposure_time'] = exposureTime[binCount]
            cur_img['nr_of_images'] = ntriggers[binCount]

            th0['keV'] = dev.threshold(pixet.PX_CHIP_ALL,0,pixet.PX_THLFLG_ENERGY)
            th1['keV'] = dev.threshold(pixet.PX_CHIP_ALL,1,pixet.PX_THLFLG_ENERGY) #lowThresh[binCount]
            th0['dacs'] = get_dac_values(dev, pixet,0)
            th1['dacs'] = get_dac_values(dev, pixet,1)
            # th0['dacs'] = [th0_0, th0_1, th0_2, th0_3, th0_4, th0_5, th0_6, th0_7, th0_8, th0_9]


            if move_detector:
                shift_x_steps = move_x_list[projectionStep]
                shift_y_steps = move_y_list[projectionStep]
                shift_x = get_needed_shift(
                    shift_x_steps, detector_x, detector_base_x)
                detectorclient.sendall(
                    bytes(DetectorStageMethods[6] + ";step="+str(shift_x)+"$", 'UTF-8'))
                detector_x = response_to_float(detectorclient.recv(128))
                shift_y = get_needed_shift(
                    shift_y_steps, detector_y, detector_base_y)
                detectorclient.sendall(
                    bytes(DetectorStageMethods[7] + ";step="+str(shift_y)+"$", 'UTF-8'))
                detector_y = response_to_float(detectorclient.recv(128))
            
            

            cur_img['detector_x'] = detector_x
            cur_img['detector_y'] = detector_y
            cur_img['detector_z'] = detector_z
            cur_img['sample_x'] = sample_x
            cur_img['sample_y'] = sample_y
            cur_img['sample_z'] = sample_z
            cur_img['sample_r'] = sample_r
            filenameslow = SuperDict()
            filenameshigh = SuperDict()
            filenameslow["name"] = 'proj_holder_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL0.txt'
            filenameshigh["name"] = 'proj_holder_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(4)+'_'+str(
                lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'_THL1.txt'
            th0["filenames"] = SuperDict()
            th0["filenames"]["{:02d}".format(0)] = filenameslow
            th1["filenames"] = SuperDict()
            th1["filenames"]["{:02d}".format(0)] = filenameshigh

            threshold_dict['000'] = th0
            threshold_dict['001'] = th1
            cur_img['th_counters'] = threshold_dict
            scan_dict["{:05d}".format(counter)] = cur_img
            outputFile = os.path.join(baseFolder, 'proj_holder_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(
                4)+'_'+str(lowThresh[binCount])+'_'+str(highThresh[binCount])+'_'+str(ntriggers[binCount]).zfill(6)+'.txt')
            start_time = time.time()
            rc = dev.doAdvancedIntegralAcquisition(
                ntriggers[binCount], exposureTime[binCount], pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                            pixet.PX_FTYPE_ASCII_FRAME, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
            print(f'acquired proj image {outputFile}, took about {(time.time() - start_time)} seconds')
            # now rotate the sample stage to the next angle
            counter += 1
            

    # if the detector moved around, make sure it goes back to the start position
    if move_detector:
        shift_x_steps = 0
        shift_y_steps = 0
        shift_x = get_needed_shift(shift_x_steps, detector_x, detector_base_x)
        detectorclient.sendall(
            bytes(DetectorStageMethods[6] + ";step="+str(shift_x)+"$", 'UTF-8'))
        detector_x = response_to_float(detectorclient.recv(128))
        shift_y = get_needed_shift(shift_y_steps, detector_y, detector_base_y)
        detectorclient.sendall(
            bytes(DetectorStageMethods[7] + ";step="+str(shift_y)+"$", 'UTF-8'))
        detector_y = response_to_float(detectorclient.recv(128))
    return scan_dict


def get_random_shift_steps():
    s = random.choice(shifts)
    return s


def get_needed_shift(pixelshift=0, currentpos=0.0, centralpos=0.0):
    target = np.around(centralpos + (pixelshift*motorstepsize), 5)
    shift = np.around(target - currentpos, 5)
    return shift


def response_to_float(data: bytes) -> float:
    data = data.decode("utf-8")
    Pos = str(data[5:])
    return float(Pos)


def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()


motorstepsize = 0.0125
pixelsize = 0.055
max_pixel_step = 5
boundary = np.round((max_pixel_step*pixelsize)/motorstepsize).astype(int)
shifts = [-18, -13,  -9, -4, 0, 4, 9, 13, 18]

detectorclient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
detectorserver_address = ('10.60.8.15', 9998)
detectorclient.connect(detectorserver_address)

samplestageclient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
samplestageserver_address = ('10.60.8.15', 9999)
samplestageclient.connect(samplestageserver_address)

DetectorStageMethods = ["GetConnectionState",  # 0
                        "Connect",  # 1
                        "GetPositions",  # 2
                        "GetPosX",  # 3
                        "GetPosY",  # 4
                        "GetPosZ",  # 5
                        "MovePosX",  # 6
                        "MovePosY",  # 7
                        "MovePosZ",  # 8
                        "XToZero",  # 9
                        "YToZero",  # 10
                        "ZToZero",  # 11
                        "GetBusy"]  # 12

SampleStageMethods = ["GetConnectionState",  # 0
                      "Connect",  # 1
                      "GetPositions",  # 2
                      "GetPosX",  # 3
                      "GetPosY",  # 4
                      "GetPosZ",  # 5
                      "GetPosR",  # 6
                      "MovePosX",  # 7
                      "MovePosY",  # 8
                      "MovePosZ",  # 9
                      "MovePosR",  # 10
                      "XToZero",  # 11
                      "YToZero",  # 12
                      "ZToZero",  # 13
                      "RToZero",  # 14
                      "GetBusy"]  # 15

# Connect to the motion controllers
detectorclient.sendall(bytes(DetectorStageMethods[1] + ";port=4$", 'UTF-8'))
data = detectorclient.recv(128)
samplestageclient.sendall(bytes(SampleStageMethods[1] + ";port=5$", 'UTF-8'))
data = samplestageclient.recv(128)


###############################################################################################
# this is the part where you can adapt the parameters to your liking for acquisition of scans #
###############################################################################################
baseFolder = os.path.join('F:\\','jasper', 'data', '20230912_Iodine_spectral_scan')
if not os.path.exists(baseFolder):
    os.makedirs(baseFolder)
print(baseFolder)
kVp = 80.0
uA = 100
DSD_mm = 154.47
DSO_mm = 187.38

projections = 1
move_detector = False
lowThresh =    np.arange(7.0,50.0,0.5) # in keV
highThresh =   np.arange(8.0,51.0,0.5) # in keV
ntriggers =    [70]*len(lowThresh)
exposureTime = [0.28]*len(lowThresh)
nr_open_images = 1

overalljsonfile = os.path.join(baseFolder, 'Scan_settings.json')
spectralscan = SuperDict()
spectralscan["scan_setup"] = scan_setup(
    "ADVACAM", "Hamamatsu", kVp=kVp, uA=uA, DSD_mm=DSD_mm, DSO_mm=DSO_mm)
spectralscan["acquisition_protocol"] = "step_and_shoot_all_th"
spectralscan["version"] = 1.0
spectralscan["flat_fields"] = SuperDict()
spectralscan["projections"] = SuperDict()
spectralscan["projections_holder"] = SuperDict()

# # first list all Medipix/Timepix devices and use the first one:
# devices = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3)  # type: ignore
# if not devices:
#     raise ConnectionError("No devices connected")
# device = devices[0]  # use  the first device

dev, pixet = initialize_pypixet()

# # print('I am sleeping for 2400s... DO NOT DISTURB before taking open empty data')
# # time.sleep(2400)
# # first set of open images
image_set = 0
# open_image_dict = acquire_open_images(dev, pixet,nr_open_images=nr_open_images, lowThresh=lowThresh, highThresh=highThresh,
#                                       ntriggers=ntriggers, exposureTime=exposureTime, image_set=image_set)
# spectralscan["flat_fields"][str(image_set).zfill(2)] = open_image_dict
# with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
#     json.dump(spectralscan, file, indent=4)

# proj_image_holder_dict = acquire_proj_holder_images(dev, pixet,nr_projections=projections, lowThresh=lowThresh,  highThresh=highThresh,
#                                       ntriggers=ntriggers, exposureTime=exposureTime, move_detector=move_detector, image_set=image_set)

# spectralscan["projections_holder"][str(image_set).zfill(2)] = proj_image_holder_dict

# with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
#     json.dump(spectralscan, file, indent=4)

print('I am sleeping for 4000s... DO NOT DISTURB before taking projection data')
time.sleep(2400)

proj_image_dict = acquire_proj_images(dev, pixet,nr_projections=projections, lowThresh=lowThresh,  highThresh=highThresh,
                                      ntriggers=ntriggers, exposureTime=exposureTime, move_detector=move_detector, image_set=image_set)
spectralscan["projections"][str(image_set).zfill(2)] = proj_image_dict
with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
    json.dump(spectralscan, file, indent=4)

image_set = 1
open_image_dict = acquire_open_images(dev, pixet,nr_open_images=nr_open_images, lowThresh=lowThresh, highThresh=highThresh,
                                      ntriggers=ntriggers, exposureTime=exposureTime,  image_set=image_set)
spectralscan["flat_fields"][str(image_set).zfill(2)] = open_image_dict
with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
    json.dump(spectralscan, file, indent=4)

disconnect_pypixet(dev, pixet)