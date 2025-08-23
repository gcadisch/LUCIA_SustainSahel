import subprocess
import sys
import traceback
import os
import io
import pickle
import time as py_time
import time
import shlex
import argparse
import signal

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning) 
import imp

import locale
locale.setlocale(locale.LC_ALL, 'C')
os.environ["LC_NUMERIC"] = "C.UTF-8"
os.environ["LC_ALL"] = "C.UTF-8"

from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QPushButton, \
                        QListWidget, QProgressBar, QHBoxLayout, QMenu, \
                        QFileDialog, QMessageBox, QAbstractItemView, \
                        QAction, QSplitter
    
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QProcess, \
                        QDir, pyqtSlot, QPoint, QFile, \
                        QIODevice, QDataStream, QCoreApplication
    
from PyQt5.Qt import Qt, QWidget

from pcraster.framework import MonteCarloFramework, DynamicFramework
from src.core.utils import open_explorer

from . mpmas_tcp_connection import MpmasTcpConnection

from . lucia import LuPy, get_stand_alone_parameter
from . choice_coupling import Choice_Run
from . lucia_run import LuciaRun
from . coupling import CoupledRun

CONST_YEAR = 365
# CONST_MPMAS_DEFAULT_SCENARIO = os.getenv("mpmas_scenario", "boranaST_F3D00V10P10S30K5_")
CONST_MPMAS_DEFAULT_SCENARIO = os.getenv("mpmas_scenario", "boranaST_multiherdTest_")

class EmbeddedMPMAS(QThread):
    update_mpmas = pyqtSignal('QString', name='update_mpmas')
    def __init__(self):
        QThread.__init__(self)
        self.mpmas_scenario_name = ''
        self.mpmas_folder_path = ''
        self.mpmas_run_command = ''

    def run(self):
        # environment variables always take precedence over configured settings
        if "MPMAS_FOLDER_PATH" in os.environ:
            self.mpmas_folder_path = os.environ["MPMAS_FOLDER_PATH"]
        if "MPMAS_RUN_COMMAND" in os.environ:
            self.mpmas_run_command = os.environ["MPMAS_RUN_COMMAND"]
            
        if os.path.exists(self.mpmas_folder_path):
            for path in self.execute():
                self.update_mpmas.emit(str(path))
        else:
            print("MPMAS folder " + str(self.mpmas_folder_path) + " not found!")
    
    def execute(self):
        
        mpmas_scenario = self.mpmas_scenario_name
        mpmas_host = '127.0.0.1'
        mpmas_port = '7777'

        mpmas_env = os.environ.copy()
        mpmas_env["mpmas_lucia_host"] = mpmas_host
        mpmas_env["mpmas_lucia_port"] = mpmas_port
        mpmas_env["mpmas_scenario"] = mpmas_scenario


        mpmas_folder_path = self.mpmas_folder_path
        mpmas_run_command = self.mpmas_run_command

        yield "Using MPMAS folder path: " + mpmas_folder_path
        yield "Using MPMAS run command: " + mpmas_run_command

        if len(mpmas_run_command) > 0:
            cmd = shlex.split(mpmas_run_command)
        else:
            is_64bits = sys.maxsize > 2**32
            if os.name == 'nt':
                if is_64bits:
                    exename = 'MpmasMPtcp.exe'
                else:
                    exename = 'MpmasMP32tcp.exe'
            elif os.name == 'posix':
                exename = 'mpmasMPtcp'
            else:
                raise OSError('Lucia not configured to run on os:', os.name)
            fullexe = os.path.join(mpmas_folder_path, exename)
            cmd = [ fullexe, '-N' + mpmas_scenario, '-J2', '-cmpmasCbcOptions.txt', '-T85', '-tGrazingUnits', '-h' + mpmas_host, '-x' + mpmas_port, '-Pgis3' ]

        yield "Running " + str(cmd)

        #cwd = os.getcwd()
        #os.chdir(mpmas_folder_path)
        popen = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, cwd=mpmas_folder_path, env=mpmas_env)
        #os.chdir(cwd)
        
        for stdout_line in iter(popen.stdout.readline, ""):
            yield stdout_line 
        popen.stdout.close()
        return_code = popen.wait()
        if return_code:
            raise subprocess.CalledProcessError(return_code, cmd)


