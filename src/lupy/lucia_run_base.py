# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

import subprocess
import sys
import traceback
import os
import io
import pickle
import time as py_time
import time
import socket
import shutil
import datetime as dt
import numpy as np

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning) 
import imp

from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QPushButton, QListWidget, QProgressBar, QHBoxLayout
from PyQt5.QtCore import QThread, pyqtSignal, QProcess, QDir
from PyQt5.Qt import Qt, QWidget, QMessageBox

from pcraster.framework import MonteCarloFramework, DynamicFramework
from pcraster import (pcr2numpy, numpy2pcr, Scalar, scalar, max, min, ifthenelse, cellarea, report)

from . mpmas_tcp_connection import MpmasTcpConnection

from src.lupy.lucia import LuPy, get_stand_alone_parameter
from src.choice.Choice import Choice

CONST_YEAR = 365

class LuciaRunBase(QThread):
    update_model = pyqtSignal('QString', name='update_model')
    pause_model = pyqtSignal(name='pause_model')
   

    def __init__(self):
        self.pause = False
        QThread.__init__(self)
        self.luciaModel = None 
        return

    def setTheEnv(self, **my_args_LuciaRun):
        self.arg_LuPy = my_args_LuciaRun
        return

    def run(self):
        self.breakConnection = False
        sensitivityRun = False
        lucia_local_import = None
        self.myServer = None
        self.mpmas_client = None
        self.mp_subprocess = None

        self.print_out_callback(str(os.getcwd()))

        try:
            lucia_local_import = imp.load_source('LuPy', os.path.join(self.arg_LuPy['map_path'], 'lucia.py'))
            self.print_out_callback('Using custom lucia.py engine in maps folder')
        except (ImportError, IOError) as e:
            self.print_out_callback('Using normal built-in lucia.py engine')
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.print_out_callback(str(trc).strip('\n'))

