#!/usr/bin/env python3

import os
import shutil

program_name = "Advacam Medipix3 interface"
dist_dir = "dist" + os.sep + program_name
output_dir = r"C:\ACQUISITION\gitlab\BUILT" + os.sep + program_name
upx_dir = r"C:\ACQUISITION\gitlab\upx-5.0.1-win64"

os.system('conda activate .\\envs && pyinstaller advacam_medipix3.spec --noconfirm --clean --log-level=WARN --upx-dir ' + upx_dir)

# Rotate previous builds if output_dir exists
MAX_NUM_BACKUPS = 5
if os.path.exists(output_dir):
    # Remove the oldest backup if it exists
    oldest = output_dir + "_"+ str(MAX_NUM_BACKUPS)
    if os.path.exists(oldest):
        shutil.rmtree(oldest, ignore_errors=True)
    # Shift backups
    for i in range(MAX_NUM_BACKUPS - 1, 0, -1):
        src = f"{output_dir}_{i}"
        dst = f"{output_dir}_{i+1}"
        if os.path.exists(src):
            os.rename(src, dst)
    # Move current output_dir to _1
    os.rename(output_dir, output_dir + "_1")

shutil.rmtree(output_dir, ignore_errors=True)
print("Old output directory removed, if it existed.")
shutil.copytree(
	dist_dir,
	output_dir
)
print("New output directory created at:", output_dir)