class CouplingBootstrap(QObject):
    def __init__(self, parent, mapPath, scenarioName, **keywords):
        super(CouplingBootstrap, self).__init__()
        self.counter = 0
        self.arg_dict = keywords
        self.arg_dict['map_path'] = mapPath
        self.scenarioPath = mapPath
        self.range = int(keywords["End="])
        self.mpmas_folder_path = keywords["mpmas_folder_path="]
        self.mpmas_run_command = keywords["mpmas_run_command="]
        self.mpmas_scenario_name = CONST_MPMAS_DEFAULT_SCENARIO
        self.pause_flag = False
        self.MLL_Coupling = False
        self.p = None
        self.mpmas = None
        self.mpmas_output_logfile = None
        self.lucia_output_logfile = None

        # check for local mpmas in project directory
        local_mpmas_path = os.path.join(os.path.abspath(os.path.join(self.scenarioPath, '..')), 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path

        # check for local mpmas in scenario directory
        local_mpmas_path = os.path.join(os.path.abspath(os.path.join(self.scenarioPath, '..', '..')), 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path  

        # check for local mpmas in scenario/maps directory
        local_mpmas_path = os.path.join(self.scenarioPath, 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path

    @pyqtSlot()
    def thread_finished(self):
        self.pause_flag = False
        if os.path.exists("./.scenario_is_running"):
            os.remove("./.scenario_is_running")

        if self.lucia_output_logfile is not None:
            self.lucia_output_logfile.close()
        if self.mpmas_output_logfile is not None:
            self.mpmas_output_logfile.close()
    
    @pyqtSlot('QString')
    def add(self, text):
        if self.lucia_output_logfile is not None:
            self.lucia_output_logfile.write(str(text) + "\n")
        else:
            print(str(text))

    @pyqtSlot('QString')
    def addMPMAS(self, text):
        if self.mpmas_output_logfile is not None:
            self.mpmas_output_logfile.write(str(text) + "\n")
        else:
            self.add("MPMAS: " + str(text))
    
    def set_output_logfile(self, path):
        self.lucia_output_logfile = open(path, "w+", buffering=1) # line buffering

    def set_mpmas_output_logfile(self, path):
        self.mpmas_output_logfile = open(path, "w+", buffering=1) # line buffering

    def set_mpmas_scenario(self, mpmas_scenario):
        self.mpmas_scenario_name = mpmas_scenario

    def checkIfModelIsRunning(self):
        if "client" in self.arg_dict:
            if self.arg_dict["client"] == "True":
                return True
        if os.path.exists("./.scenario_is_running"):
            return False
        return True

    def pause_thread(self):
        if self.p:
            self.pause_flag = not self.pause_flag
            self.p.pauseModel(self.pause_flag)
            self.check_pause_button()
        return

    def check_pause_button(self):
        if self.pause_flag:
            self.pushButtonPause.setText("Resume ....")
        else:
            self.pushButtonPause.setText("Pause")
        return

    def cancel_lupy(self):
        if self.p:
            self.add("Please wait .......")
            try:
                self.p.stopModel()
            except AttributeError:
                pass
            self.pause_flag = False
            self.check_pause_button()
            self.p.finish_coupling()
            self.add("Simulation was cancelled")
            
            if self.mpmas:
                self.mpmas.terminate()



    def startMPMAS(self):
        self.mpmas = EmbeddedMPMAS()
        self.mpmas.mpmas_scenario_name = self.mpmas_scenario_name
        self.mpmas.mpmas_folder_path = self.mpmas_folder_path
        self.mpmas.mpmas_run_command = self.mpmas_run_command
        self.mpmas.update_mpmas.connect(self.addMPMAS)
        self.mpmas.start()

    def run_lupy(self):
        # if not self.checkIfModelIsRunning():
        #     status = QMessageBox.warning(QWidget(), "Model is currently running", "It seems the model is currently running\nPlease press\n\"Abort\" and wait until the run is finished\nIf this is not true, and you know what you are doing\n press \"Reset\"\nor remove the file\n\".scenario_is_running\"\ninside the folder \"maps\" and try again.",
        #                                  buttons=(QMessageBox.Abort |
        #                                           QMessageBox.Reset),
        #                                  defaultButton=QMessageBox.Abort)
        #     if status != QMessageBox.Reset:
        #         return
        #     else:
        #         if os.path.exists("./.scenario_is_running"):
        #             os.remove("./.scenario_is_running")

        print("\n\nArgument Dictionary:\n", self.arg_dict, "\n\n")

        try:
            if "Choice_Model" in self.arg_dict and self.arg_dict["Choice_Model"] == "True" and (self.arg_dict["server"] == "True" or self.arg_dict["client"] == "True"):
                self.add("Lucia coupled with Choice model")
                self.p = Choice_Run()
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "MPMAS" and self.arg_dict["client"] == "True":
                self.add("Lucia coupled against MPMAS model")
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_MPMAS)
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "MLL" and self.arg_dict["client"] == "True":
                self.add("Lucia coupled against MPMAS and LIVSIM models")
                self.MLL_Coupling = True
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_MPMAS_LIVSIM)
                self.p.set_mpmas_scenario_name(self.mpmas_scenario_name)
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "LivSim" and self.arg_dict["client"] == "True" and self.arg_dict["coupling"] == "True":
                self.add("Lucia coupled against LIVSIM model")
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_LIVSIM)
            else:
                self.p = LuciaRun()  # default is LuciaRun
        except KeyError as e:
            print('Error while instantiating run object: %s' % e)
            self.add(str(e))

        if self.MLL_Coupling:
            self.startMPMAS()
            time.sleep(1)
        
        self.p.finished.connect(self.thread_finished)
        self.p.setTheEnv(**self.arg_dict)
        self.p.update_model.connect(self.add)

        debug = False
        if debug:
            self.p.run()
        else:
            self.p.start()
        return