#        self.arg_LuPy["Choice_Model"] = "True"
#        self.arg_LuPy["Choice_Model"] = "False"
        areaMap = "area.map"
        if "AreaMap=" in self.arg_LuPy:
            areaMap = self.arg_LuPy["AreaMap="]

        try:
            if "SensitivityRun" in self.arg_LuPy:
                sensitivityRun = self.arg_LuPy["SensitivityRun"]

            if not sensitivityRun:
                if lucia_local_import:
                    self.print_out_callback(str("Running LUCIA as a local version"))
                    self.myModel = lucia_local_import.LuPy(areaMap, self.print_out_callback, self.call_back_current_timestep, **self.arg_LuPy)

                else:
                    self.print_out_callback(str("Running LUCIA as the built-in version"))
                    self.myModel = LuPy(areaMap, self.print_out_callback, self.call_back_current_timestep, **self.arg_LuPy)

                dynModelFw = DynamicFramework(self.myModel, lastTimeStep=int((self.arg_LuPy["End="])), firstTimestep=1)
                mcModel = MonteCarloFramework(dynModelFw, nrSamples=1)
                self.myModel.markAsRunning(True)
                try:
                    mcModel.run()
                except RuntimeError as e:
                    self.finish_coupling()
                    self.print_out_callback(str("Error in LUCIA: {}".format(str(e))))
                    exc_type, exc_value, exc_traceback = sys.exc_info()
                    tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
                    for trc in tb_fmt_obj:
                        self.print_out_callback(str(trc).strip('\n'))
                    self.print_out_callback("Lucia will stop now")

                self.print_out_callback(str("LUCIA has terminated normally"))
                self.finish_coupling()
            else:
                try:
                    if lucia_local_import:
                        self.print_out_callback(str("sensitivityRun Lucia local version"))
                    else:
                        self.print_out_callback(str("sensitivityRun built-in version"))

                    if os.name == 'nt':
                        py_path = r"python.exe"
                        lu_exec = r'lu_arg_parse.exe'
                    elif os.name == 'posix':
                        py_path = r'python3'
                        lu_exec = r'lu_arg_parse'
                    else:
                        raise OSError('Lucia not configured to run on os:', os.name)

                    if getattr(sys, 'frozen', False):
                        parse_path = os.path.join(os.path.dirname(sys.executable), lu_exec)
                    elif __file__:
                        parse_path = os.path.join(os.path.dirname(__file__), r'lu_arg_parse.py')

                    filename = 'test.log'
                    pickle_loc = os.path.join(self.arg_LuPy['map_path'], 'my_args_dict.pkl')
                    with open(pickle_loc, 'wb') as arg_pkl:
                        pickle.dump(self.arg_LuPy, arg_pkl)

                    with io.open(filename, 'w') as writer, io.open(filename, 'r', 1) as reader:

                        py_time.sleep(1.0)

                        # deactivate PCRASTER_NR_WORKER_THREADS for Sensitivity run; as of this writing
                        # having this environment variable set (to anything, even 1) will cause Sensitivity
                        # to freeze; please keep an eye on this in the future to see if the problem fixes itself
                        process_env = os.environ.copy()
                        process_env.pop('PCRASTER_NR_WORKER_THREADS', None)

                        if getattr(sys, 'frozen', False):
                            self.mp_subprocess = subprocess.Popen([parse_path, '-d' + os.path.abspath(pickle_loc)], env=process_env,
                                             stdout=writer)
                        elif __file__:
                            self.mp_subprocess = subprocess.Popen([py_path, parse_path, '-d' + os.path.abspath(pickle_loc)], env=process_env,
                                             stdout=writer)
                        else:
                            raise RuntimeError('Lucia is neither an executable nor a script?')

                        py_time.sleep(1.0)
                        while self.mp_subprocess.poll() is None:
                            for curr_line in reader.readlines():
                                curr_split = curr_line.split(';')
                                if len(curr_split) == 2:
                                    if 'CCC' in curr_split[0]:
                                        self.print_out_callback(curr_split[1])

                            py_time.sleep(1.0)

                        for curr_line in reader.readlines():
                            curr_split = curr_line.split(';')
                            if len(curr_split) == 2:
                                if 'CCC' in curr_split[0]:
                                    self.print_out_callback(curr_split[1])
                except Exception as msg:
                    print('Error in run of LuciaRun:', str(msg))

        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.print_out_callback(str(trc).strip('\n'))
            self.finish_coupling()
            try:
                self.myModel.markAsRunning(False)
            except:
                exc_type, exc_value, exc_traceback = sys.exc_info()
                tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
                for trc in tb_fmt_obj:
                    self.print_out_callback(str(trc).strip('\n'))
                self.finish_coupling()
                pass
        return

    def stopModel(self):
        self.breakConnection = True
        try:
            self.myModel.stopModel()
        except:
            if self.mp_subprocess:
                self.mp_subprocess.terminate()
        finally:
            self.finish_coupling()
        return

    def pauseModel(self, flag):
        try:
            self.myModel.pauseModel(flag)
        except:
            pass
        return

    def call_back_current_timestep(self,
                                   timeStep=None,
                                   nrTimeSteps=None,
                                   SecondCrop=None,
                                   dataExchangeDay=None,
                                   luciaModel=None,
                                   choiceModel=None):
        print("TIMESTEP: {0} -- {1}".format(timeStep, nrTimeSteps))
        # print("TIMESTEP: {0} -- {1}  dataExchangeDay {2}".format(timeStep, nrTimeSteps, dataExchangeDay))
        if timeStep == 1:
            if luciaModel != None:
                self.luciaModel = luciaModel
            self.init_coupling(nrTimeSteps, SecondCrop, waitForMap=True)
        self.dynamic_coupling(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay)
        return

    def print_out_callback(self, what):
        self.update_model.emit(str(what))
        return

