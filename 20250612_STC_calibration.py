import os
import glob
import pandas as pd # type: ignore
import sys
import time
import json
from superdict import SuperDict  # type: ignore
import ctypes  # An included library with Python install.

# sys.path.append(r'C:\ACQUISITION\gitlab\advacam-medipix3-interface\pixetpro_py')
sys.path.append(r'C:\Program Files\PIXet Pro')
# sys.path.append(r'C:\Program Files\PIXet Pro 1.8.0')
# sys.path.append(r'C:\Program Files\PIXet Pro 1.8.3')

import pypixet # type: ignore

def get_IVD_readout(folder: str, n_avg: int = 1):
    returnvalue = 0.0
    if os.path.isdir(folder):
        list_of_files = glob.glob(os.path.join(folder,'*.txt'))
        latest_file = max(list_of_files, key=os.path.getctime)
        returnvalue =  read_the_lines(latest_file, n_avg)
    return returnvalue
        
def read_the_lines(filename:str, n_avg:int=1):
    df1 = pd.read_table(filename, delimiter='\t',names=["value1","value2", "value3", "value4", "value5", "value6"],skiprows=17)
    selection = df1.tail(n_avg+2)
    selection = selection.head(n_avg)
    value = selection["value1"].mean()
    del df1 
    return value

def get_temps(dev):
    pars = dev.parameters()  # .params()
    temp1 = pars.get("Temp1").getString()
    temp2 = pars.get("Temp2").getString()
    return temp1, temp2


def initialize_pypixet():
    '''Initialize pixet core'''
    print('pixet core is initializing...')
    pypixet.start() # Starting the python pixet
    pixet = pypixet.pixet # Initializing pixet
    devices_avail = pixet.devicesByType(pixet.PX_DEVTYPE_MPX3) # Get the MPX3 devices connected
    print(f'total devices connected: {len(devices_avail)}')
    for i in range(0,len(devices_avail)):
        if devices_avail[0].fullName() == 'WidePIX C08-W0686-10': # OLD: 'WidePIX B09-W0652-10' - OLD OLD:'WidePIX D05-W0652-10' - OLD OLD OLD : 'B09-W0652-10'
            dev = devices_avail[0]
            dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_1CH)
            print('Setting in 1CH mode')
            dev.setCounterDepth(2)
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
    detectorspecs['gap_size_px'] = 2
    detectorspecs['rotation_correction_xy_yz_zx_degrees'] = [0.0, 0.0, 0.0]
    detectorspecs['offset_from_central_axis_x_y_z_mm'] = [0.0, 0.0, 0.0]
    return detectorspecs

def detector_ADVACAM():
    detectorspecs = SuperDict()
    detectorspecs['type'] = "ADVACAM_widepix"
    detectorspecs['n_chips'] = 10
    detectorspecs['n_counters'] = 1
    detectorspecs['layout'] = [[5, 3, 1, 6, 8], [4, 2, 0, 7, 9]]
    detectorspecs['dimensions_y_x_px'] = [1280, 512]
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

