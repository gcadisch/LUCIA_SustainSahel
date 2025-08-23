import subprocess
import sys
import traceback
import os
import imp
import io
import pickle
import time as py_time
import time
import socket
import shutil

from PyQt4.QtGui import QApplication, QMainWindow, QVBoxLayout, QPushButton, \
                        QListWidget, QProgressBar, QHBoxLayout
from PyQt4.QtCore import SIGNAL, QThread, pyqtSignal, QProcess, QDir
from PyQt4.Qt import Qt, QWidget, QMessageBox
from src.core.QtPolyfills import QString, QStringList

from pcraster.framework import (MonteCarloFramework, 
                                DynamicFramework,
                                EnsKalmanFilterFramework)

try:
   from src.lupy.LuciaMasterIC_EnKF import LuPy, get_stand_alone_parameter
except ImportError:
   from LuciaMasterIC_EnKF import LuPy, get_stand_alone_parameter

from mpmas_tcp_connection import MpmasTcpConnection
# from src.lupy.LuciaMasterIC_EnKF import LuPy, get_stand_alone_parameter
# from src.lupy.LuciaMaster import LuPy, get_stand_alone_parameter
try:
    from src.choice.Choice import Choice
except ImportError:
    pass

CONST_YEAR = 365

#    THIS CLASS IS NOT USED ANYMORE !!!!!!
#    ALL RUNS are sorted out into     
#    BaseClassLuPyRun.py
#    LIVSIMCpiling.py
#    MPMASCoupling.py
#    ChoiceCoupling
#

class LuPy_Run(QThread):
    update_model = pyqtSignal(QString, name='update_model')
    pause_model = pyqtSignal(name='pause_model')

    def __init__(self):
#         raise NotImplementedError('This class is not used anymore !!!! Do not try to use it !!!')
        
        self.pause = False
        QThread.__init__(self)
        return

    def setTheEnv(self, **my_args_LuPy_Run):
        self.arg_LuPy = my_args_LuPy_Run
        return

    def run(self):
        self.breakConnection = False
        sensitivityRun = False
        lucia_local_import = None
        self.myServer = None
        self.mpmas_client = None
        self.mp_subprocess = None

        self.call_me_back(str(os.getcwd()))

        try:
            lucia_local_import = imp.load_source('LuPy', os.path.join(self.arg_LuPy['map_path'], 'LuciaMasterIC.py'))
            self.call_me_back(str("run dev-version of lupy=============================="))
        except (ImportError, IOError) as e:
            self.call_me_back(str(e))
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.call_me_back(str(trc).strip('\n'))

#        self.arg_LuPy["Choice_Model"] = "True"
#        self.arg_LuPy["Choice_Model"] = "False"
        areaMap = "area.map"
        if self.arg_LuPy.has_key("AreaMap="):
            areaMap = self.arg_LuPy["AreaMap="]

        choice_import = None
        the_timestep_callback = self.call_back_current_timestep
        
        if False:
#         if self.arg_LuPy.has_key("Choice_Model"):
            if self.arg_LuPy["Choice_Model"] == "True":
                the_timestep_callback = self.call_back_current_timestep_choice
                if self.arg_LuPy.has_key("client"):
                    if self.arg_LuPy["client"] == "True":
                        try:
                            choice_import = None
                            try:
                                choice_import = imp.load_source('Choice', os.path.join(self.arg_LuPy['map_path'], 'Choice.py'))
                                self.call_me_back(str("Choice Model init dev version in current maps folder"))
                            except (ImportError, IOError):
                                pass
                            if choice_import == None:
                                os.getcwd()
                                a_path = __file__
                                a_path = os.path.dirname(a_path)
                                a_path = os.path.join(a_path, '../choice', 'Choice.py')
                                if os.path.exists(a_path):
                                    choice_import = imp.load_source('Choice', a_path)
                                    self.call_me_back(str("Choice Model init build in version"))
                                    self.myChoiceModel = choice_import.Choice(areaMap, self.call_me_back, the_timestep_callback, **self.arg_LuPy)
                                else:
                                    self.myChoiceModel = Choice(areaMap, self.call_me_back, the_timestep_callback, **self.arg_LuPy)
                                    if self.myChoiceModel == None:
                                        self.call_me_back(str("Choice Model not found at all ..."))
                                        return