# CouplingBootstrap was split off from CouplingBootstrapWindow;
# TODO: factor out engine code from CouplingBootstrapWindow and
# instead make use of CouplingBootstrap

class CouplingBootstrapWindow(QMainWindow):
    def __init__(self, parent, mapPath, scenarioName, **keywords):
        super(CouplingBootstrapWindow, self).__init__(parent)
        self.setGeometry(350, 100, 900, 700)
        self.counter = 0
        self.setWindowTitle(str(scenarioName))
                
        self.statusbar = self.statusBar()
        self.statusbar.show()
        self.arg_dict = keywords
        self.arg_dict['map_path'] = mapPath
        self.scenarioPath = mapPath
        self.range = int(keywords["End="])

        self.mpmas_folder_path = keywords["mpmas_folder_path="]
        self.mpmas_run_command = keywords["mpmas_run_command="]
        self.mpmas_scenario_name = CONST_MPMAS_DEFAULT_SCENARIO
 
        # environment variables always take precedence over configured settings
        if "MPMAS_FOLDER_PATH" in os.environ:
            self.mpmas_folder_path = os.environ["MPMAS_FOLDER_PATH"]
        if "MPMAS_RUN_COMMAND" in os.environ:
            self.mpmas_run_command = os.environ["MPMAS_RUN_COMMAND"]

        # check for local mpmas in project directory
        local_mpmas_path = os.path.join(os.path.abspath(os.path.join(self.scenarioPath, '..')), 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path

        # check for local mpmas in scenario directory
        local_mpmas_path = os.path.join(os.path.abspath(os.path.join(self.scenarioPath, '..', '..')), 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path  

        # check for local mpmas in scenario/maps directory
        local_mpmas_path = os.path.join(self.scenarioPath, 'mpmas')
        if os.path.isdir(local_mpmas_path):
            self.mpmas_folder_path = local_mpmas_path

        self.pushButtonRun = QPushButton("Run")
        self.pushButtonRun.released.connect(self.run_lupy)
        self.pushButtonRun.setStyleSheet(
            'QPushButton { background-color: #c4df9b }')

        self.pushButtonCancel = QPushButton("Cancel")
        self.pushButtonCancel.released.connect(self.cancel_lupy)
        self.pushButtonCancel.setStyleSheet(
            'QPushButton { background-color: #f6989d }')

        self.pushButtonOpenScenario = QPushButton("Open current path")
        self.pushButtonOpenScenario.released.connect(self.open_current_path)
        self.pushButtonOpenScenario.setStyleSheet(
            'QPushButton { background-color: #00B2EE }')

        self.pushButtonPause = QPushButton("Pause")
        self.pushButtonPause.setStyleSheet(
            'QPushButton { background-color: #fff79a }')
        self.pushButtonPause.setEnabled(False)
        self.pushButtonPause.released.connect(self.pause_thread)

        self.pause_flag = False
        self.check_pause_button()

        self.listwidget = QListWidget(self)
        self.listwidget.setContextMenuPolicy(Qt.CustomContextMenu)
        
        self.listwidget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        
        self.listwidget.customContextMenuRequested.connect(self.listItemRightClicked)
        
        self.listwidget.setUniformItemSizes(True)   
    
        self.progressBar = QProgressBar(self)
        self.progressBar.setAlignment(Qt.AlignHCenter)

        self.progressBar.setRange(0, int(self.range))

        hLayout1 = QHBoxLayout()
        hLayout1.addWidget(self.pushButtonPause)
        hLayout1.addWidget(self.pushButtonCancel)

        hLayout2 = QHBoxLayout()
        hLayout2.addWidget(self.pushButtonRun)
        hLayout2.addWidget(self.pushButtonOpenScenario)

        my_layout = QVBoxLayout()
              
        self.splitter = QSplitter()
        
        self.splitter.addWidget(self.listwidget)   
        
        my_layout.addWidget(self.splitter)
        
        my_layout.addLayout(hLayout2)

        my_layout.addLayout(hLayout1)
        my_layout.addWidget(self.progressBar)

        self.pushButtonCancel.setEnabled(False)

        config = None
        if "server" in keywords:
            if keywords["server"] == "True":
                config = "Server"
                self.setWindowTitle(str(scenarioName) + ': Server')
                self.listwidget.setStyleSheet(
                    'QWidget { background-color: #c0ded9 }')

        if "client" in keywords:
            if keywords["client"] == "True":
                config = "Client"
                pos = self.pos()
                x = pos.x()
                y = pos.y()
                x += 200
                self.move(x, y)
                self.listwidget.setStyleSheet(
                    'QWidget { background-color: #e3e0cc }')
                self.setWindowTitle(str(scenarioName) + ': Client')

        if config:
            try:
                s = "\t{0}:  Address: {1} - Port: {2}".format(
                    config, keywords["server_address"], keywords["server_port"])
                self.add(s)
                self.add("")
            except (KeyError) as e:
                self.add(str(e))
                self.add("Server/Client unpacking failed.....")

        if not os.path.exists(mapPath):
            self.pushButtonRun.setEnabled(False)
            self.add("Path not exists{0}".format(str(mapPath)))

        else:
            self.add("Current Path:")
            self.add("{0}".format(str(mapPath)))

        widget = QWidget()
        widget.setLayout(my_layout)
        self.setCentralWidget(widget)
        self.add("Press \"Run\" to start LuPy")
        
        # variable initialization
        self.MLL_Coupling = False
        self.mpmas = None
        self.listwidgetMPMAS = None
        return
    
    
    def always_on_top(self):
        if self.windowFlags() & Qt.WindowStaysOnTopHint:
            self.setWindowFlags(self.windowFlags() & (~Qt.WindowStaysOnTopHint))
            self.menu_always_on_top.setChecked(False)
        else:
            self.menu_always_on_top.setChecked(True)
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.show()
        
        
    def listItemRightClicked(self, QPos): 
        self.listMenu= QMenu()
        self.menu_always_on_top = self.listMenu.addAction("Set window to stay always on top")   
        self.menu_always_on_top.triggered.connect(self.always_on_top) 
        self.menu_always_on_top.setCheckable(True)
        if self.windowFlags() & Qt.WindowStaysOnTopHint:
            self.menu_always_on_top.setChecked(True)
        else:
            self.menu_always_on_top.setChecked(False)
             
        self.listMenu.addSeparator()

        str = ""
        if self.MLL_Coupling:
            str = "/MPMAS"  
        self.menu_item_all = self.listMenu.addAction("Write LUCIA/LIVSIM{} output to file".format(str))
        self.menu_item_all.triggered.connect(self.menuItemClickedAll) 
       
        parentPosition = self.listwidget.mapToGlobal(QPoint(0, 0))        
        self.listMenu.move(parentPosition + QPos)
        self.listMenu.show() 

    def menuItemClickedLineApp(self):
        self.saveToFile("\n" + str(self.listwidget.currentItem().text()).lstrip(' '), 'a')

    def menuItemClickedLine(self):
        self.saveToFile(str(self.listwidget.currentItem().text()).lstrip(' '))
        
    def menuItemClickedAll(self):
        currentItemName = []
        for item in range(self.listwidget.count()):
            s = str(self.listwidget.item(item).text())
            currentItemName.append(s.lstrip(' '))
            
        ls = "\n".join(currentItemName)        
        fileName = str(self.saveToFile(ls))
        if fileName.endswith('txt') and self.MLL_Coupling:
            fileName= fileName.replace('.txt', 'MPMAS.txt')
            currentItemName = []
            for item in range(self.listwidgetMPMAS.count()):
                s = str(self.listwidgetMPMAS.item(item).text())
                currentItemName.append(s.lstrip(' '))
            
            ls = "\n".join(currentItemName) 
            with open(fileName, 'w') as file:         
                file.write(ls)


    def saveToFile(self, the_string_list, option='w'):
        
        fileName = ""
        
        if option == 'a':
            fileName = QFileDialog.getSaveFileName(self, "Save", "", "to file (*.txt);;All Files (*)", options=QFileDialog.DontConfirmOverwrite)
        else:
            fileName = QFileDialog.getSaveFileName(self, "Save", "", "to file (*.txt);;All Files (*)")
        
        fileName = fileName[0]
        if fileName == '':
            return
        else:
            with open(fileName, option) as file:         
                file.write(the_string_list)
        return fileName

    def open_current_path(self):
        self.add("open {}".format(os.getcwd()))
        path = os.getcwd()
        open_explorer(path)
        self.add("open done")
        return

    @pyqtSlot()
    def thread_finished(self):
        self.pause_flag = False
        self.check_pause_button()
        self.pushButtonCancel.setEnabled(False)
        self.pushButtonRun.setEnabled(True)
        self.pushButtonPause.setEnabled(False)
        if os.path.exists("./.scenario_is_running"):
            os.remove("./.scenario_is_running")
        return
    
    @pyqtSlot('QString')
    def add(self, text):
        """ Add item to list widget """
        if "step:" in text:
            res = text.split("Timestep:")
            if len(res) > 1:
                timestep = int(res[1])
                self.progressBar.setValue(timestep - 1)
        if text == "End":
            self.progressBar.setValue(self.range)
        if "status_bar:" in text:
            text = text.replace("status_bar:", "")
            self.statusbar.showMessage(text)
        else:
            for line in str(text).split("\n"):
                line = line.rstrip('\0')
                self.listwidget.addItem('{}: {}'.format('{}'.format(self.listwidget.count()).rjust(4), line))
            self.listwidget.scrollToBottom()
        return

    def checkIfModelIsRunning(self):
        if "client" in self.arg_dict:
            if self.arg_dict["client"] == "True":
                return True
        if os.path.exists("./.scenario_is_running"):
            return False
        return True

    def pause_thread(self):
        if self.p:
            self.pause_flag = not self.pause_flag
            self.p.pauseModel(self.pause_flag)
            self.check_pause_button()
        return

    def check_pause_button(self):
        if self.pause_flag:
            self.pushButtonPause.setText("Resume ....")
        else:
            self.pushButtonPause.setText("Pause")
        return

    def cancel_lupy(self):
        if self.p:
            self.add("Please wait .......")
            try:
                self.p.stopModel()
            except AttributeError:
                pass
            self.progressBar.hide()
            self.pushButtonCancel.setEnabled(False)
            self.pushButtonRun.setEnabled(True)
            self.pushButtonPause.setEnabled(False)
            self.pause_flag = False
            self.check_pause_button()
            self.p.finish_coupling()
            self.add("Simulation was cancelled")
            
            if self.mpmas:
                self.mpmas.terminate()
        return


##############################################
# MPMAS Windows
##############################################
    @pyqtSlot('QString')
    def addMPMAS(self, text):
        """ Add item to list widget """
        for line in str(text).split("\n"):
            self.listwidgetMPMAS.addItem('{}: {}'.format('{}'.format(self.listwidgetMPMAS.count()).rjust(4), line))
        self.listwidgetMPMAS.scrollToBottom()
        return
    
    def menuItemClickedAllMPMAS(self):
        currentItemName = []
        for item in range(self.listwidgetMPMAS.count()):
            s = str(self.listwidgetMPMAS.item(item).text())
            currentItemName.append(s.lstrip(' '))
            
        ls = "\n".join(currentItemName)        
        self.saveToFile(ls)
        
    def startMPMAS(self):
        if self.listwidgetMPMAS == None:
            self.listwidgetMPMAS = QListWidget(self)
            self.listwidgetMPMAS.customContextMenuRequested.connect(self.listItemRightClicked)
            self.listwidgetMPMAS.setContextMenuPolicy(Qt.CustomContextMenu)
            self.listwidgetMPMAS.setSelectionMode(QAbstractItemView.ExtendedSelection)
            self.listwidgetMPMAS.setUniformItemSizes(True)
            self.splitter.addWidget(self.listwidgetMPMAS) 
        else:
            self.listwidgetMPMAS.clear()
        
        cwd = os.getcwd()
        if self.mpmas_folder_path == '' or (not os.path.exists(self.mpmas_folder_path)):
            path = QFileDialog.getOpenFileName(None, "Select path containing the mpmas_server_32_liv.bat file",
                                             os.path.splitdrive(cwd)[0]+ '/', "Select  file (*.bat)")
            
            self.mpmas_folder_path = path[0]
            self.mpmas_folder_path = os.path.dirname(str(self.mpmas_folder_path))
            print(self.mpmas_folder_path)

        self.mpmas = EmbeddedMPMAS()
        self.mpmas.mpmas_scenario_name = self.mpmas_scenario_name
        self.mpmas.mpmas_folder_path = self.mpmas_folder_path
        self.mpmas.mpmas_run_command = self.mpmas_run_command
        #self.mpmas.mpmas_run_timesteps = int(self.range) + 1   # MPMAS's -Y needs +1
        self.mpmas.update_mpmas.connect(self.addMPMAS)
        self.mpmas.start()

##############################################
##############################################
    
    def run_lupy(self):
        if not self.checkIfModelIsRunning():
            status = QMessageBox.warning(QWidget(), "Model is currently running", "It seems the model is currently running\nPlease press\n\"Abort\" and wait until the run is finished\nIf this is not true, and you know what you are doing\n press \"Reset\"\nor remove the file\n\".scenario_is_running\"\ninside the folder \"maps\" and try again.",
                                         buttons=(QMessageBox.Abort |
                                                  QMessageBox.Reset),
                                         defaultButton=QMessageBox.Abort)
            if status != QMessageBox.Reset:
                return
            else:
                if os.path.exists("./.scenario_is_running"):
                    os.remove("./.scenario_is_running")

        self.progressBar.setValue(0)
        
        
        self.listwidget.clear()
        self.progressBar.show()

        
        print("\n\nArgument Dictionary:\n", self.arg_dict, "\n\n")

        try:
            if "Choice_Model" in self.arg_dict and self.arg_dict["Choice_Model"] == "True" and (self.arg_dict["server"] == "True" or self.arg_dict["client"] == "True"):
                self.add("Lucia coupled with Choice model")
                self.p = Choice_Run()
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "MPMAS" and self.arg_dict["client"] == "True":
                self.add("Lucia coupled against MPMAS model")
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_MPMAS)
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "MLL" and self.arg_dict["client"] == "True":
                self.add("Lucia coupled against MPMAS and LIVSIM models")
                self.MLL_Coupling = True
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_MPMAS_LIVSIM)
                self.p.set_mpmas_scenario_name(self.mpmas_scenario_name)
            elif "ModelName" in self.arg_dict and self.arg_dict["ModelName"] == "LivSim" and self.arg_dict["client"] == "True" and self.arg_dict["coupling"] == "True":
                self.add("Lucia coupled against LIVSIM model")
                self.p = CoupledRun()
                self.p.set_coupling_type(CoupledRun.COUPLING_LIVSIM)
            else:
                self.p = LuciaRun()  # default is LuciaRun
        except KeyError as e:
            print('Error while instantiating run object: %s' % e)
            self.add(str(e))


        if self.MLL_Coupling:
            self.startMPMAS()
            time.sleep(1)
        
        self.p.finished.connect(self.thread_finished)
        self.p.setTheEnv(**self.arg_dict)
        self.p.update_model.connect(self.add)

        debug = False
        if debug:
            self.p.run()  # ;
        else:
            self.p.start()
        self.pushButtonCancel.setEnabled(True)
        self.pushButtonRun.setEnabled(False)
        self.pushButtonPause.setEnabled(True)
        self.check_pause_button()
        return