#########################  COUPLING STUFF START ##########################################################
    def init_coupling_period(self, timeStepCount):
        self.myServer = None
        self.mpmas_client = None
        self.gdalHeader = None
        self.coupling_period = []
        if "coupling_period" in self.arg_LuPy:
            if self.arg_LuPy["coupling_period" ] == "yearly":
                self.coupling_period = [x for x in range(timeStepCount) if x % CONST_YEAR == 0]
            if self.arg_LuPy["coupling_period" ] == "daily":
                self.coupling_period = [(1 + x) for x in range(timeStepCount)]
            if self.arg_LuPy["coupling_period" ] == "2daily":
                self.coupling_period = [x for x in range(timeStepCount) if x % 2 == 0]
            if self.arg_LuPy["coupling_period" ] == "manual":
                try:
                    coupling_sequence = int(self.arg_LuPy["coupling_sequence"])
                    if coupling_sequence == CONST_YEAR:
                        self.coupling_period = [(CONST_YEAR + x) for x in range(timeStepCount) if x % CONST_YEAR == 0]
                    else:
                        self.coupling_period = [x for x in range(timeStepCount) if x % CONST_YEAR == coupling_sequence]
                except (ValueError):
                    self.print_out_callback("coupling sequence error {}".format(self.arg_LuPy["coupling_sequence"]))
        self.print_out_callback("exchange dates {}".format(str(self.coupling_period).strip('[]')))
        return


    def init_coupling(self, timeStepCount, SecondCrop, waitForMap=True):
        address = 'localhost'
        port = 50505

        if "server_address" in self.arg_LuPy:
            address = self.arg_LuPy["server_address"]
        if "server_port" in self.arg_LuPy:
            port = int(self.arg_LuPy["server_port"])

        self.init_coupling_period(timeStepCount)
        try:
            if "coupling" in self.arg_LuPy:
                if "server" in self.arg_LuPy:
                    if self.arg_LuPy["server"] == "True":
                        self.myServer = MpmasTcpConnection  (address, port, 1, self.print_out_callback);
                        self.print_out_callback("I'm a Server !")
                        self.print_out_callback("Server is waiting for a client to connect ...")
                        self.myServer.waitForConnection()
                        self.myServer.expectMessage("HELLO");
                        self.myServer.sendMessage("EXPECTING_SCENARIO")

                        self.myServer.waitForMessage()
                        self.myServer.sendMessage("SCENARIO_OK")
                        self.myServer.expectMessage("EXPECTING_PERIODS")
                        years = int(self.arg_LuPy["End="]) / CONST_YEAR
                        self.myServer.sendMessage("{}".format(years))
                        self.myServer.expectMessage("PERIODS_OK")
                        self.myServer.expectMessage("EXPECTING_NUMBER_YIELD_MAPS")
                        # if secondCrop is off it is 0 else 1
                        self.myServer.sendMessage("{}".format(1 + SecondCrop))
                        self.myServer.expectMessage("NUMBER_YIELD_MAPS_OK")
                        self.myServer.expectMessage("STARTED");
                        self.print_out_callback("Server is fine and ready to start !")
                        time.sleep(1)

            if "client" in self.arg_LuPy:
                if self.arg_LuPy["client"] == "True":
                    startTime = time.time()
                    self.print_out_callback("I'm a client and try to connect now...")
                    count = 1
                    while ((time.time() - startTime) < 5 * 60) and (not self.breakConnection):
                        count = 2
                        try:
                            self.mpmas_client = MpmasTcpConnection  (address, port, 0, self.print_out_callback)
                            break
                        except socket.error as e:
                            if e.errno == socket.errno.WSAECONNREFUSED:
                                self.print_out_callback("No server found... Next try... in {0} seconds...".format(count))
                            else:
                                self.print_out_callback("ERROR Nr. {0}. Next try... in {1} seconds...".format(e.errno, count))
                            time.sleep(count)
                        except NameError:
                            raise NameError

                    if not self.mpmas_client:
                        self.print_out_callback("No server found... Stop now")
                    else:
                        scenario_name = "boranaST_test"
                        self.mpmas_client.sendMessage("HELLO");
                        self.mpmas_client.expectMessage("EXPECTING_SCENARIO")
                        self.mpmas_client.sendMessage(scenario_name);
                        self.mpmas_client.expectMessage("SCENARIO_OK")
                        self.mpmas_client.sendMessage("EXPECTING_PERIODS")
                        periods = self.mpmas_client.waitForMessage()
                        self.print_out_callback("Lucia should run {} times".format(periods.replace('\x00', "")))
                        self.mpmas_client.sendMessage("PERIODS_OK")
                        time.sleep(1)
                        self.yieldMaps = 1
                        if SecondCrop == 1:
                            self.yieldMaps = 2
                        self.mpmas_client.sendMessage("EXPECTING_NUMBER_YIELD_MAPS")
                        numYieldsFromServer = self.mpmas_client.waitForMessage()
                        numYieldsFromServer = str(numYieldsFromServer).replace('\x00', '')
                        print(numYieldsFromServer)
                        self.print_out_callback("Server expects {} maps per exchange I send {}".format(numYieldsFromServer, self.yieldMaps))
                        if (int(numYieldsFromServer) == self.yieldMaps):
                            self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_OK")
                        else:
                            self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_NOT_OK")
                            raise NameError("Yield map expected from server {}: from client {}. Must be equal".format(numYieldsFromServer, self.yieldMaps))

                        self.mpmas_client.sendMessage("STARTED\0");
                        if waitForMap:
                            self.print_out_callback(" client wait for map...")
                            inMap_file = self.mpmas_client.receiveAsciiMap()
                            ascii_map_name = "receivedMap_Client{0}.txt".format(1)
                            self.print_out_callback(" client map received")
                            with open(ascii_map_name, 'w') as inMap:
                                inMap.write(inMap_file)

                            self.convert_ascii_to_map(os.getcwd(), ascii_map_name)

        except socket.error as e:
            self.print_out_callback("Socket error occurred\n{0}".format(e))
            self.stopModel()
        except NameError as e:
            self.print_out_callback("Name error occurred \n{0}".format(e))
            self.stopModel()
        return

    def finish_coupling(self):
        if self.mpmas_client:
            self.print_out_callback("{0}, {1}".format('finish_coupling: ', "shutdown server" if (self.myServer) else "close client connection"))
            self.mpmas_client.closeConnection()
        if self.myServer:
            self.print_out_callback("{0}, {1}".format('finish_coupling: ', "shutdown server" if (self.myServer) else "close client connection"))
            self.myServer.shutDownServer()
        return

    def getChoiceMapName(self):
        area_map = ""
        if "AreaMap=" in self.arg_LuPy:
            area_map = self.arg_LuPy["AreaMap="]
        return area_map

    def get_mpmas_client_map_name(self, timeStep, map_report_name):
        theMap = ""
        if len(map_report_name) <= 8:
            length_name = len(map_report_name)
            length_value = len(str(timeStep))
            fill_length = 11 - length_name - length_value
            name_start = "{}".format(map_report_name).ljust(fill_length, "0")
            name_end = "{}".format(timeStep).rjust(11 - len(name_start), "0")
            name = "{}{}".format(name_start, name_end)
            appendix_first = name[:-3]
            appendix_last = name[-3:]
            theMap = "{}.{}".format(appendix_first, appendix_last)
        else:
            self.print_out_callback("map file name: is to long must be lt 8 {}".format(map_report_name))
        return theMap

    def get_pcraster_folder_path(self):
        if "PCRASTER_FOLDER_PATH" in os.environ:
            return os.environ["PCRASTER_FOLDER_PATH"]
        else:
            return self.arg_LuPy["pcraster_folder_path="]

    def convert_ascii_to_map(self, path, map_file_ascii):
        self.print_out_callback("convert_ascii_to_map {}".format(map_file_ascii))
        map_path = os.path.join(path, map_file_ascii)
        map_file = map_file_ascii.replace("txt", "map")
        if not map_file.endswith("map"):
            map_file += "map"
            
        if os.name == 'nt':
            exe_suffix = '.exe'
        else:
            exe_suffix = ''

        pcraster_folder_path = self.get_pcraster_folder_path()

        area_map = "area.map"
        if "AreaMap=" in self.arg_LuPy:
            area_map = self.arg_LuPy["AreaMap="]
        if os.path.exists(map_path):
            try:
                tmp_current_path = os.getcwd()
                command = os.path.join(pcraster_folder_path, "bin", "asc2map" + exe_suffix)
                os.chdir(path)
                command_pcrcalc = os.path.join(pcraster_folder_path, "bin", "pcrcalc" + exe_suffix)
                cmd_pcrcalc = [command_pcrcalc, "area_nom.map", "=", "nominal({})".format(area_map)]
                
                for path in self.execute(cmd_pcrcalc):
                    self.print_out_callback(path)            
                
                cmd = [command, "--large",  "-a", "-m", "-1", "--clone", "area_nom.map", map_file_ascii, map_file]
                self.print_out_callback("convert_ascii_to_map command:  {}".format(cmd))
                for path in self.execute(cmd):
                    self.print_out_callback(path)   
                #self.print_out_callback("convert please wait ...")
                #time.sleep(2)
            except IOError as e:
                self.print_out_callback("IOError  {}".format(str(e)))
            finally:
                os.chdir(tmp_current_path)

    def convert_map_to_ascii(self, path, map_file):
        self.print_out_callback("convert_map_to_ascii {}".format(map_file))
        map_file_ascii = map_file + ".txt"
        self.print_out_callback("src path is: {}".format(os.path.join(path, map_file)))
        self.print_out_callback("dst path is: {}".format(os.path.join(path, map_file_ascii)))
        map_path = os.path.join(path , map_file)

        if os.name == 'nt':
            exe_suffix = '.exe'
        else:
            exe_suffix = ''

        pcraster_folder_path = self.get_pcraster_folder_path()

        if os.path.exists(map_path):
            try:
                tmp_current_path = os.getcwd()
                command = os.path.join(pcraster_folder_path, "bin", "map2asc" + exe_suffix)
                os.chdir(path)
                cmd = [command, "-a", "-m", "-1", "-s", " ", map_file, map_file_ascii]
                self.print_out_callback("convert_map_to_ascii command:  {}".format(cmd))
                for path in self.execute(cmd):
                    self.print_out_callback(path)  
