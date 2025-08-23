import sys
import os
import shutil
import time
import timeit
from subprocess import Popen

import src.globals as GLOBAL_VAR
import imp

sys.setrecursionlimit(5000) # pyinstaller needs an increased recursion limit

def copy_and_overwrite(from_path, to_path):
    if os.path.exists(to_path):
        shutil.rmtree(to_path)
    shutil.copytree(from_path, to_path)
    return

def increase_release_build(values):
    high = values[1]
    high = int(high) + 1
    new = "\"{0}.{1}.{2}\"\n".format(values[0], high, 0)
    return new

def increase_build_number(values):
    high = values[2]
    high = int(high) + 1
    new = "\"{0}.{1}.{2}\"\n".format(values[0], values[1], high)
    return new

def increase_version_number(increase_function):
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
    imp.reload(GLOBAL_VAR)


def run_inno_setup():
    res = 1
    argument_list = []
    argument_list.append(".\\InnoSetup5\\iscc.exe")
    argument_list.append("/dVERSION_NAME=" + GLOBAL_VAR.LUCIA_GUI_VERSION)
    argument_list.append("/cc")
    argument_list.append(".\\setupFolder\\update\\luciaUpdateScript.iss")

    Popen(argument_list,  cwd=os.getcwd()).wait()
    argument_list.pop()
    argument_list.append(".\\setupFolder\\luciaInnoSetupScript.iss")

    res = Popen(argument_list,  cwd=os.getcwd()).wait()

    with open(".\\setupFolder\\current_lucia.version", 'w') as f:
        f.write("LUCIA_GUI_VERSION=\"{0}\"".format(GLOBAL_VAR.LUCIA_GUI_VERSION))

    if res != 0:
        return False
    else:
        return True


def run_pyinstaller():
    _ = os.path.join(os.path.dirname(sys.executable), r'Scripts/pyinstaller.exe')
    pyinstaller_path = None
    res = 1
    if os.path.exists(_):
        pyinstaller_path = _
    else:
        for path in sys.path:
            print(path)
            _ = os.path.join(path, r'pyinstaller.exe')
            if os.path.exists(_):
                pyinstaller_path = _

    if pyinstaller_path:
        print('Found pyinstaller at: %s' % _)
    else:
        raise OSError("PyInstaller not found!")

    print("Current directory: " + os.getcwd())
    print("Pyinstaller path: " + pyinstaller_path)

    try:
        #print("Remove \"build\" and \"dist\" folder uncommented for test. It builds much faster the second time !!!!")
        shutil.rmtree("./dist")
        pass
    except OSError:
        print("dist directory doesn't exist...build process will create it")

    try:
        #print("Remove \"build\" and \"dist\" folder uncommented for test. It builds much faster the second time !!!!")
        shutil.rmtree("./build")
        pass
    except OSError:
        print("build directory doesn't exist...build process will create it")

    if os.path.isfile(pyinstaller_path):
        print(pyinstaller_path)
        res = Popen([pyinstaller_path, "comb_spec.spec"]).wait()
        print('Done with pyinstaller!')
        #copy_and_overwrite(".\libs\Lib", '.\dist\Lib')
    if res != 0:
        return False
    else:
        return True


def check_proceed():
    reply = str(input('This will create a build with the version number ' + GLOBAL_VAR.LUCIA_GUI_VERSION + '. Is this ok? (y/n): ')).lower().strip()
    return True if reply[0] == 'y' else False

def release_build():
    #increase_version_number(increase_release_build)
    if not check_proceed():
        return False
    
    if not run_pyinstaller():
        print('Creating build and dist were unsuccessful!')
        return False

    if not run_inno_setup():
        print('Innosetup did not succeed!')
        return False
        
    return True


def developer_build():
    #increase_version_number(increase_build_number)
    if not check_proceed():
        return False

    start_time = timeit.default_timer()

    if not run_pyinstaller():
        print('Creating build and dist were unsuccessful!')
        return False

    if not run_inno_setup():
        print('Innosetup did not succeed!')
        return False
        
    end_time = timeit.default_timer()
    print('Total time to make the developer build: %0.3f seconds' % (end_time - start_time))
    return True


if __name__ == '__main__':
    print("Please call the script")
    print("release_build_setup.py")
    print("or")
    print("developer_build_setup.py")
    print("Both of these may be found in the highest level of the LUCIA folder hierarchy")
