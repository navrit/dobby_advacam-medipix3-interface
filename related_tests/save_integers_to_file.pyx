# save_integers.pyx

from libc.stdlib cimport malloc, free
from cpython.mem cimport PyMem_Malloc
import struct


## BUILD INSTRUCTIONS FOR THIS FILE
# We need to build this for all python versions that call it, i.e. 3.7 (pixetpro) and 3.10 (current Dobby python version, could be newer when dependencies allow it)
# CMD not powershell

# 3.7
# conda deactivate
# conda deactivate
# cd dobby\detectors\advacam_medipix3\related_tests
# C:\Users\Medipix3_Bois\miniconda3\envs\pixetpro\python.exe setup.py build_ext --inplace

# 3.10 - whatever is the local virtual environment
# env\Scripts\activate.bat
# cd dobby\detectors\advacam_medipix3\related_tests
# python setup.py build_ext --inplace

# Define a function to save the list of integers to file in chunks
def save_integers_to_file(int[:] integers, str filename, int chunk_size=512*1280):
    cdef int n = len(integers)
    cdef int *arr
    cdef int start, end
    cdef int i

    # Open file for binary writing
    with open(filename, 'wb') as f:
        # for i in integers:
        #     f.write(struct.pack('i', i))  # 'i' format is for 32-bit signed integers

        # Process the integers in chunks
        for start in range(0, n, chunk_size):
            end = min(start + chunk_size, n)

            # Allocate memory for the current chunk of integers
            arr = <int *>malloc(<size_t> (end - start) * sizeof(int))  # Allocate memory for the chunk
            if arr == NULL:
                raise MemoryError("Unable to allocate memory for the integer chunk")

            try:
                # Copy the chunk of integers into the allocated memory
                for i in range(start, end):
                    arr[i - start] = integers[i]

                # Write the chunk of integers as 32-bit binary data
                for i in range(end - start):
                    f.write(struct.pack('i', arr[i]))  # 'i' format is for 32-bit signed integers

            finally:
                free(arr)  # Free the allocated memory after writing the chunk