#                             self.myChoiceModel = choice_import.Choice(areaMap, self.call_me_back, the_timestep_callback, **self.arg_LuPy)
                            the_last_timeStep = (int(self.arg_LuPy["End="]) / CONST_YEAR)
                            if the_last_timeStep <= 0:
                                the_last_timeStep = 1
                            dynModelFwChoice = DynamicFramework(self.myChoiceModel, lastTimeStep=the_last_timeStep, firstTimestep=1)
                            self.mcModelChoice = MonteCarloFramework(dynModelFwChoice, nrSamples=1)
                            self.call_me_back(str("run Choice Model"))
                            self.mcModelChoice.run()

                        except Exception as msg:
                            self.call_me_back(str("run Choice Model Failed...."))
                            self.call_me_back(str("{}".format(str(msg))))
                            exc_type, exc_value, exc_traceback = sys.exc_info()
                            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
                            for trc in tb_fmt_obj:
                                self.call_me_back(str(trc).strip('\n'))
                            self.finish_coupling()
#
                        return

        try:
            if self.arg_LuPy.has_key("SensitivityRun"):
                sensitivityRun = self.arg_LuPy["SensitivityRun"]

            if not sensitivityRun:
                if lucia_local_import:
                    self.call_me_back(str("Lucia runs as a local version"))
                    self.myModel = lucia_local_import.LuPy(areaMap, self.call_me_back, the_timestep_callback, **self.arg_LuPy)

                else:
                    self.call_me_back(str("Lucia runs as the built-in version"))
                    self.myModel = LuPy(areaMap, self.call_me_back, the_timestep_callback, **self.arg_LuPy)

                dynModelFw = DynamicFramework(self.myModel, lastTimeStep=int((self.arg_LuPy["End="])), firstTimestep=1)
                mcModel = MonteCarloFramework(dynModelFw, nrSamples=2)
                ekfModel = EnsKalmanFilterFramework(mcModel)
                ekfModel.setFilterTimesteps([50, 70, 99])  # set farther steps
                
                self.call_me_back(str("Here at MC"))
                self.myModel.markAsRunning(True)
#                 import pdb
#                 pdb.set_trace()
                try:
#                     mcModel.run()
                    ekfModel.run()
                except RuntimeError as e:
                    self.finish_coupling()
                    self.call_me_back(str("Error in LUCIA: {}".format(str(e))))
                    self.call_me_back("Lucia will stop now")

                self.call_me_back(str("run LUCIA Model THE END !!!!!!!!!!!!!"))
            else:
                try:
                    if lucia_local_import:
                        self.call_me_back(str("sensitivityRun Lucia local version"))
                    else:
                        self.call_me_back(str("sensitivityRun built-in version"))

                    if os.name == 'nt':
                        py_path = r"python.exe"
                        lu_exec = r'lu_arg_parse.exe'
                    elif os.name == 'posix':
                        py_path = r'python'
                        lu_exec = r'lu_arg_parse'
                    else:
                        raise OSError('Lucia not configured to run on os:', os.name)

                    if getattr(sys, 'frozen', False):
                        parse_path = os.path.join(os.path.dirname(sys.executable), lu_exec)
                    elif __file__:
                        parse_path = os.path.join(os.path.dirname(__file__), r'lu_arg_parse.py')

                    filename = 'test.log'
                    pickle_loc = os.path.join(self.arg_LuPy['map_path'], 'my_args_dict.pkl')
                    with open(pickle_loc, 'w') as arg_pkl:
                        pickle.dump(self.arg_LuPy, arg_pkl)

                    with io.open(filename, 'wb') as writer, io.open(filename, 'rb', 1) as reader:
                        if getattr(sys, 'frozen', False):
                            self.mp_subprocess = subprocess.Popen([parse_path, '-d' + os.path.abspath(pickle_loc)],
                                             stdout=writer)
                        elif __file__:
                            self.mp_subprocess = subprocess.Popen([py_path, parse_path, '-d' + os.path.abspath(pickle_loc)],
                                             stdout=writer)
                        else:
                            raise RuntimeError('Lucia is neither an executable nor a script?')

                        while self.mp_subprocess.poll() is None:
                            for curr_line in reader.readlines():
                                curr_split = curr_line.split(';')
                                if len(curr_split) == 2:
                                    if 'CCC' in curr_split[0]:
                                        self.call_me_back(curr_split[1])

                            py_time.sleep(1.0)

                        for curr_line in reader.readlines():
                            curr_split = curr_line.split(';')
                            if len(curr_split) == 2:
                                if 'CCC' in curr_split[0]:
                                    self.call_me_back(curr_split[1])
                except Exception as msg:
                    print 'Error in run of LuPy_Run:', str(msg)

