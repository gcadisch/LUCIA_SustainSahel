import sys
import os
import shutil
import time

sys.setrecursionlimit(3000)

from subprocess import Popen, PIPE
import src.globals as GLOBAL_VAR

def start_LUCIA_EXE_after_build():
#    os.system ("start /d \"P:\\Lucia_PyQt_v3\\dist\\LUCIA\\\" LUCIA.exe")
#    time.sleep(5)
#    arg_list = []
#    arg_list.append("f:\\Program Files\\Notepad++\\notepad++.exe")
#    p = os.path.join(os.getcwd(), "dist/LUCIA.exe.log")
#    arg_list.append(p)
#    Popen(arg_list,  cwd=os.getcwd())
    pass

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
        print(e)
        flag = False

    if flag:
        with open("./src/globals/__init__.py", 'w') as f:
             f.write("".join(newFile))

    import src.globals as GLOBAL_VAR
    reload(GLOBAL_VAR)
#     print(GLOBAL_VAR.LUCIA_GUI_VERSION)


def run_inno_setup():

    # Build both, update and insaller EXE
    argument_list = []
    argument_list.append(".\\InnoSetup5\\iscc.exe")
    argument_list.append("/dVERSION_NAME=" + GLOBAL_VAR.LUCIA_GUI_VERSION)
    argument_list.append("/cc")
    argument_list.append(".\\setupFolder\\update\\luciaUpdateScript.iss")
    print('Popen 1')
    Popen(argument_list,  cwd=os.getcwd()).wait()
    argument_list.pop()
    argument_list.append(".\\setupFolder\\luciaInnoSetupScript.iss")
    print('Popen 2')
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
def run_py2_exe():
    pyinstaller_path = r"pyinstaller"

    try:
        shutil.rmtree("./dist")
        shutil.rmtree("./build")
    except OSError:
        pass

    Popen([pyinstaller_path, "comb_spec_linux.spec"]).wait()
    #print(pyinstaller_path)
    print('Done with pyinstaller!')
    return

def release_build():
    run_py2_exe()
#    run_inno_setup()
#    increase_version_number(increase_release_build)

def developer_build():

    run_py2_exe()
#    start_LUCIA_EXE_after_build()
#    run_inno_setup()
	#increase_version_number(increase_build_number)


if __name__ == '__main__':
    print("Please call the script")
    print("release_build_setup.py")
    print("or")
    print("developer_build_setup.py")
    print("Both of these may be found in the highest level of the LUCIA folder hierarchy")




