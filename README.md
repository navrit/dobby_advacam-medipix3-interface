# Advacam medipix3 interface

## Getting started

Create conda environment with conda env create --file=env.yml, add any extra pip packages IN THE YML FILE via pip: ...

matplotlib=3.4.3 is necessary because of a bug, see below:
https://stackoverflow.com/questions/74112099/importing-matplotlib-causes-int-argument-must-be-a-string-error
"TypeError: int() argument must be a string, a bytes-like object or a number, not 'KeyboardModifier'"
If we could move to a newer version of Python (3.8+), this would not be necessary.
We need it for Qt5Agg

---------------------------------

```
conda deactivate
cd advacam_medipix3
conda env create --file=env.yml --prefix .\envs
conda activate C:\ACQUISITION\gitlab\advacam_medipix3\envs
```

Use debugpy version 2024.6.0