#                 self.call_me_back(str(i))

        except:
#                 self.call_me_back(str(i))
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.call_me_back(str(trc).strip('\n'))
            self.finish_coupling()
            try:
                self.myModel.markAsRunning(False)
            except:
                exc_type, exc_value, exc_traceback = sys.exc_info()
                tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
                for trc in tb_fmt_obj:
                    self.call_me_back(str(trc).strip('\n'))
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

    def call_back_current_timestep_choice(self,
                                          timeStep=None,
                                          nrTimeSteps=None,
                                          SecondCrop=None,
                                          dataExchangeDay=None,
                                          luciaModel=None,
                                          choiceModel=None):
        self.call_me_back("call_back_current_timestep_choice lucia {}  choice {}".format(luciaModel, choiceModel))

        if luciaModel != None:
            if timeStep == 1:
                self.init_choice_coupling_server(nrTimeSteps, SecondCrop)



        if choiceModel != None:
            if timeStep == 0:
                self.init_choice_coupling_client(nrTimeSteps, SecondCrop)
                try:
                    self.mpmas_client.fakeReceiveASCIIMap()
                except (socket.error, AttributeError) as e:
                    self.call_me_back("{}".format(e))
                    self.stopModel()
                return

        self.dynamic_coupling_choice(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay=0)
        return

    def dynamic_coupling_choice(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
        self.call_me_back("CHOICE CHOICE dynamic coupling {}: {}".format(timeStep, self.coupling_period))
        sleepTimeValue = 3
        try:
            if self.myServer:
                if timeStep in self.coupling_period:
                    self.call_me_back("dynamic coupling SERVER")
                    time.sleep(sleepTimeValue)
                    self.call_me_back("server will send map")
                    self.myServer.fakeSendASCIIMap()
                    self.call_me_back("send map FINISHED")
                    self.call_me_back("server wait for map")
                    self.myServer.fakeReceiveASCIIMap()
                    self.call_me_back("server map received")
                    if self.coupling_period[-1] == timeStep:
                        self.call_me_back("server will send last fake map")
                        self.myServer.fakeSendASCIIMap()
                        self.call_me_back("send map FINISHED")
                    time.sleep(sleepTimeValue)


            if self.mpmas_client:
                if timeStep in self.coupling_period:
                    time.sleep(sleepTimeValue)
                    self.call_me_back("dynamic coupling CLIENT")
                    self.call_me_back("client will send maps")
                    self.mpmas_client.fakeSendASCIIMap()
                    self.call_me_back("client maps SEND")
                    self.call_me_back("client wait for map")
                    self.mpmas_client.fakeReceiveASCIIMap()
                    self.call_me_back("client map received")
                    time.sleep(sleepTimeValue)

#                     self.call_me_back("dynamic coupling CLIENT")
#                     self.call_me_back( "client wait for map")
#                     inMap_file = self.mpmas_client.fakeReceiveASCIIMap()
#                     self.call_me_back( "client map received")
            else:
                pass  # Ok dieses Model soll einen weiteren Zeitschritt laufen

        except (socket.error) as e:
            self.call_me_back("{}".format(e))
            self.stopModel()
#             self.coupling_period = []
#             self.emit(SIGNAL("pause_model()"))
        return

#     def call_back_current_timestep(self, timeStep,      nrTimeSteps,        SecondCrop,      dataExchangeDay,       model):
    def call_back_current_timestep(self,
                                   timeStep=None,
                                   nrTimeSteps=None,
                                   SecondCrop=None,
                                   dataExchangeDay=None,
                                   luciaModel=None,
                                   choiceModel=None):
        print "JAJAJA TIMESTEP: {0} -- {1}  dataExchangeDay {2}".format(timeStep,
                                nrTimeSteps,
                                dataExchangeDay)
        if timeStep == 1:
            self.init_coupling(nrTimeSteps, SecondCrop, waitForMap=True)
        self.dynamic_coupling(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay)
        return

    def call_me_back(self, what):
        self.emit(SIGNAL("update_model(QString)"), QString(what))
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
                    coupling_sequenz = int(self.arg_LuPy["coupling_sequenz"])
                    if coupling_sequenz == CONST_YEAR:
                        self.coupling_period = [(CONST_YEAR + x) for x in range(timeStepCount) if x % CONST_YEAR == 0]
                    else:
                        self.coupling_period = [x for x in range(timeStepCount) if x % CONST_YEAR == coupling_sequenz]
                except (ValueError):
                    self.call_me_back("coupling sequenz error {}".format(self.arg_LuPy["coupling_sequenz"]))
        self.call_me_back("exchange dates {}".format(str(self.coupling_period).strip('[]')))
        return

    def init_choice_coupling_server(self, timeStepCount, SecondCrop):
        self.call_me_back("init_choice_coupling_server")
        self.init_coupling(timeStepCount, SecondCrop)
        return

    def init_choice_coupling_client(self, timeStepCount, SecondCrop):
        self.call_me_back("init_choice_coupling_client START")
        self.init_coupling(timeStepCount, SecondCrop, waitForMap=False)
        self.call_me_back("init_choice_coupling_client END")
        return

    def init_coupling(self, timeStepCount, SecondCrop, waitForMap=True):
        address = 'localhost'
        port = 50505

        if self.arg_LuPy.has_key("server_adress"):
            address = self.arg_LuPy["server_adress"]
        if self.arg_LuPy.has_key("server_port"):
            port = int(self.arg_LuPy["server_port"])

        self.init_coupling_period(timeStepCount)
        try:
            if "coupling" in self.arg_LuPy:
                if self.arg_LuPy.has_key("server"):
                    if self.arg_LuPy["server"] == "True":
                        self.myServer = MpmasTcpConnection  (address, port, 1, self.call_me_back);
                        self.call_me_back("I'm a Server !")
                        self.call_me_back("Server is waiting for a client to connect ...")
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
                        self.call_me_back("Server is fine and ready to start !")
                        time.sleep(1)

            if self.arg_LuPy.has_key("client"):
                if self.arg_LuPy["client"] == "True":
                    startTime = time.time()
                    self.call_me_back("I'm a client and try to connect now...")
                    count = 1
                    while ((time.time() - startTime) < 5 * 60) and (not self.breakConnection):
                        count = 2
                        try:
                            self.mpmas_client = MpmasTcpConnection  (address, port, 0, self.call_me_back)
                            break
                        except socket.error as e:
                            if e.errno == socket.errno.WSAECONNREFUSED:
                                self.call_me_back("No server found... Next try... in {0} seconds...".format(count))
                            else:
                                self.call_me_back("ERROR Nr. {0}. Next try... in {1} seconds...".format(e.errno, count))
                            time.sleep(count)
                        except NameError:
                            raise NameError

                    if not self.mpmas_client:
                        self.call_me_back("No server found... Stop now")
                    else:
                        szenarioName = "coupl_"
                        self.mpmas_client.sendMessage("HELLO");
                        self.mpmas_client.expectMessage("EXPECTING_SCENARIO")
                        self.mpmas_client.sendMessage(szenarioName);
                        self.mpmas_client.expectMessage("SCENARIO_OK")
                        self.mpmas_client.sendMessage("EXPECTING_PERIODS")
                        periods = self.mpmas_client.waitForMessage()
                        self.call_me_back("Lucia should run {} times".format(periods.replace('\x00', "")))
                        self.mpmas_client.sendMessage("PERIODS_OK")
                        time.sleep(1)
                        self.yieldMaps = 1
                        if SecondCrop == 1:
                            self.yieldMaps = 2
                        self.mpmas_client.sendMessage("EXPECTING_NUMBER_YIELD_MAPS")
                        numYieldsFromServer = self.mpmas_client.waitForMessage()
                        numYieldsFromServer = str(numYieldsFromServer).replace('\x00', '')
                        print numYieldsFromServer
                        self.call_me_back("Server expects {} maps per exchange I send {}".format(numYieldsFromServer, self.yieldMaps))
                        if (int(numYieldsFromServer) == self.yieldMaps):
                            self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_OK")
                        else:
                            self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_NOT_OK")
                            raise NameError("Yield map expected from server {}: from client {} should be the queal".format(numYieldsFromServer, self.yieldMaps))

                        self.mpmas_client.sendMessage("STARTED");
                        if waitForMap:
                            self.call_me_back(" client wait for map")
                            inMap_file = self.mpmas_client.receiveAsciiMap()
                            ascii_map_name = "recivedMap_Client{0}.txt".format(1)
                            with open(ascii_map_name, 'w') as inMap:
                                inMap.write(inMap_file)

                            self.setGDALHeaderFromMap(ascii_map_name)
                            self.convert_ascii_to_map(os.getcwd(), ascii_map_name)

        except socket.error as e:
            self.call_me_back("Socket error occurred\n{0}".format(e))
            self.stopModel()
        except NameError as e:
            self.call_me_back("Name error occurred \n{0}".format(e))
            self.stopModel()
        return

    def finish_coupling(self):
        if self.mpmas_client:
            self.call_me_back("{0}, {1}".format('finish_coupling: ', "shutdown server" if (self.myServer) else "close client connection"))
            self.mpmas_client.closeConnection()
        if self.myServer:
            self.call_me_back("{0}, {1}".format('finish_coupling: ', "shutdown server" if (self.myServer) else "close client connection"))
            self.myServer.shutDownServer()
        return

    def getChoiceMapName(self):
        area_map = ""
        if self.arg_LuPy.has_key("AreaMap="):
            area_map = self.arg_LuPy["AreaMap="]
        return area_map

    def get_mpmas_client_map_name(self, timeStep, map_report_name):
#         self.call_me_back( "generate map file name")
        theMap = ""
        if len(map_report_name) <= 8:
            lenght_name = len(map_report_name)
            lenght_value = len(str(timeStep))
            fill_lenght = 11 - lenght_name - lenght_value
            name_start = "{}".format(map_report_name).ljust(fill_lenght, "0")
            name_end = "{}".format(timeStep).rjust(11 - len(name_start), "0")
            name = "{}{}".format(name_start, name_end)
            appendix_first = name[:-3]
            appendix_last = name[-3:]
            theMap = "{}.{}".format(appendix_first, appendix_last)
        else:
            self.call_me_back("map file name: is to long must be lt 8 {}".format(map_report_name))
        return theMap

    def convert_ascii_to_map(self, path, map_file_ascii):
        self.call_me_back("convertASCII2Map {}".format(map_file_ascii))
        map_path = os.path.join(path , map_file_ascii)
        map_file = map_file_ascii.replace("txt", "map")
        if not map_file.endswith("map"):
            map_file += "map"
        area_map = "area.map"
        if self.arg_LuPy.has_key("AreaMap="):
            area_map = self.arg_LuPy["AreaMap="]
        if os.path.exists(map_path):
            try:
                tmp_current_path = os.getcwd()
                command = os.path.join(self.arg_LuPy["PCRasterPath="], "asc2map.exe")
                os.chdir(path)
                command_pcrcalc = os.path.join(self.arg_LuPy["PCRasterPath="], "pcrcalc.exe")
                cmd_pcrcalc = [command_pcrcalc, "area_nom.map", "=", "nominal({})".format(area_map)]
                subprocess.Popen(cmd_pcrcalc).wait()
#                time.sleep(2)
                cmd = [command, "-a", "-m", "-1", "--clone", "area_nom.map", map_file_ascii, map_file]
                self.call_me_back("convertASCII2Map  CMD:  {}".format(cmd))
                subprocess.Popen(cmd).wait()
#                 path = os.path.join(path , map_file_ascii)
#                 self.call_me_back("current working dir {}".format(os.getcwd()))
                self.call_me_back("convert please wait ...")
                time.sleep(2)
            except IOError as e:
                self.call_me_back("IOError  {}".format(str(e)))
            finally:
                os.chdir(tmp_current_path)
        return

    def convert_map_to_ascii(self, path, map_file):
        map_file_ascii = map_file + ".txt"
        self.call_me_back("src path is: {}".format(os.path.join(path , map_file)))
        self.call_me_back("dst path is: {}".format(os.path.join(path , map_file_ascii)))
        map_path = os.path.join(path , map_file)
        if os.path.exists(map_path):
            try:
#                 self.call_me_back("path exists")
                tmp_current_path = os.getcwd()
                command = os.path.join(self.arg_LuPy["PCRasterPath="], "map2asc.exe")
                os.chdir(path)
                cmd = [command, "-a", "-m", "-1", "-s", " ", map_file, map_file_ascii]
                    # ,creationflags=DETACHED_PROCESS
    #             subprocess.check_call(cmd)
                self.call_me_back("convert_map_to_ascii  CMD:  {}".format(cmd))
                subprocess.Popen(cmd).wait()
#                 path = os.path.join(path , map_file_ascii)
#                 self.call_me_back("current working dir {}".format(os.getcwd()))
                self.call_me_back("convert please wait ...")
#                time.sleep(2)
#                 self.addNullByteToASCIIMap(map_file_ascii)
#                 self.convertNANtoASCII(map_file_ascii)
#                 self.addGDALHeader(map_file_ascii)
            except IOError as e:
                self.call_me_back("IOError  {}".format(str(e)))
            finally:
                os.chdir(tmp_current_path)

        else:
            self.call_me_back("path not found {}".format(map_path))
            map_file_ascii = ""

        return map_file_ascii

    def addGDALHeader(self, toThisMap):
        if self.gdalHeader:
            self.call_me_back("Header  {}".format(self.gdalHeader))
            new_file = []
            new_file.extend(self.gdalHeader)
            try:
                with open(toThisMap, 'r') as inMap:
                    for line in inMap.readlines():
                        new_file.append(line)

                with open(toThisMap, 'w') as map:
                    for line in new_file:
                        map.write(line)

            except (IOError, AttributeError) as e:
                self.call_me_back("addGDALHeader ERROR {}".format(str(e)))

        return

    def dynamic_coupling(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
        self.call_me_back("dynamic coupling {}: {}".format(timeStep, self.coupling_period))
        try:
            if timeStep in self.coupling_period:
                self.call_me_back("dynamic coupling")
                if self.myServer:
                    self.call_me_back("Dynamic Server called ??????")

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
                        self.call_me_back(" client wait for map")
                        inMap_file = self.mpmas_client.receiveAsciiMap()
                        ascii_map_name = "mpmas_LU{0}.txt".format(timeStep)
                        with open(ascii_map_name, 'w') as inMap:
                            inMap.write(inMap_file)

                        self.convert_ascii_to_map(os.getcwd(), ascii_map_name)

            else:
                pass  # Ok dieses Model soll einen weiteren Zeitschritt laufen

        except (socket.error) as e:
            self.call_me_back("{}".format(e))
            self.stopModel()
        return

    def setGDALHeaderFromMap(self, mapFile):
#         self.call_me_back( "setGDALHeaderFromMap  FilePath {}".format(os.path.join(os.getcwd(), mapFile)))
        header = []
        try:
            with open(mapFile, 'r') as inMap:
                for i in range(6):
                    header.append(inMap.readline())
        except IOError as e:
            header = []
            self.call_me_back("setGDALHeaderFromMap ERROR {}".format(str(e)))

        finally:
            if len(header) > 0:
#                 self.call_me_back( "setGDALHeaderFromMap Header {}".format(header))
                self.gdalHeader = header
            else:
                self.gdalHeader = None
                self.call_me_back("setGDALHeaderFromMap Header is Empty  ...")
        return
#########################  COUPLING STUFF END ##########################################################


class MyMainWindow(QMainWindow):
    def __init__(self, parent, mapPath, scenarioName, **keywords):
        super(MyMainWindow, self).__init__(parent)
        self.setGeometry(350, 100, 600, 700)
        self.counter = 0
        self.setWindowTitle(str(scenarioName))

        self.statusbar = self.statusBar()
        self.statusbar.show()
        self.arg_dict = keywords
        self.arg_dict['map_path'] = mapPath
        self.scenarioPath = mapPath
        self.range = int(keywords["End="])
        self.variation_nr = 1
        self.sensitivityFolder = ""
        if keywords.has_key("SensitivityRun"):
            if keywords["SensitivityRun"]:
                if keywords.has_key("variation_nr"):
                    self.variation_nr = int(keywords['variation_nr'])
        if keywords.has_key("analyse_name"):
            self.sensitivityFolder = os.path.join(mapPath, keywords["analyse_name"], "Outputs")

        self.pushButtonRun = QPushButton("Run")
        self.connect(self.pushButtonRun, SIGNAL("released()"), self.run_lupy)
        self.pushButtonRun.setStyleSheet('QPushButton { background-color: #c4df9b }')

        self.pushButtonCancle = QPushButton("Cancel")
        self.connect(self.pushButtonCancle, SIGNAL("released()"), self.cancle_lupy)
        self.pushButtonCancle.setStyleSheet('QPushButton { background-color: #f6989d }')

        self.pushButtonOpenScenario = QPushButton("Open current path")
        self.connect(self.pushButtonOpenScenario, SIGNAL("released()"), self.open_current_path)
        self.pushButtonOpenScenario.setStyleSheet('QPushButton { background-color: #00B2EE }')

        self.pushButtonPause = QPushButton("Pause")
        self.pushButtonPause.setStyleSheet('QPushButton { background-color: #fff79a }')
        self.pushButtonPause.setEnabled(False)
        self.connect(self.pushButtonPause, SIGNAL("released()"), self.pause_thread)

#         lucia_local_import = imp.load_source('LuPy',  'LuciaMaster.py')

        self.pause_flag = False
        self.check_pause_button()

        self.listwidget = QListWidget(self)
        self.listwidget.setUniformItemSizes(True)
        self.progressBar = QProgressBar(self)
        self.progressBar.setAlignment(Qt.AlignHCenter)

        self.progressBar.setRange(1, self.range * self.variation_nr)

        hLayout1 = QHBoxLayout()
        hLayout1.addWidget(self.pushButtonPause)
        hLayout1.addWidget(self.pushButtonCancle)

        hLayout2 = QHBoxLayout()
        hLayout2.addWidget(self.pushButtonRun)
        hLayout2.addWidget(self.pushButtonOpenScenario)

        my_layout = QVBoxLayout()
        my_layout.addWidget(self.listwidget)
        my_layout.addLayout(hLayout2)
#         my_layout.addWidget(self.pushButtonRun)
#         my_layout.addWidget(self.pushButtonOpenScenario)
        my_layout.addLayout(hLayout1)
        my_layout.addWidget(self.progressBar)

#         my_layout.addWidget(self.pushButtonCancle)
        self.pushButtonCancle.setEnabled(False)

#         my_layout.addWidget(self.pushButtonPause)
        config = None
        if keywords.has_key("ModelName"):
            if keywords["ModelName"] == "Choice":
                self.add("Lucia coupled with Choice model")

        if keywords.has_key("server"):
            if keywords["server"] == "True":
                config = "Server"
                self.setWindowTitle(str(scenarioName) + ': Server')
                self.listwidget.setStyleSheet('QWidget { background-color: #c0ded9 }')
        if keywords.has_key("client"):
            if keywords["client"] == "True":
                config = "Client"
                pos = self.pos()
                x = pos.x()
                y = pos.y()
                x += 200
                self.move(x, y)
                self.listwidget.setStyleSheet('QWidget { background-color: #e3e0cc }')
                self.setWindowTitle(str(scenarioName) + ': Client')

        if config:
            try:
                s = "\t{0}:  Address: {1} - Port: {2}".format(config, keywords["server_adress"], keywords["server_port"])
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
        return

    def open_current_path(self):
        self.add("open {}".format(self.scenarioPath))
        currentPath = self.scenarioPath
        QProcess().startDetached("explorer.exe", QStringList() << "/e," << "/root," << QDir().toNativeSeparators(currentPath))
        self.add("open done")
        return

    # @pyqtSlot()
    def thread_finished(self):
        self.pause_flag = False
        self.check_pause_button()
        self.pushButtonCancle.setEnabled(False)
        self.pushButtonRun.setEnabled(True)
        self.pushButtonPause.setEnabled(False)
        if os.path.exists("./.scenario_is_running"):
            os.remove("./.scenario_is_running")
        return

    # @pyqtSlot(QString)
    def add(self, text):
        """ Add item to list widget """
        if "step:" in text:
            self.progressBar.setValue(self.progressBar.value() + 1)
        if "status_bar:" in text:
            text = text.remove("status_bar:")
            self.statusbar.showMessage(text)
        else:
            self.listwidget.addItem('{}: {}'.format('{}'.format(self.listwidget.count()).rjust(4), text))
            self.listwidget.scrollToBottom()
        return

    def checkIfModelIsRunning(self):
        if self.arg_dict.has_key("client"):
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

    def cancle_lupy(self):
        if self.p:
            self.add("Please wait .......")
            try:
                self.p.stopModel()
            except AttributeError:
                pass
            self.progressBar.hide()
            self.pushButtonCancle.setEnabled(False)
            self.pushButtonRun.setEnabled(True)
            self.pushButtonPause.setEnabled(False)
            self.pause_flag = False
            self.check_pause_button()
            self.p.finish_coupling()
            self.add("Simulation was canceled")
        return

    def run_lupy(self):
        if not self.checkIfModelIsRunning():
            status = QMessageBox.warning(QWidget(), "Model is currently running", "It seems the model is currently running\nPlease press\n\"Abort\" and wait until the run is finished\nIf this is not true, and you know what you are doing\n press \"Reset\"\nor remove the file\n\".scenario_is_running\"\ninside the folder \"maps\" and try again.",
                                buttons=(QMessageBox.Abort | QMessageBox.Reset),
                                         defaultButton=QMessageBox.Abort)
            if status != QMessageBox.Reset:
                return
            else:
                if os.path.exists("./.scenario_is_running"):
                    os.remove("./.scenario_is_running")

        self.progressBar.setValue(1)

        if os.path.exists(str(self.sensitivityFolder)):
            s = "It is necessary to delete folder {0}\nbefore you continue.\nAre you sure ?".format(str(self.sensitivityFolder))
            status = QMessageBox.warning(self,
                                         "Target directory must be deleted",
                                         s,
                                         buttons=(QMessageBox.Ok | QMessageBox.No | QMessageBox.Abort),
                                         defaultButton=QMessageBox.No)
            if status != QMessageBox.Ok:
                return
            else:
                try:
                    shutil.move(str(self.sensitivityFolder), str(self.sensitivityFolder + "_OLD"))
                    shutil.rmtree(str(self.sensitivityFolder + "_OLD"))
                    os.mkdir(self.sensitivityFolder)
                except (IOError, WindowsError) as why:
                    s = "Deleting the folder {0} failed\nPlease open the following path and delete the folder\n{0}\nand try again\nError: {1}".format(str(self.sensitivityFolder), str(why))
                    QMessageBox.critical(self, "Error deleting a folder", s, QMessageBox.Ok)


        self.listwidget.clear()
        self.progressBar.show()

        self.p = LuPy_Run()

        self.p.finished.connect(self.thread_finished)

        self.p.setTheEnv(**self.arg_dict)

        self.p.update_model.connect(self.add)
        #self.p.run()   ;    print "KOMMENTAR ENTFERNEN !!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
        self.p.start()
        self.pushButtonCancle.setEnabled(True)
        self.pushButtonRun.setEnabled(False)
        self.pushButtonPause.setEnabled(True)
        self.check_pause_button()
        return


def start_main(parent, mapPath, scenarioName, **keywords):
    try:
        if os.path.exists(mapPath):
            os.chdir(mapPath)
        if not parent:
            app = QApplication(sys.argv)
        w = MyMainWindow(parent, mapPath, scenarioName, **keywords)
        w.show()
        if not parent:
            sys.exit(app.exec_())
    except Exception as msg:
        print 'Error in start_main in StartLuPy.py:', msg
    return


def start_mpmas():
    mpmas_path = os.path.join("P:\Lucia_PyQt_v3_Kopplung_auszug\mpmas_coupling\mpmas_lucia_coupling_v6")
    bat = "mpmas_server.bat"
    bat = "start_mpmas_server.bat"
#     start call abc.bat
    os.chdir(mpmas_path)
    cmd = ["{}\\{}".format(mpmas_path , bat)]
    p = subprocess.Popen(cmd)
    if p.pid > 0:
        print "Process created with PID:", p.pid
    time.sleep(1)
    return


if __name__ == "__main__":
    mapPath = os.path.join("P:\Synchronize\HIWI Uni_Hohenheim\Lucia114_KalmanTestDataset\Wasserstress\maps")
    scenarioName = "Wasserstress"
    more_parameter = {}
    more_parameter = get_stand_alone_parameter(mapPath)
#     if __debug__:
#         print "ASSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS"
#         client = True
#         more_parameter["server_adress"] = 'localhost'
#         more_parameter["server_port"] = 50505
#         more_parameter["coupling"] = "True"
#         more_parameter["server"] = "True"
#         more_parameter["coupling_period"] = "daily"#"yearly"
#         more_parameter["ModelName"] = "Choice"
#         more_parameter["Choice_Model"] = "True"
#         more_parameter["coupling_sequenz"] = "2"
#         if client==True:
#             del more_parameter["server"]
#             del more_parameter["coupling"]
#             more_parameter["client"] = "True"
#             more_parameter["coupling_sequenz"] = "2"
#             more_parameter["coupling_period" ] = "daily"

    os.chdir(mapPath)

#     d['coupling_sequenz'] =  '3'
#     start_mpmas()
#     p  = LuPy_Run()
#     p.setTheEnv(**d)
#     p.run()
#     while(p.run):
#         time.sleep(1)

    start_main(None, mapPath, scenarioName, standalone=True, **more_parameter)