def start_gui(parent, mapPath, scenarioName, **keywords):
    try:
        if os.path.exists(mapPath):
            os.chdir(mapPath)
        if not parent:
            app = QApplication(sys.argv)
        w = CouplingBootstrapWindow(parent, mapPath, scenarioName, **keywords)
        w.show()
        if not parent:
            sys.exit(app.exec_())
    except Exception as msg:
        print('Error in start_gui in coupling_window.py:', msg)
    return

# def console_ctrl_handler(dwCtrlType, hook_sigint=thread.interrupt_main):
#     if dwCtrlType == 0: # Ctrl-C event
#         QCoreApplication.exit()
#         sys.exit(1)
#         return 1 # don't chain to the next handler
#     return 0 # chain to the next handler

def start_console(parent, mapPath, scenarioName, args, **keywords):
    try:
        # if os.name == 'nt':
        #     import win32api
        #     win32api.SetConsoleCtrlHandler(console_ctrl_handler, 1)
        
        if os.path.exists(mapPath):
            os.chdir(mapPath)
        if not parent:
            app = QCoreApplication(sys.argv)
        obj = CouplingBootstrap(parent, mapPath, scenarioName, **keywords)
        if args.output:
            obj.set_output_logfile(args.output)
        if args.mpmas_output:
            obj.set_mpmas_output_logfile(args.mpmas_output)
        if args.mpmas_scenario:
            obj.set_mpmas_scenario(args.mpmas_scenario)
        obj.run_lupy()
        if not parent:
            sys.exit(app.exec_())
    except Exception as msg:
        print('Error in start_gui in coupling_window.py:', msg)
    return

