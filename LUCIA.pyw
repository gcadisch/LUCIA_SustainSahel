from __future__ import unicode_literals

import sys
import os
import cProfile
import random
import string
import traceback
import locale
locale.setlocale(locale.LC_ALL, 'C')
os.environ["LC_NUMERIC"] = "C.UTF-8"
os.environ["LC_ALL"] = "C.UTF-8"


from multiprocessing import freeze_support

if sys.platform == "win32":
    import bottleneck # help out pyinstaller with WinPython pandas
    bottleneck.__version__ = '1.2.1'

if sys.version_info < (3, 0):
    print("Python 3 required. Please try running")
    print("   python3 LUCIA.pyw")
    exit(1)

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

try:
    from PyQt5.QtWidgets import QApplication, QSplashScreen, QDialog
    from PyQt5.QtGui import QIcon, QPixmap, QFont
    from PyQt5.QtCore import QTimer, QProcess, QDir, QSettings, QFile, QIODevice
    from PyQt5.Qt import Qt
except:
    print("Required system libraries are missing. Please install them with the following command:")
    print("sudo apt update && sudo apt install python3-pyqt5 python3-numpy python3-pandas "
          "python3-docopt libqwt-qt5-dev python3-pyqt5.qtsvg pyqt5-dev-tools python3-qwt "
          "libqt5charts5 libgdal26 libboost-all-dev libglu1-mesa libopengl0 xdg-utils && sudo pip3 install openpyxl pathos")
    print("\nFor Conda installations, please run the following command:")
    print("conda install -c conda-forge numpy pandas docopt pyqt pythonqwt matplotlib openpyxl scipy pathos")
    exit(1)

# doesn't always work with every python qt installation... don't know why...
''' commented out bc we use conda now for software distribution
BUILD_EXE_NEW = False
if not BUILD_EXE_NEW and os.path.exists("./src/mkpyqt.py"):
    sys.argv = ['', '-r']
    #execfile("./src/mkpyqt.py", )
    exec(open("./src/mkpyqt.py").read()) # compatible with python 2 and 3
'''
# pyrcc5 -o images_rc.py images.qrc


from src.core.ProfileDialog import ProfileDialog
from src.core.Profil import Profil #TODO This is not good as there is an object later that is calles "profile" -> clarify this
from src.wizards.CreateProfileWizard import CreateProfileWizard
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
import src.globals as GLOBAL_VAR
from src.core.utils import qt_to_str, qt_to_bool, get_builtin_pcraster_path

CPROFILE = False
BUILD_EXE = True
BUILD_DOC = False



def load_pcraster(pcraster_dir):  
    from ctypes import cdll
    import glob

    so_subdir = 'none'

    if sys.platform == "win32":
        search_lib = 'pcraster_aguila.dll'
    else:
        search_lib = 'libpcraster_aguila.so*'

    res = glob.glob(pcraster_dir + '/lib/' + search_lib)
    if len(res) > 0:
        so_subdir = '/lib/'
    else:
        res = glob.glob(pcraster_dir + '/bin/' + search_lib)
        if len(res) > 0:
            so_subdir = '/bin/'

    python_dir = pcraster_dir + '/python'
    so_dir = pcraster_dir + so_subdir
    if not os.path.isdir(so_dir):
        # no .so subdirectory could be found
        return False

    if os.path.isdir(python_dir):
        sys.path.insert(0, python_dir)

    if "PYTHONPATH" in os.environ:
        os.environ["PYTHONPATH"] = python_dir + os.pathsep + os.environ["PYTHONPATH"]
    else:
        os.environ["PYTHONPATH"] = python_dir

    if sys.platform == "win32":
        os.environ["PATH"] = so_dir + os.pathsep + os.environ["PATH"]
        return
        #libs = ['pcraster_dal.dll', 'pcraster_old_calc.dll', 'pcraster_aguila.dll', 'pcraster_moc.dll', 'pcraster_model_engine.dll', 'pcraster_python_utils.dll']
    else:
        os.environ["PATH"] = so_dir + os.pathsep + os.environ["PATH"]
        ld = os.environ["LD_LIBRARY_PATH"] if "LD_LIBRARY_PATH" in os.environ else ""
        if len(ld) > 0:
            ld = ld + ":"
        ld = ld + so_dir
        os.environ["LD_LIBRARY_PATH"] = ld
        libs = ['libpcraster_dal.so*', 'libpcraster_old_calc.so*', 'libpcraster_aguila.so*', 'libpcraster_moc.so*', 'libpcraster_model_engine.so*', 'libpcraster_python_utils.so*']
    
    for lib in libs:
        res = glob.glob(so_dir + lib)
        if len(res) > 0:
            try:
                cdll.LoadLibrary(res[0])
            except Exception as e:
                print(str(e))
                pass

