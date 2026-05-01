import os
import sysconfig
import pip
import sys
import locale
import traceback
import subprocess

if not hasattr(pip, "main"):
    import pip._internal as pip

PYTHON_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"
LOCALE_ENCODING = locale.getpreferredencoding()

os.environ.pop("PIP_REQ_TRACKER", None)


MODULES = [
    "hdf5py",
    "numpy",
    "matplotlib",
    "scipy",
]


def runProcess(*cmd, stdout=sys.stdout):
    print(cmd)
    with subprocess.Popen(cmd, stdout=stdout, stderr=subprocess.STDOUT) as proc:
        while True:
            retcode = proc.poll()
            if stdout is not sys.stdout:
                line = proc.stdout.readline()
                print(line.strip().decode(LOCALE_ENCODING, errors="ignore"))

            if retcode is not None:
                break


def main(
    modules,
    *,
    runInProc: bool = False,
    upgradeModules: bool = False,
    upgradePip: bool = False,
):
    """
    @param modules      list of modules (str)
    @param runInProc    run in process (for system python)
    @param upgradePip   upgrade pip package, if pixet is not in __main__
    """
    target = sysconfig.get_paths()["purelib"]
    if not runInProc and not target.startswith("libs"):
        # started from pyscripting
        target = f"libs/python{PYTHON_VERSION}/site-packages"

    cmd = [
        "install",
        f"--target={target}",
        "--ignore-installed",
        "--no-cache",
    ]
    if upgradeModules:
        cmd.append("--upgrade")

    if upgradePip and runInProc:
        runProcess(sys.executable, "-m", "pip", "install", "--upgrade", "pip")

    print(f"Target path: {os.path.abspath(target)}")

    if runInProc:
        runProcess(sys.executable, "-m", "pip", *cmd, *modules)
    else:
        os.environ["PYTHONPATH"] = "libs"
        os.environ.pop("PIP_REQ_TRACKER", None)

        pip.main([*cmd, *modules])


if __name__ == "__main__":
    main(
        MODULES,    # or sys.argv[1:]
        runInProc="pixet" not in dir(sys.modules["__main__"]),
        upgradeModules=True,
    )
