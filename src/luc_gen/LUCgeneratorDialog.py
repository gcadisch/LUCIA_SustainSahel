# -*- coding: utf-8 -*-

from pcraster import *
from pcraster.framework import *

from PyQt5.QtCore import QObject, QProcess
from PyQt5.QtWidgets import QDialog, QApplication, QGridLayout, QPushButton, QListWidget, QVBoxLayout
import traceback
import os
import sys
import imp
from multiprocessing import Process, Pipe, Queue, freeze_support
from time import sleep
try:
    from src.core.DebugOutput import DebugAndLog
except ImportError:
    print("debug new")
    class DebugAndLog():
        def writeLog(self, *d):
            print(d)
        def setFile(self, *d):
            print(d)

try:
    from src.luc_gen.LUCgenerator import LUC_generator
except ImportError:
    from . LUCgenerator import LUC_generator
    
    
class MyModalDialog(QDialog):
    def __init__(self, mapPath, _lastTimeStep, **keywords):
        super(MyModalDialog, self).__init__()        
        self.keywords = keywords
        self.lastTimeStep = _lastTimeStep
        self.mapPath = mapPath
        
        
        layout = QVBoxLayout(self)
        
        self.listwidget = QListWidget(self)
        
        layout.addWidget(self.listwidget)
        
        self.pushButtonStart = QPushButton(self)
        self.pushButtonStart.setText("Start")
        self.pushButtonStart.clicked.connect(self.triggerRunLut)
        layout.addWidget(self.pushButtonStart)
        
        if os.path.exists(self.mapPath):
            os.chdir(self.mapPath)
            
        
    def triggerRunLut(self):  
        mapKeys = ("SoilUnit" , "DEM" , "LandCover", "AreaMap", "SettlementMap")
        print(self.keywords)
        for key in mapKeys:
            if key not in self.keywords:
                print("Map is missing " + key)
            else:
                print(key + " is am start " + self.keywords[key])
            
        if os.path.exists(self.mapPath):
            os.chdir(self.mapPath)
            #"naban_area_bool.map"
            try:
                self.test_import = imp.load_source('LUC_generator',  'LUCgenerator.py')
                myModel =  self.test_import.LUC_generator(self.mapPath, self.call_back, **self.keywords)
                self.call_back(str("run dev-version of LUC_generator"))
            except (ImportError, IOError, AttributeError) as e:
                self.call_back(str("run built-in LUC_generator"))
                myModel = LUC_generator(self.mapPath, self.call_back, **self.keywords)
            dynModelFw = DynamicFramework(myModel, lastTimeStep = self.lastTimeStep, firstTimestep = 1)
            dynModelFw.run()  
            
    def call_back(self, *message):
        self.listwidget.addItems(message)
#         self.listwidget.addItem(message)
        self.listwidget.scrollToBottom()
        
          
def start_LUC_Gen_main(mapPath, _lastTimeStep,  **keywords):   
    if os.path.exists(mapPath):
        os.chdir(mapPath)
        
    app = QApplication(sys.argv)
    w = MyModalDialog(mapPath, _lastTimeStep,  **keywords)
    w.show()
    sys.exit(app.exec_())
            
class RunLUCGenerator(QObject):
    '''
    classdocs
    '''
    def __init__(self, mapPath, _lastTimeStep,  **keyargs):
        super(RunLUCGenerator, self).__init__() 
        '''
        Constructor
        '''
        DebugAndLog().writeLog("init RunLUCGenerator", __name__)
        try:
            self.p = Process(name="{0}_{1}".format("lucia", "LUC Gen"), target=start_LUC_Gen_main, args=(str(mapPath), _lastTimeStep), kwargs=keyargs)
            self.p.start()
            
        except IOError as e:
            DebugAndLog().writeLog("Error in: ## RunLUCGenerator ###:", __name__, str(e))
            print("Error calling xtern process")
        except (SyntaxError) as e:
            DebugAndLog().writeLog("Error in: ## RunLUCGenerator ###:", __name__, str(e))
            print("Error calling xtern process")                 
        except:
            DebugAndLog().writeLog("Error in: ## RunLUCGenerator ###:")
            print("RunLUCGenerator " + str(sys.exc_info()[0]) + str(sys.exc_info()[1])) 
        
                      
    def myCallBack(self):  
        try:
            print("myCallBack ...")
            for line in traceback.format_stack():
                print(line.strip())
        except:
            print("RunLUCGenerator " + str(sys.exc_info()[0]) + str(sys.exc_info()[1]))  
            
if __name__ == '__main__':
    mapPath = "P:/LUCIA_Huilao_Neu/LUCIA_Huilao/Baseline_2014/maps"
    scenarioName =  "jajaja"
    d = {'AreaMap': 'area.map', 'LandCover': 'Huilao_LU2013_upd_20151109.map', 'SettlementMap': 'Huilao_stlmnt1.map', 'DEM': 'dem.map', 'SoilUnit': 'soil.map'}


#    RunLUCGenerator(mapPath, 20, **d)
    start_LUC_Gen_main(mapPath, 10, **d)
#     myModel = LUC_generator("naban_area_bool.map")
#     dynModelFw = DynamicFramework(myModel, lastTimeStep = 20, firstTimestep = 1)
#     dynModelFw.run()