def find_executable(executable_name, check_path):
    _ = os.path.join(os.path.dirname(sys.executable), check_path, executable_name)
    executable_path = None
    if os.path.exists(_):
        executable_path = _
    else:
        for path in sys.path:
            print(path)
            _ = os.path.join(path, executable_name)
            if os.path.exists(_):
                executable_path = _
#             elif os.path.exists("C:\\Python27\Scripts\pyinstaller.exe"):
#                 executable_path = "C:\\Python27\Scripts\pyinstaller.exe"
        if executable_path:
            print('Found pyinstaller at: %s' % _)
        else:
            executable_path = executable_name
            raise OSError("PyInstaller not found!")

    return executable_path


def generate_docs_and_ui_files():
    if not BUILD_EXE:
        try:
            p = QProcess() # used to start external 
            p.setWorkingDirectory(QDir().currentPath())
            pyrcc5_path = find_executable(r'pyrcc5.exe', check_path=r'Lib\site-packages\PyQt5')
            p.startDetached(pyrcc5_path, ["-o", "resources_rc.py", "resources.qrc"])
            if BUILD_DOC:
                myEpyDoc = QProcess()
                myEpyDoc.startDetached("python.exe", ["C:/Python26/Scripts/epydoc.py", "--config", "documentation/epydoc/lucia_epydoc.conf"])

        except WindowsError as e:
            print("error", __name__, str(e))

def id_generator(size=4, chars=string.ascii_uppercase + string.digits):
    return ''.join(random.choice(chars) for x in range(size))

def Lucia_Main():
    # set up QApplication object. There is exactly ONE QApplication object no matter the number of windows
    app = QApplication(sys.argv)
    app.setOrganizationName(GLOBAL_VAR.USER_SCOPER_NAME_FOR_SETTINGS)
    app.setOrganizationDomain("https://www.uni-hohenheim.de/1597.html?typo3state=institutions&lsfid=35")
    app.setApplicationName("LUCIA")
    app.setApplicationVersion(GLOBAL_VAR.LUCIA_GUI_VERSION)

    end = False # useless, delete # TODO

    settingsFilePath = os.path.dirname(str(QSettings(QSettings.IniFormat, QSettings.UserScope, GLOBAL_VAR.USER_SCOPER_NAME_FOR_SETTINGS, "LUCIA").fileName()))
    if not os.path.exists(settingsFilePath):
        os.makedirs(settingsFilePath)
    randomStringPart = ""
    guiLogFile = os.path.join(settingsFilePath, u"lucia_gui{0}.log".format(randomStringPart))
    if QFile(guiLogFile).exists():
        if not QFile(guiLogFile).open(QIODevice.WriteOnly):
            randomStringPart = id_generator()
            guiLogFile = os.path.join(settingsFilePath, u"lucia_gui{0}.log".format(randomStringPart))


    # set up debugging

    #exeLogFile = os.path.join(settingsFilePath, u"lucia_exe{0}.log".format(randomStringPart))
    #try:
    #    sys.stderr = open(exeLogFile, "w")
    #except (IOError) as why:
    #    print(str(why))
    DebugAndLog.setFile(guiLogFile)

    # load profile
    profile = Profil(os.getcwd())

    # show profile dialog, if desired
    if qt_to_bool(Settings().read("show_select_profile", "True")) == True:
        profile_dialog = ProfileDialog(profile)
        ok = profile_dialog.exec_()
        if ok != 1:
            return
    
    # try to load PCRaster libraries
    pcraster_folder_path = qt_to_str(Settings().read("pcraster_folder_path", "NO_PATH"))
    if pcraster_folder_path == "NO_PATH" or not os.path.exists(pcraster_folder_path):
        wizard = CreateProfileWizard(profile)
        wizard.setStartId(3)
        if wizard.exec_() == QDialog.Rejected:
            return

    pcraster_folder_path = qt_to_str(Settings().read("pcraster_folder_path", "NO_PATH"))
    if pcraster_folder_path in ('', 'BUILTIN', 'NO_PATH'):
        # use built-in pcraster
        pcraster_folder_path = get_builtin_pcraster_path()
        if os.path.isdir(pcraster_folder_path):
            Settings().write("pcraster_folder_path", pcraster_folder_path)

    load_pcraster(pcraster_folder_path)

    profile.checkForPCRasterTools()

    import resources_rc
    # show splash screen
    app.setWindowIcon(QIcon(QPixmap(":/splash/pictures/logo.png")))
    pixmap = QPixmap(":/splash/pictures/splash.png")
    splash = None
    if os.getenv("LUCIA_NO_SPLASH", "0") == "1":
        pass
    else:
        splash = QSplashScreen(pixmap)
        
        font = QFont()
        font.setWeight(QFont.Bold)
        splash.setFont(font)

        print_splash = "LUCIA {0}\nProject: {1}\n\n".format(
                GLOBAL_VAR.LUCIA_GUI_VERSION, profile.getCurrentProfilePath(), "")
        splash.showMessage(print_splash, (int(Qt.AlignRight) | int(Qt.AlignBottom)), Qt.black)
        splash.show()
    
    # show main window # CRASHES HERE
    # while 'MainWindow' not in sys.modules:
    #     try:
    #         from src.core.MainWindow import MainWindow   # also loads resources, needed for splashscreen
    #     except ImportError: # this is a bit bad style, but fixes #86 for now.
    #         print("The 'pcraster' module was not found or in the wrong version, please re-select the 'pcraster' directory.")
    #         wizard = CreateProfileWizard(profile)
    #         wizard.setStartId(3)
    #         if wizard.exec_() == QDialog.Rejected:
    #             return
        
    try:
        from pcraster import readmap, pcr2numpy
    except ImportError:
        print("The 'pcraster' module was not found or in the wrong version, please re-select the 'pcraster' directory.")
        wizard = CreateProfileWizard(profile)
        wizard.setStartId(3)
        if wizard.exec_() == QDialog.Rejected:
            return
    from src.core.MainWindow import MainWindow   # also loads resources, needed for splashscreen   
    myMainWindow = MainWindow(profile)

    if myMainWindow.quitApplicationFlag():
        return
    
    myMainWindow.hide()
    myMainWindow.my_mainWindow_init_(splash)
    myMainWindow.show()
    if splash:
        splash.finish(myMainWindow)

    closeState = app.exec_()

    #myMainWindow.scenarioMail.clearEmailPasswordBeforeClosingLucia()
    DebugAndLog().writeLog("exec status LUCIA:", closeState)




