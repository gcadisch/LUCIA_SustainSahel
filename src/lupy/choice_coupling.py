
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

from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QPushButton, QListWidget, QProgressBar, QHBoxLayout
from PyQt5.QtCore import QThread, pyqtSignal, QProcess, QDir, pyqtSlot
from PyQt5.Qt import Qt, QWidget, QMessageBox

from pcraster.framework import MonteCarloFramework, DynamicFramework

try:
    from src.choice.Choice import Choice
except ImportError:
    pass

try:
    from src.lupy.lucia import LuPy, get_stand_alone_parameter
except ImportError:
    from lupy.lucia import LuPy, get_stand_alone_parameter
    
    
from . mpmas_tcp_connection import MpmasTcpConnection

CONST_YEAR = 365

class Choice_Run(QThread):
    update_model = pyqtSignal('QString', name='update_model')
    pause_model = pyqtSignal(name='pause_model')

    def __init__(self):
        self.pause = False
        QThread.__init__(self)
        return

    def setTheEnv(self, **my_args_LuciaRun):
        self.arg_LuPy = my_args_LuciaRun
        return

    def run(self):
        self.breakConnection = False
        lucia_local_import = None
        self.mpmas_client = None

        self.print_out_callback(str(os.getcwd()))

        try:
            lucia_local_import = imp.load_source('LuPy', os.path.join(self.arg_LuPy['map_path'], 'lucia.py'))
            self.print_out_callback(str("run dev-version of lupy=============================="))
        except (ImportError, IOError) as e:
            self.print_out_callback(str(e))
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.print_out_callback(str(trc).strip('\n'))

        areaMap = "area.map"
        if "AreaMap=" in self.arg_LuPy:
            areaMap = self.arg_LuPy["AreaMap="]

        if "client" in self.arg_LuPy:
            if self.arg_LuPy["client"] == "True":
                try:
                    choice_import = None
                    try:
                        choice_import = imp.load_source('Choice', os.path.join(self.arg_LuPy['map_path'], 'Choice.py'))
                        self.print_out_callback(str("Choice Model init dev version in current maps folder"))
                    except (ImportError, IOError):
                        pass
                    if choice_import == None:
                        os.getcwd()
                        a_path = __file__
                        a_path = os.path.dirname(a_path)
                        a_path = os.path.join(a_path, '../choice', 'Choice.py')
                        if os.path.exists(a_path):
                            choice_import = imp.load_source('Choice', a_path)
                            self.print_out_callback(str("Choice Model init build in version"))
                            self.myChoiceModel = choice_import.Choice(areaMap, self.print_out_callback, self.call_back_current_timestep_choice, **self.arg_LuPy)
                        else:
                            self.myChoiceModel = Choice(areaMap, self.print_out_callback, self.call_back_current_timestep_choice, **self.arg_LuPy)
                            if self.myChoiceModel == None:
                                self.print_out_callback(str("Choice Model not found at all ..."))
                                return
                    the_last_timeStep = (int(self.arg_LuPy["End="]) / CONST_YEAR)
                    if the_last_timeStep <= 0:
                        the_last_timeStep = 1
                    dynModelFwChoice = DynamicFramework(self.myChoiceModel, lastTimeStep=the_last_timeStep, firstTimestep=1)
                    self.mcModelChoice = MonteCarloFramework(dynModelFwChoice, nrSamples=1)
                    self.print_out_callback(str("run Choice Model"))
                    self.mcModelChoice.run()
            
                except Exception as msg:
                    self.print_out_callback(str("run Choice Model Failed...."))
                    self.print_out_callback(str("{}".format(str(msg))))
                    exc_type, exc_value, exc_traceback = sys.exc_info()
                    tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
                    for trc in tb_fmt_obj:
                        self.print_out_callback(str(trc).strip('\n'))
                    self.finish_coupling()
              
            else: #server 
                if lucia_local_import:
                    self.print_out_callback(str("Lucia runs as a local version"))
                    self.myModel = lucia_local_import.LuPy(areaMap, self.print_out_callback, self.call_back_current_timestep_choice, **self.arg_LuPy)

                else:
                    self.print_out_callback(str("Lucia runs as the built-in version"))
                    self.myModel = LuPy(areaMap, self.print_out_callback, self.call_back_current_timestep_choice, **self.arg_LuPy)

                dynModelFw = DynamicFramework(self.myModel, lastTimeStep=int((self.arg_LuPy["End="])), firstTimestep=1)
                mcModel = MonteCarloFramework(dynModelFw, nrSamples=1)
                self.myModel.markAsRunning(True)
                try:
                    mcModel.run()
                except RuntimeError as e:
                    self.finish_coupling()
                    self.print_out_callback(str("Error in LUCIA: {}".format(str(e))))
                    self.print_out_callback("Lucia will stop now")

                self.print_out_callback(str("run LUCIA Model THE END !!!!!!!!!!!!!"))                 
        return

    def stopModel(self):
        self.breakConnection = True
        try:
            self.myModel.stopModel()
        except:
            self.print_out_callback(str("unknown error in stopModel"))  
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
        self.print_out_callback("call_back_current_timestep_choice lucia {}  choice {}".format(luciaModel, choiceModel))

        if luciaModel != None:
            if timeStep == 1:
                self.init_choice_coupling_server(nrTimeSteps, SecondCrop)



        if choiceModel != None:
            if timeStep == 0:
                self.init_choice_coupling_client(nrTimeSteps, SecondCrop)
                try:
                    self.mpmas_client.fakeReceiveASCIIMap()
                except (socket.error, AttributeError) as e:
                    self.print_out_callback("{}".format(e))
                    self.stopModel()
                return

        self.dynamic_coupling_choice(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay=0)
        return

    def dynamic_coupling_choice(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
        self.print_out_callback("CHOICE CHOICE dynamic coupling {}: {}".format(timeStep, self.coupling_period))
        sleepTimeValue = 3
        try:
            if self.myServer:
                if timeStep in self.coupling_period:
                    self.print_out_callback("dynamic coupling SERVER")
                    time.sleep(sleepTimeValue)
                    self.print_out_callback("server will send map")
                    self.myServer.fakeSendASCIIMap()
                    self.print_out_callback("send map FINISHED")
                    self.print_out_callback("server wait for map")
                    self.myServer.fakeReceiveASCIIMap()
                    self.print_out_callback("server map received")
                    if self.coupling_period[-1] == timeStep:
                        self.print_out_callback("server will send last fake map")
                        self.myServer.fakeSendASCIIMap()
                        self.print_out_callback("send map FINISHED")
                    time.sleep(sleepTimeValue)


            if self.mpmas_client:
                if timeStep in self.coupling_period:
                    time.sleep(sleepTimeValue)
                    self.print_out_callback("dynamic coupling CLIENT")
                    self.print_out_callback("client will send maps")
                    self.mpmas_client.fakeSendASCIIMap()
                    self.print_out_callback("client maps SEND")
                    self.print_out_callback("client wait for map")
                    self.mpmas_client.fakeReceiveASCIIMap()
                    self.print_out_callback("client map received")
                    time.sleep(sleepTimeValue)
            else:
                pass  # ok; this model should run another timestep

        except (socket.error) as e:
            self.print_out_callback("{}".format(e))
            self.stopModel()
#             self.coupling_period = []
#             self.pause_model.emit()
        return

    def print_out_callback(self, what):
        self.update_model.emit(str(what))
#         self.update_model.emit(str(what))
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

    def init_choice_coupling_server(self, timeStepCount, SecondCrop):
        self.print_out_callback("init_choice_coupling_server")
        self.init_coupling(timeStepCount, SecondCrop)
        return

    def init_choice_coupling_client(self, timeStepCount, SecondCrop):
        self.print_out_callback("init_choice_coupling_client START")
        self.init_coupling(timeStepCount, SecondCrop, waitForMap=False)
        self.print_out_callback("init_choice_coupling_client END")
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
                        scenario_name = "coupl_"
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
                            raise NameError("Yield map expected from server {}: from client {} should be the queal".format(numYieldsFromServer, self.yieldMaps))

                        self.mpmas_client.sendMessage("STARTED");
                        if waitForMap:
                            self.print_out_callback(" client wait for map")
                            inMap_file = self.mpmas_client.receiveAsciiMap()
                            ascii_map_name = "receivedMap_Client{0}.txt".format(1)
                            with open(ascii_map_name, 'w') as inMap:
                                inMap.write(inMap_file)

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

#########################  COUPLING STUFF END ##########################################################
