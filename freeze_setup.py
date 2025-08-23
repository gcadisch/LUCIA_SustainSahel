import sys
sys.argv.append("bdist_msi")
from cx_Freeze import setup, Executable
import shutil
import os
try:
    shutil.rmtree("./build/exe.win32-2.7")
except  OSError, e :
    print(str(e))

# Dependencies are automatically detected, but it might need fine tuning.
build_exe_options = {}


# build_exe_options = {"packages": ["os"],
#                      "includes" : ["atexit", "re"], 
#                      "excludes": ["tkinter", "tk", "tcl"]}

# GUI applications require a different base on Windows (the default is for a
# console application).
base = None
if sys.platform == "win32":
    base = "Win32GUI"

setup(  name = "Lucia",
        version = "0.1",
        description = "My GUI application!",
        options = {"build_exe": build_exe_options},
        executables = [Executable("Lucia.pyw", base=base)])

shutil.copy("./luciaMasterPickled.dat", "./build/exe.win32-2.7/luciaMasterPickled.dat")
os.mkdir("./build/exe.win32-2.7/Libs")
shutil.copy("./libs/pcr-map-api.dll", "./build/exe.win32-2.7/libs/pcr-map-api.dll")