def acquire_proj_images(dev, pixet, nr_projections=360, energy_keV=[], ntriggers=[], exposureTime=[], 
                        image_set=0, ivdfolder='', CSM: bool=False):
    scan_dict = SuperDict()
    assert len(energy_keV) == len(exposureTime)
    energy_idx = 0

    # # get the starting positions for the detector and the sample stage
    # detectorclient.sendall(bytes(DetectorStageMethods[3] + ";$", 'UTF-8'))
    # detector_x = response_to_float(detectorclient.recv(128))
    # detectorclient.sendall(bytes(DetectorStageMethods[4] + ";$", 'UTF-8'))
    # detector_y = response_to_float(detectorclient.recv(128))
    # detectorclient.sendall(bytes(DetectorStageMethods[5] + ";$", 'UTF-8'))
    # detector_z = response_to_float(detectorclient.recv(128))
    # samplestageclient.sendall(bytes(SampleStageMethods[3] + ";$", 'UTF-8'))
    # sample_x = response_to_float(samplestageclient.recv(128))
    # samplestageclient.sendall(bytes(SampleStageMethods[4] + ";$", 'UTF-8'))
    # sample_y = response_to_float(samplestageclient.recv(128))
    # samplestageclient.sendall(bytes(SampleStageMethods[5] + ";$", 'UTF-8'))
    # sample_z = response_to_float(samplestageclient.recv(128))
    # samplestageclient.sendall(bytes(SampleStageMethods[6] + ";$", 'UTF-8'))
    # sample_r = response_to_float(samplestageclient.recv(128))

    # for the open images the stage and detector should not move during acquisition
    # so we only need to get the positions once
    for projectionStep in range(0, nr_projections):
        for energy_idx in range(0, len(energy_keV)):
            if (len(energy_keV)==1 and projectionStep == 0) or (len(energy_keV)>1):
                if CSM:
                    print(f'CSM fixed at 7.0 keV - Setting threshold for counter {energy_idx} to {energy_keV[energy_idx]} keV')
                    dev.setThreshold(pixet.PX_CHIP_ALL, 0, 7.0, pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
                    dev.setThreshold(pixet.PX_CHIP_ALL, 1, energy_keV[energy_idx], pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
                else:
                    print(f'Setting threshold for counter {energy_idx} to {energy_keV[energy_idx]} keV')
                    dev.setThreshold(pixet.PX_CHIP_ALL, 0, energy_keV[energy_idx], pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
                
            cur_img = SuperDict()
            threshold_dict = SuperDict()
            th0 = SuperDict()
            
            cur_img['acq_nr'] = int(energy_idx)
            cur_img['exposure_time'] = exposureTime[energy_idx]
            cur_img['nr_of_images'] = ntriggers[energy_idx]

            energy_keV[energy_idx] = round(dev.threshold(pixet.PX_CHIP_ALL, 0, pixet.PX_THLFLG_ENERGY), 2)
            th0['keV'] = energy_keV[energy_idx]
            print(f"th0_keV: {th0['keV']}")

            th0['dacs'] = get_dac_values(dev, pixet, 0)
            
            cur_img['detector_x'] = 208.5# detector_x
            cur_img['detector_y'] = 38.0#detector_y
            cur_img['detector_z'] = 75.0#detector_z
            cur_img['sample_x'] = 185.1#sample_x
            cur_img['sample_y'] = 20.0#sample_y
            cur_img['sample_z'] = 0.0#sample_z
            cur_img['sample_r'] = 0.0#sample_r
            temp1, temp2 = get_temps(dev)
            cur_img['temp1'] = temp1
            cur_img['temp2'] = temp2
            if ivdfolder != '':
                cur_img['ivd'] = get_IVD_readout(ivdfolder, 25)

            filenameslow = SuperDict()
            filenameslow["name"] = 'proj_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(4)+'_'+str(
                energy_keV[energy_idx])+'_'+str(ntriggers[energy_idx]).zfill(6)+'.pbf'
            th0["filenames"] = SuperDict()
            th0["filenames"]["{:02d}".format(0)] = filenameslow
            
            threshold_dict['000'] = th0
            cur_img['th_counters'] = threshold_dict
            scan_dict["{:05d}".format(energy_idx)] = cur_img
            outputFile = os.path.join(baseFolder, 'proj_'+str(image_set).zfill(2)+'_'+str(projectionStep).zfill(
                4)+'_'+str(energy_keV[energy_idx])+'_'+str(ntriggers[energy_idx]).zfill(6)+'.pbf')
            start_time = time.time()
            rc = dev.doAdvancedIntegralAcquisition(
                ntriggers[energy_idx], exposureTime[energy_idx], pixet.PX_ACQTYPE_FRAMES, pixet.PX_ACQMODE_NORMAL,
                            pixet.PX_FTYPE_AUTODETECT, pixet.PX_THLFLG_ENERGY, outputFile)  # type: ignore
            print(f'acquired proj image {outputFile}, took {(time.time() - start_time):.2f} s, rc={rc}')

            energy_idx += 1
    return scan_dict

def response_to_float(data: bytes) -> float:
    data = data.decode("utf-8")
    Pos = str(data[5:])
    return float(Pos)

def disconnect_pypixet(dev, pixet):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()

def set_counter(DEVICE, PIXET, counter: int) -> None:
    """Set the counter to use for acquisition.
    0 = SPM 1CH, 1 = CSM, 2 = SPM 2CH
    """
    assert DEVICE is not None
    assert PIXET is not None
    assert isinstance(counter, int), f"Counter should be an int! - was {type(counter)}"
    assert counter in [0, 1, 2], f"Counter should be 0, 1 or 2! - was {counter}"
    
    # Get currently selected counter
    T0 = time.perf_counter_ns()
    current_counter = DEVICE.selectedCounter()
    wait_for_command_to_finish_and_check_error(DEVICE, "selectedCounter()", T0)
    print(f"Current counter: {current_counter}")

    # Set the counter
    print(f"Setting counter to {counter}")
    T0 = time.perf_counter_ns()
    DEVICE.setSelectCounter(counter)
    wait_for_command_to_finish_and_check_error(DEVICE, f"setSelectCounter({counter})", T0, threshold_time_ms=50)
    
    # Check if it was set correctly, print an error if not
    T0 = time.perf_counter_ns()
    current_counter = DEVICE.selectedCounter()
    wait_for_command_to_finish_and_check_error(DEVICE, "selectedCounter()", T0)
    if current_counter != counter:
        print(
            f"Could not set counter to {counter} successfully,\nCurrent counter = {current_counter}")
    
def set_DiscCsmSpm(DEVICE, PIXET, discCsmSpm: int) -> None:
    """Set the DiscCsmSpm flag to enable CSM or SPM.
    CSM is useable for SRW and CRW apparently - this contradicts my understanding
    """
    assert DEVICE is not None
    assert PIXET is not None
    assert isinstance(discCsmSpm, int), f"discCsmSpm should be a int! - was {type(discCsmSpm)}"

    print(f"Trying to turn DiscCsmSpm to {discCsmSpm}")

    # Get currently selected counter
    T0 = time.perf_counter_ns()
    isDiscCsmSpmEnabled = DEVICE.isDiscCsmSpmEnabled()
    wait_for_command_to_finish_and_check_error(DEVICE, "isDiscCsmSpmEnabled()",T0)
    print(f"is DiscCsmSpm Enabled: {isDiscCsmSpmEnabled}")

    # Set DiscCsmSpm
    T0 = time.perf_counter_ns()
    DEVICE.setDiscCsmSpm(discCsmSpm)
    wait_for_command_to_finish_and_check_error(DEVICE, f"setDiscCsmSpm({discCsmSpm})", T0)

    # Check if it was set correctly, print an error if not
    T0 = time.perf_counter_ns()
    isDiscCsmSpmEnabled: int = DEVICE.isDiscCsmSpmEnabled()
    wait_for_command_to_finish_and_check_error(DEVICE, "isDiscCsmSpmEnabled()", T0)
    if isDiscCsmSpmEnabled != discCsmSpm:
        print(
            f"Could not set DiscCsmSpm successfully,\nSet DiscCsmSpm: {discCsmSpm} | actual state = {isDiscCsmSpmEnabled}"
        )
    
def wait_for_command_to_finish_and_check_error(DEVICE, caller: str, T0: int, threshold_time_ms: int = 10, wait: bool = True) -> None:
    """ Should be called after EVERY command that calls DEVICE methods - we have no idea how long they take, it is not documented. """
    assert DEVICE is not None
    
    if wait:
        while bool(DEVICE.isBusy() or DEVICE.isAcquisitionRunning()):
            time.sleep(0.001) # 1 ms
        T1 = time.perf_counter_ns() - T0
        if T1 / 1_000_000 > threshold_time_ms:
            print(
                f"'{caller}' took more than {threshold_time_ms} ms, this is slow (could be nominal) - time = {T1 / 1_000_000} ms"
            )

def set_CRW_CSM_OPM(DEVICE, PIXET, CSM: bool, CRW: bool = True) -> None:
    """ 
    SRW and CRW
    ----------------------------
            COUNTER  DISCCSMSPM
    SPM 1CH     0         0
    SPM 2CH     2         0
    CSM         1         1

    For a 200 x 0.05 s run:
        CRW
        -----
        SPM 1CH = +0.2s
        SPM 2CH = N/A
        CSM     = +0.3s

        SRW
        -----
        SPM 1CH = +0.2s
        SPM 2CH = +4.1s
        CSM     = +2.2s
    
    NOTE: Come back to implementing SPM 2CH, we are not using it 
        because it's that slow currently. Maybe it's useful later?
    """
    assert DEVICE is not None
    assert PIXET is not None
    assert isinstance(CRW, bool), f"CRW should be a boolean! - was {type(CRW)}"
    assert isinstance(CSM, bool), f"CSM should be a boolean! - was {type(CSM)}"

    # Only support SPM 1CH and CSM modes, ignore SPM 2CH for now
    if CSM:
        # CSM mode (CRW or SRW)
        set_counter(DEVICE, PIXET, 1)
        set_DiscCsmSpm(DEVICE, PIXET, 1)
        OPM = PIXET.PX_MPX3_OPM_CSM
        OPM_label = "CSM"
    else:
        # SPM 1CH mode (CRW or SRW)
        set_counter(DEVICE, PIXET, 0)
        set_DiscCsmSpm(DEVICE, PIXET, 0)
        OPM = PIXET.PX_MPX3_OPM_SPM_1CH
        OPM_label = "SPM_1CH"
    
    print(f"Setting OPM to: {OPM} = {OPM_label}")
    T0 = time.perf_counter_ns()
    DEVICE.setOperationMode(OPM)
    wait_for_command_to_finish_and_check_error(DEVICE, f"setOperationMode({OPM})", T0, threshold_time_ms=220)

    T0 = time.perf_counter_ns()
    DEVICE.setContinuousReadWrite(CRW)
    wait_for_command_to_finish_and_check_error(DEVICE, f"setContinuousReadWrite({CRW})", T0)

    T0 = time.perf_counter_ns()
    actual_state = bool(DEVICE.isContinuousReadWriteEnabled())
    wait_for_command_to_finish_and_check_error(DEVICE, "isContinuousReadWriteEnabled()", T0)

    print(
        f"Set CRW: {CRW} | actual state = {actual_state}"
    )
    if CRW != actual_state:
        print(
            f"Could not set CRW successfully,\nSet CRW: {CRW} | actual state = {actual_state}"
        )


# detectorclient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
# detectorserver_address = ('127.0.0.1', 9998)
# detectorclient.connect(detectorserver_address)

# samplestageclient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
# samplestageserver_address = ('127.0.0.1', 9999)
# samplestageclient.connect(samplestageserver_address)

# DetectorStageMethods = ["GetConnectionState",  # 0
#                         "Connect",  # 1
#                         "GetPositions",  # 2
#                         "GetPosX",  # 3
#                         "GetPosY",  # 4
#                         "GetPosZ",  # 5
#                         "MovePosX",  # 6
#                         "MovePosY",  # 7
#                         "MovePosZ",  # 8
#                         "XToZero",  # 9
#                         "YToZero",  # 10
#                         "ZToZero",  # 11
#                         "GetBusy"]  # 12

# SampleStageMethods = ["GetConnectionState",  # 0
#                       "Connect",  # 1
#                       "GetPositions",  # 2
#                       "GetPosX",  # 3
#                       "GetPosY",  # 4
#                       "GetPosZ",  # 5
#                       "GetPosR",  # 6
#                       "MovePosX",  # 7
#                       "MovePosY",  # 8
#                       "MovePosZ",  # 9
#                       "MovePosR",  # 10
#                       "XToZero",  # 11
#                       "YToZero",  # 12
#                       "ZToZero",  # 13
#                       "RToZero",  # 14
#                       "GetBusy"]  # 15

# # Connect to the motion controllers
# detectorclient.sendall(bytes(DetectorStageMethods[1] + ";port=4$", 'UTF-8'))
# data = detectorclient.recv(128)
# samplestageclient.sendall(bytes(SampleStageMethods[1] + ";port=5$", 'UTF-8'))
# data = samplestageclient.recv(128)

# # Reset the rotation stage to 0
# samplestageclient.sendall(bytes(SampleStageMethods[14] + ";$", 'UTF-8'))
# sample_r = response_to_float(samplestageclient.recv(128))

###############################################################################################
# this is the part where you can adapt the parameters to your liking for acquisition of scans #
###############################################################################################
baseFolder = r'D:\Data\20250915_STC_ADV_HM_80kVp\7keV_CSM' ########### CHANGE ME? ################
if not os.path.exists(baseFolder):
    os.makedirs(baseFolder)

ivdfolder = ''

print(baseFolder)
kVp = 60.0 ############ CHANGE ME? ###############
uA = 1000
DSD_mm = 155.0
DSO_mm = 166.0

CSM = True

projections = 100
Thresh =    [ 4.0 ]
exposureTime = [0.1]
ntriggers= [1]*len(Thresh)


# Navrit NOTE: These are the corrected thicknesses from the 20240607_STC_calibration_ADV_Sourceray.py script - I measured them with a caliper
# Also, I cannot find the 17th 2.95 mm plate
T1 = 2.95 # ~3 mm plates, not ultra thin ones I peeled
T2 = 7.80 # ~8 mm roughly cut plates
T3 = 37.80 # Niels' big block with the proton damage
thickness_mm = [ 0.0, T1, 3*T1, 7*T1, 16*T1, (16*T1)+T3, (16*T1)+T3+(3*T2) ]
thickness_mm_str = [ "Air", "+1 3mm = 1", "+2 3mm = 3", "+4 3mm = 7", "+9 3mm = 16", "Add fat boi", "+3 rough thickies" ]

overalljsonfile = os.path.join(baseFolder, 'Scan_settings.json')
spectralscan = SuperDict()
spectralscan["scan_setup"] = scan_setup(
    "ADVACAM", "Sourceray", kVp=kVp, uA=uA, DSD_mm=DSD_mm, DSO_mm=DSO_mm)
spectralscan["acquisition_protocol"] = "step_and_shoot_all_th"
spectralscan["thicknesses"] = thickness_mm
spectralscan["version"] = 1.0
spectralscan["flat_fields"] = SuperDict()
spectralscan["projections"] = SuperDict()

dev, pixet = initialize_pypixet()
# Set some defaults
if CSM:
    dev.setThreshold(pixet.PX_CHIP_ALL, 0, 7.0, pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
    dev.setThreshold(pixet.PX_CHIP_ALL, 1, 4.0, pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
else:
    dev.setThreshold(pixet.PX_CHIP_ALL, 0, 7.0, pixet.PX_THLFLG_ENERGY) # (ch, val, flags)
    dev.setThreshold(pixet.PX_CHIP_ALL, 1, 50.0, pixet.PX_THLFLG_ENERGY) # (ch, val, flags)

set_CRW_CSM_OPM(dev, pixet, CSM, CRW=False)

warm_up_time_xray_source_s: float = 10.0

for nr in range(0, len(thickness_mm)):
    image_set = nr
    ctypes.windll.user32.MessageBoxW(0, f'Place {thickness_mm[nr]:.2f} mm of PMMA\n{thickness_mm_str[nr]}', "Confirm", 1)
    ctypes.windll.user32.MessageBoxW(0, 'Start x-rays', "X-ray on?", 1)
    
    print(f'Waiting for {warm_up_time_xray_source_s} s')
    time.sleep(warm_up_time_xray_source_s)
    
    proj_image_dict = acquire_proj_images(dev, pixet, nr_projections=projections, energy_keV=Thresh,
                                        ntriggers=ntriggers, exposureTime=exposureTime, 
                                        image_set=image_set, ivdfolder=ivdfolder,
                                        CSM=CSM)
    spectralscan["projections"][str(image_set).zfill(2)] = proj_image_dict
    with open(os.path.join(baseFolder, overalljsonfile), 'w') as file:
        json.dump(spectralscan, file, indent=4)

disconnect_pypixet(dev, pixet)