def start_mpmas():
    mpmas_path = os.path.join(
        "F:\Savanna friends\Modelling\Plant-Animal-Human coupling Modeller meetings\Technical coupling\mpmas_lucia_livsim_coupling_v8d")
        # "F:\Savanna friends\Modelling\Plant-Animal-Human coupling Modeller meetings\Technical coupling\mpmas_lucia_coupling_v6")

    bat = "run_server_32.cmd"
#     start call abc.bat
    os.chdir(mpmas_path)
    cmd = ["{}\\{}".format(mpmas_path, bat)]
    p = subprocess.Popen(cmd)
    if p.pid > 0:
        print("Process created with PID: ", p.pid)
    time.sleep(1)
    return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('-g', '--gui', help='start coupling GUI window', action='store_true')
    parser.add_argument('-f', '--folder', help='specify scenario folder', required=True)
    parser.add_argument('-s', '--scenario', help='specify scenario name (e.g. Baseline)', required=True)
    parser.add_argument('-o', '--output', help='specify output file for log')
    parser.add_argument('-m', '--mpmas-output', help='specify output file for MPMAS')
    parser.add_argument('-x', '--mpmas-scenario', help='specify MPMAS to use')
    
    args = parser.parse_args()

    if args.output:
        args.output = os.path.abspath(args.output)
    if args.mpmas_output:
        args.mpmas_output = os.path.abspath(args.mpmas_output)
    
    map_path = os.path.join(args.folder, args.scenario, 'maps')
    os.chdir(map_path)
    parameters = get_stand_alone_parameter(map_path)
    
    if args.gui:
        start_gui(None, map_path, args.scenario, standalone=True, **parameters)
    else:
        start_console(None, map_path, args.scenario, standalone=True, args=args, **parameters)

#     mapPath = os.path.join(
# #        r"C:\Users\cm\Desktop\GampelaCalVal_Azote2013 - Copy\Baseline\maps")
#         # r"C:\Users\WANULCAS-5\Desktop\GampelaCalVal_Azote2013 - Copy\Baseline\maps")
#         # r"F:\Savanna friends\Modelling\Case studies\Savanna_CaseStudy_Borana_large_Test\Baseline\maps")
#         r"C:\Users\LUCIA\Desktop\Savanna_CaseStudy_Borana_large_Test\New_Base_BW_CB_160119\maps")
#         # r"C:\Users\cm\Desktop\Savanna_CaseStudy_Borana_large_Nov2018\Test_MPMAS_v5\maps")

if __name__ == "__main__":
    main()
