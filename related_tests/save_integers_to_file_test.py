# import os
# import pathlib
# import sys


# SCRIPT_DIR = pathlib.Path(os.path.dirname(os.path.abspath(__file__))).resolve().parents[2]  # noqa
# sys.path.append(os.path.dirname(SCRIPT_DIR))  # noqa
# SCRIPT_DIR = pathlib.Path(os.path.dirname(os.path.abspath(__file__))).resolve().parents[1]  # noqa
# sys.path.append(os.path.dirname(SCRIPT_DIR))  # noqa
# SCRIPT_DIR = pathlib.Path(os.path.dirname(os.path.abspath(__file__))).resolve().parents[0]  # noqa


# """ NOTE: Come back to this if we want extra speeeeeeed """
# from dobby.detectors.advacam_medipix3.related_tests.save_integers_to_file import save_integers_to_file  # noqa

# frame: list[int] = [4095] * (1280 * 512)
# output_file: str = r"F:\Jasper\Data\ACQUISITION_TEST\test.bin"
# save_integers_to_file(frame, output_file, chunk_size=512*1280)