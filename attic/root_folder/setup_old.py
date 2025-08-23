import sys
import py2exe
from distutils.core import setup
import os
import shutil
import time

# import numpy
# 
sys.setrecursionlimit(3000)

from subprocess import Popen
import src.globals as GLOBAL_VAR

def start_LUCIA_EXE_after_build():    
    os.system ("start /d \"P:\\Lucia_PyQt_v3\\dist\\\" LUCIA.exe")
    time.sleep(5)
    arg_list = []
    arg_list.append("f:\\Program Files\\Notepad++\\notepad++.exe")
    p = os.path.join(os.getcwd(), "dist/LUCIA.exe.log")
    arg_list.append(p)
    Popen(arg_list,  cwd=os.getcwd())

def increase_release_build(values):
    high = values[1]
    high = int(high) + 1
    new = "\"{0}.{1}.{2}.beta\"\n".format(values[0], high, 0) 
    return new
    
def increase_build_number(values):
    high = values[2]
    high = int(high) + 1
    new = "\"{0}.{1}.{2}.beta\"\n".format(values[0], values[1], high) 
    return new

def increase_version_number(increase_function):
#     print(GLOBAL_VAR.LUCIA_GUI_VERSION)
    newFile = []
    flag = True
    try:
        with open("./src/globals/__init__.py", 'r') as f:
            for l in f.readlines():
                if 'LUCIA_GUI_VERSION' in l:
                    rest = l[:l.find('\"')]
                    number_string = l[l.find('\"') + 1:l.rfind('\"')]
                    values = number_string.split(".")
                    
                    
                    new = rest + increase_function(values)
                    newFile.append(new)    
                        
                else:
                    newFile.append(l)
    except (IOError) as e:
        flag = False
    
    if flag:
        with open("./src/globals/__init__.py", 'w') as f:
             f.write("".join(newFile))

    import src.globals as GLOBAL_VAR
    reload(GLOBAL_VAR)
#     print(GLOBAL_VAR.LUCIA_GUI_VERSION)


def run_inno_setup():
    #"c:\Program Files (x86)\Inno Setup 5\iscc.exe" /dVERSION_NAME=%VERSION_STRING%.%VERSION_STRING_BUILD% /cc %~dp0\Setup_Installer\%INNO_SETUP_SKRIPT%

    # Build both, update and insaller EXE
    argument_list = []
    argument_list.append(".\\InnoSetup5\\iscc.exe")
    argument_list.append("/dVERSION_NAME=" + GLOBAL_VAR.LUCIA_GUI_VERSION)
    argument_list.append("/cc")
    argument_list.append(".\\setupFolder\\update\\luciaUpdateScript.iss")
    Popen(argument_list,  cwd=os.getcwd()).wait()
    argument_list.pop()
    argument_list.append(".\\setupFolder\\luciaInnoSetupScript.iss")
    Popen(argument_list,  cwd=os.getcwd()).wait()
    
    with open(".\\setupFolder\\current_lucia.version", 'w') as f:
        f.write("LUCIA_GUI_VERSION=\"{0}\"".format(GLOBAL_VAR.LUCIA_GUI_VERSION))
    
    updateFlag = False
    runInstallerFlag = False
    
    if runInstallerFlag:
        argument_list = []
        if updateFlag:
            argument_list.append(".\\setupFolder\\update\\setup_update_2.8.6.exe")
        else:
            argument_list.append(".\\setupFolder\\setup_2.8.6.beta.exe")
        argument_list.append("/SILENT")
        
        Popen(argument_list,  cwd=os.getcwd())

