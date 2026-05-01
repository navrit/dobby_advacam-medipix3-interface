# test_save_integers.py
import sys  # noqa
import os  # noqa
sys.path.insert(0, os.path.abspath("."))  # noqa
from save_integers_to_file import save_integers_to_file  # type:ignore  # noqa

# Example: create a large list of integers (for testing)
large_list = list(range(1280*512))  # 655,360 integers

# Call the Cython function to save the list to a file in chunks
save_integers_to_file(large_list, 'large_list_chunked.bin', chunk_size=1024*1024)

print("Data saved successfully")
