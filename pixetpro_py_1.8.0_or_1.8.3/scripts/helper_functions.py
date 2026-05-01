from typing import Any, List
import sys

import numpy as np
sys.path.append(r'C:\Software\Advacam\pixetpro_py')  # noqa
import pypixet  # type:ignore # noqa


def initialize_pypixet():
    '''Initialize pixet core'''
    print('pixet core is initializing...')
    pypixet.start()  # Starting the python pixet
    pixet = pypixet.pixet  # Initializing pixet
    devices_avail = pixet.devicesByType(
        pixet.PX_DEVTYPE_MPX3)  # Get the MPX3 devices connected
    print(f'total devices connected: {len(devices_avail)}')
    for _ in range(0, len(devices_avail)):
        if devices_avail[0].fullName() == 'WidePIX B09-W0652-10':
            dev = devices_avail[0]
            dev.setOperationMode(pixet.PX_MPX3_OPM_SPM_2CH)
            print('Setting in 2CH mode')
            # dev.setCounterDepth(3)
            print(f'{dev.fullName()} is connected....')
            break
    assert dev is not None
    assert pixet is not None
    return dev, pixet


def disconnect_pypixet(pixet, dev):
    pixet.exitPixet()  # save settings, correct stop devices and core exit
    print(f'{dev.fullName()} device disconnected...')
    print('Exiting Python pixetpro...')
    pypixet.exit()


def set_DAC_all_chips(pixet: Any, dev: Any, th: int, dac_value: int, n_chips: int = 10) -> None:
    assert pixet is not None
    assert dev is not None
    assert isinstance(th, int) or np.issubdtype(
        th, np.integer), ("th should be an int!")
    assert isinstance(dac_value, int) or np.issubdtype(
        dac_value, np.integer), ("dac_value should be an int!")
    assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")
    assert dac_value >= 0 and dac_value < 512, (
        f"DAC values for thresholds only go from 0-511... --> {dac_value}")
    assert isinstance(n_chips, int) or np.issubdtype(
        n_chips, np.integer), ("n_chips should be an int!")
    assert n_chips >= 1 and n_chips <= 10, (
        f"We have up to 10 chips! --> {n_chips}")

    # pixet.PX_CHIP_ALL does not work here apparently, did it ever??
    # dev.setThreshold(pixet.PX_CHIP_ALL, th, dac_value, pixet.PX_THLFLG_NONE)
    for c in range(n_chips):
        dev.setThreshold(c, th, dac_value, pixet.PX_THLFLG_NONE)


def set_keV_all_chips(pixet: Any, dev: Any, th: int, energy_keV: float) -> None:
    assert pixet is not None
    assert dev is not None
    assert isinstance(th, int) or np.issubdtype(
        th, np.integer), ("th should be an int!")
    assert isinstance(energy_keV, float) or np.issubdtype(
        energy_keV, np.floating), ("energy_keV should be a float!")
    assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")
    assert energy_keV > 0 and energy_keV <= 90, (
        f"Energy values in keV for thresholds should probably only be 0-90... --> {energy_keV}")

    dev.setThreshold(pixet.PX_CHIP_ALL, th, energy_keV, pixet.PX_THLFLG_ENERGY)


def get_DAC(pixet: Any, dev: Any, chip: int, th: int) -> int:
    assert pixet is not None
    assert dev is not None
    assert isinstance(chip, int) or np.issubdtype(
        chip, np.integer), ("chip should be an int!")
    assert isinstance(th, int) or np.issubdtype(
        th, np.integer), ("th should be an int!")
    assert chip >= 0 and chip < 10, (f"We have up to 10 chips! --> {chip}")
    assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")

    return int(dev.threshold(chip, th, pixet.PX_THLFLG_NONE))


def get_all_th_DACS(pixet: Any, dev: Any, th: int, n_chips: int = 10) -> List[int]:
    assert pixet is not None
    assert dev is not None
    assert isinstance(n_chips, int) or np.issubdtype(
        n_chips, np.integer), ("n_chips should be an int!")
    assert isinstance(th, int) or np.issubdtype(
        th, np.integer), ("th should be an int!")
    assert n_chips >= 1 and n_chips <= 10, (
        f"We have up to 10 chips! --> {n_chips}")
    assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")

    dac_list: List[int] = []
    for c in range(n_chips):
        dac_list.append(get_DAC(pixet, dev, chip=c, th=th))
    return dac_list


def get_keV_all_chips(pixet: Any, dev: Any, th: int) -> float:
    assert pixet is not None
    assert dev is not None
    assert isinstance(th, int) or np.issubdtype(
        th, np.integer), ("th should be an int!")
    assert th >= 0 and th <= 1, (f"We only have two thresholds! --> {th}")

    return dev.threshold(pixet.PX_CHIP_ALL, th, pixet.PX_THLFLG_ENERGY)


def format_th_for_filenames(value: int | float) -> str:
    value_str: str = ''
    if isinstance(value, int) or np.issubdtype(value, np.integer):  # type:ignore
        value_str = "{:03d}".format(value)  # type:ignore
    elif isinstance(value, float) or np.issubdtype(value, np.floating):
        value_str = "{:04.1f}".format(value)
    else:
        raise NotImplementedError(
            "Go fuck yourself https://www.youtube.com/watch?v=HiLkMgYQ2qM")
    return value_str


def make_image_file_name(prefix: str, image_set: int, th0: int | float, th1: int | float, nTriggers: int, postfix: str, file_extension: str):
    th0_str = format_th_for_filenames(th0)
    th1_str = format_th_for_filenames(th1)

    return "{:s}_{:s}_{:s}_{:s}_{:s}{:s}.{:s}".format(prefix, str(image_set).zfill(6), th0_str, th1_str, str(nTriggers).zfill(6), postfix, file_extension)


def test_set_and_get_DAC(pixet: Any, dev: Any):
    print("Set and get DAC test")
    th: int = 0
    dac_value: int = 50

    set_DAC_all_chips(pixet, dev, th, dac_value)
    dac_list: List[int] = get_all_th_DACS(pixet, dev, th)

    for d in dac_list:
        assert dac_value == d, (
            f"The set DAC value != the read DAC value... --> {dac_value} != {d}")


if __name__ == "__main__":
    print("Testing Advacam helper functions")

    dev, pixet = initialize_pypixet()

    test_set_and_get_DAC(pixet, dev)

    disconnect_pypixet(pixet, dev)
