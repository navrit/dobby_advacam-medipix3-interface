from setuptools import setup, Extension
from Cython.Build import cythonize

# Define the Cython extension module
ext_modules = [
    Extension(
        name="save_integers_to_file",  # The name of the generated .so or .pyd file
        sources=["save_integers_to_file.pyx"],  # The source file(s)
        # If you're using numpy, add numpy include directory here:
        # include_dirs=[np.get_include()]
    )
]

# Setup configuration
setup(
    name="save_integers_to_file",
    ext_modules=cythonize(ext_modules),  # This compiles the .pyx file to a C extension
    zip_safe=False  # Set to False to avoid issues with compiled extensions in zip files
)