##########################################################################
### SCRIPT START
import matplotlib
import matplotlib.backends.backend_tkagg
def run_py2_exe():
    sys.argv.append("py2exe")
    print(os.getcwd())
    try:    
        shutil.rmtree("./dist")
        shutil.rmtree("./build")
    except OSError as e:
        print(str(e))
    setup(
        data_files=matplotlib.get_py2exe_datafiles(),
          windows=[
                   {
                    "script": "LUCIA.pyw",
                    "icon_resources": [(1, "./pictures/logo.ico")]
                    }
                    ],
          options={"py2exe": 	{
                                  "includes":["urllib", "email", "sip", "PyQt4.Qt", "PyQt4.Qwt5", "PyQt4.QtSvg", "ctypes", 'matplotlib', 'matplotlib.backends.backend_tkagg', 'FileDialog', 'pathos'], 
                                  "dll_excludes": ["api-ms-win-core-profile-l1-1-0.dll",
                                                   "api-ms-win-core-errorhandling-l1-1-1.dll", 
                                                   "api-ms-win-core-delayload-l1-1-1.dll",
                                                   "api-ms-win-core-registry-l1-1-0.dll",
                                                   "api-ms-win-core-handle-l1-1-0.dll",
                                                   "api-ms-win-core-heap-l2-1-0.dll",
                                                   "api-ms-win-core-localization-obsolete-l1-3-0.dll",
                                                   "api-ms-win-core-synch-l1-2-0.dll",
                                                   "api-ms-win-core-sysinfo-l1-2-1.dll",
                                                   "api-ms-win-core-string-l1-1-0.dll", 
                                                   "api-ms-win-core-processthreads-l1-1-2.dll",
                                                   "api-ms-win-core-libraryloader-l1-2-0.dll",
                                                   "api-ms-win-core-string-obsolete-l1-1-0.dll",
                                                   "api-ms-win-security-base-l1-2-0.dll",
                                                   "api-ms-win-core-heap-l1-2-0.dll",
                                                   #============================
                                                   # "api-ms-win-crt-runtime-l1-1-0.dll",
                                                   # "api-ms-win-crt-private-l1-1-0.dll",
                                                   # "api-ms-win-core-interlocked-l1-2-0.dll",
                                                   # "api-ms-win-core-debug-l1-1-1.dll",
                                                   #============================
                                                   "libmmd.dll", "libifcoremd.dll", 
                                                   "svml_dispmd.dll", "libzmq.pyd",
                                                   "libiomp5md.dll", "QtSvg4.dll", ],
                                 "optimize": 1,
                                 "bundle_files": 3,
                                     "excludes":["tcl",
                                            "doctest",
                                            '_LWPCookieJar',
                                            '_MozillaCookieJar',    
                                            'webbrowser', 'statsmodels', 'scipy'],
                                 "compressed": True}},
          zipfile   =  r"libs\modules.dat",
     
         # ascii=True
         )
    
    shutil.copy("./libs/pcr-map-api.dll", "./dist/libs/pcr-map-api.dll")
    
    shutil.copy("./libs/QtCore4.dll", "./dist/libs/QtCore4.dll")
    shutil.copy("./libs/QtGui4.dll", "./dist/libs/QtGui4.dll")
    shutil.copy("./libs/QtSvg4.dll", "./dist/libs/QtSvg4.dll")
    
    
    '''
                                     "excludes":["Tkconstants",
                                            "Tkinter",
                                            "tcl",
                                            "doctest",
                                            '_LWPCookieJar',
                                            '_MozillaCookieJar',    
                                            'webbrowser'],
    
    

                              "excludes":['_ssl', 'tk', 'Tkinter', 'tkinter', 'TkInter',
                                            'pyreadline', 'difflib', 'doctest', 'locale',
                                            'optparse', 'pickle', 'calendar', 'ConfigParser',
                                            'SocketServer',
                                            '_LWPCookieJar',
                                            '_MozillaCookieJar',	
                                            'cProfile',
                                            'email',
                                            'httplib',
                                            'socket',
                                            'threading',
                                            'unittest',
                                            'urllib',
                                            'urllib2',
                                            'webbrowser'],
'''

    
def release_build():
    #increase_version_number(increase_release_build)
    run_py2_exe()
    run_inno_setup()
    
def developer_build():
    increase_version_number(increase_build_number)
    run_py2_exe()
    start_LUCIA_EXE_after_build()
#     run_inno_setup()
    


if __name__ == '__main__':
    print("Bitte rufe das Skript")
    print("release_build_setup.py")
    print("oder")
    print("developer_build_setup.py")
    print("auf.....")
    print("Beide befinden sich auf der obersten Ebene in LuciaPyQt Ordner bzw. auf der")
    print("Selben Ebene in Eclipse wie das alte setup.py")
    

    