def callgraph_start():
    if BUILD_DOC:
        import pycallgraph
        print("START BUILD DOCS")
        pycallgraph.start_trace()

def callgraph_make_graph():
    if BUILD_DOC:
        import pycallgraph
        print("BUILD DOCS")
        pycallgraph.make_dot_graph('documentation/callGraph/lucia_call_graph.png')




if __name__ == "__main__":
    freeze_support() # needed for multiprocessing on windows
    callgraph_start() # callgraph support
    if CPROFILE: # cProfile relevant
        cProfile.run("Lucia_Main()", "profile_run_lucia")
        import pstats
        p = pstats.Stats('profile_run_lucia')
        p.sort_stats('time').print_stats(20)

    else: # standard use case - starting the program
        generate_docs_and_ui_files()

        Lucia_Main()
            

        callgraph_make_graph()
        print("LUCIA terminated normally")

        # try:
        #     Lucia_Main()
        # except:
        #     Settings().write("show_select_profile", "True")
        #     for i in traceback.extract_tb(sys.exc_info()[-1]):
        #         DebugAndLog().writeLog(str(i))
        #         print(i)
        #     print(sys.exc_info()[0])
        #     DebugAndLog().writeLog(str(sys.exc_info()[0]))

        # callgraph_make_graph()
        # print("LUCIA terminated normally")

#     # if closeState == 2:
#     #     end = False
#     #     myMainWindow.deleteLater()
#     # else:
#     #     end = True



#     return 
#     while not end:


#         profile_dialog = ProfileDialog(profile)

#         DebugAndLog().writeLog("ShowSelectProfile:", qt_to_str(Settings().read("show_select_profile", "True")))

#         if qt_to_bool(Settings().read("show_select_profile", "True")) == True:
#             ok = profile_dialog.exec_()
#         else:
#             ok = 1
        
#         while ok == 2:
#             ok = profile_dialog.exec_()
        
#         if ok == 1:
#             if os.getenv("LUCIA_NO_SPLASH", "0") == "1":
#                 splash.hide()
#             else:
#                 splash.show()
#             Settings().write("profile_path", profile.getCurrentProfilePath())
#             path = qt_to_str(Settings().read("pcraster_folder_path", "NO_PATH"))

#             first = True
#             while not profile.checkPCRasterPath(path):
#                 if first:
#                     wizard = CreateProfileWizard(profile)
#                     wizard.setStartId(3)
#                     first = False

#                 if QDialog.Rejected == wizard.exec_():
#                     return
#                 else:
#                     path = qt_to_str(Settings().read("pcraster_folder_path", "NO_PATH"))

#             myMainWindow = MainWindow(profile)

#             if myMainWindow.quitApplicationFlag():
#                 return
#             myMainWindow.hide()
# #           myMainWindow.setEnabled(False)
#             myMainWindow.my_mainWindow_init_(splash)

#         if ok == 0:
#             end = True
#             return False

#         def endSplash():
#             myMainWindow.show()
#             splash.finish(myMainWindow)
# #           myMainWindow.setEnabled(True)

#         if myMainWindow:
#             QTimer.singleShot(0, endSplash)
#             myMainWindow.show()

#         else:
#             splash.close()

#         closeState = app.exec_()
#         myMainWindow.scenarioMail.clearEmailPasswordBeforeClosingLucia()
#         DebugAndLog().writeLog("exec status LUCIA:", closeState)

#         if closeState == 2:
#             end = False
#             myMainWindow.deleteLater()
#         else:
#             end = True