#                 self.addNullByteToASCIIMap(map_file_ascii)
#                 self.convertNANtoASCII(map_file_ascii)
#                 self.addGDALHeader(map_file_ascii)
            except IOError as e:
                self.print_out_callback("IOError  {}".format(str(e)))
            finally:
                os.chdir(tmp_current_path)
        else:
            self.print_out_callback("convert_map_to_ascii: map path not found {}".format(map_path))
            map_file_ascii = ""

        return map_file_ascii

    def execute(self, cmd):
        self.print_out_callback("Run command: " + str(cmd))
        popen = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.print_out_callback(60*'+')
        for stdout_line in iter(popen.stdout.readline, ""):
            yield stdout_line 
        popen.stdout.close()
        return_code = popen.wait()
                
        if return_code:
            self.print_out_callback("An error in a subprocess call has occurred;")
            self.print_out_callback("continuing...")
            #raise subprocess.CalledProcessError(return_code, cmd)

    def dynamic_coupling(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
        if len(self.coupling_period) == 0:
            if timeStep == 1:
                self.print_out_callback("not coupled")
            return
            
        self.print_out_callback("dynamic coupling {}: {}".format(timeStep, self.coupling_period))
        try:
            if timeStep in self.coupling_period:
                self.print_out_callback("dynamic coupling")
                if self.myServer:
                    self.print_out_callback("Dynamic Server called ??????")

                if self.mpmas_client:
                    if SecondCrop == 1:
                        maps_list = ['firYMAS', 'secYMAS']
                    if SecondCrop == 0:
                        maps_list = ['YldC']

                    for map_name in maps_list:
                        map_file = self.get_mpmas_client_map_name(dataExchangeDay, map_name)
                        path = os.path.join(os.getcwd(), "1")
                        theMap = self.convert_map_to_ascii(path, map_file)
                        self.mpmas_client.sendAsciiMap(os.path.join(path, theMap))

                    if timeStep < nrTimeSteps:
                        time.sleep(1)
                        self.mpmas_client.sendMessage("STARTED");
                        self.print_out_callback(" client wait for map")
                        inMap_file = self.mpmas_client.receiveAsciiMap()
                        ascii_map_name = "mpmas_LU{0}.txt".format(timeStep)
                        with open(ascii_map_name, 'w') as inMap:
                            inMap.write(inMap_file)

                        self.convert_ascii_to_map(os.getcwd(), ascii_map_name)

            else:
                pass  # this model should run another timestep

        except (socket.error) as e:
            self.print_out_callback("{}".format(e))
            self.stopModel()
        return
    




#     def convertNANtoASCII(self, fileName):
#         new_lines = []
#         try:
#             with open(fileName, 'r') as map:
#                 for line in map.readlines():
#                     new_lines.append(line.replace("1e31", "-1"))

#             with open(fileName, 'w') as map:
#                 for line in new_lines:
#                     map.write(line)
#                 map.write('\x00')

# #             self.print_out_callback("Replaced NAN in ASCII file {}".format(fileName))
#         except IOError as e:
#             self.print_out_callback("Error replace NAN in ASCII file {}".format(e))
#         return


#     def addNullByteToASCIIMap(self, fileName):
#         new_lines = []
#         try:
#             with open(fileName, 'r') as map:
#                 for line in map.readlines():
#                     new_lines.append("{}{}".format(' '.join(line.split()), "\n"))

#             with open(fileName, 'w') as map:
#                 for line in new_lines:
#                     map.write(line)
# #                 map.write('\x00')

# #             self.print_out_callback("Added NULL BYTE ASCII file {}".format(fileName))
#         except IOError as e:
#             self.print_out_callback("addNullByteToASCIIMap {}".format(e))
#         return
