from PyQt5.QtCore import QDir, pyqtSignal, QTimer
from PyQt5.QtWidgets import QWidget, QComboBox, QGridLayout, QLabel, QPushButton, QSpinBox
from src.core.utils import list_remove_duplicates, qt_to_str, qt_to_int

from . import ui_LutGeneratorTab
from PyQt5.Qt import QComboBox

from src.luc_gen.LUCgeneratorDialog import RunLUCGenerator
from time import sleep
import os
from pcraster import *
from pcraster.framework import *

from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog

import src.choice.explanation_text as EXPLANATION_TEXT

class LutGeneratorTab(QWidget, ui_LutGeneratorTab.Ui_LutGeneratorTab):
    runLUTGenerator = pyqtSignal()
    
    def __init__(self,mainWindow, mapTab, landcoverTab, currentMapPath, parent = None):
        super(LutGeneratorTab, self).__init__(parent)
        self.setupUi(self)
        self.mainWindow = mainWindow
        self.mapTab = mapTab
        self.landcoverTab = landcoverTab
        self.currentMapsPath = currentMapPath
        self.dirty = False
        
        self.addExplanationText("LUC generator - explanations for use", EXPLANATION_TEXT.LUC_GEN_TAB)

        
        self.YearLabel = QLabel("Year:")
        self.spinBox = QSpinBox()
        
        gridLayout = QGridLayout
        gridLayout = self.gridLayout
        
        row = gridLayout.rowCount()
        gridLayout.addWidget(self.YearLabel, row, 0)
        gridLayout.addWidget(self.spinBox, row, 1)
        
        
        
        self.spinBox.setValue(0)
        
        self.comboBoxSoil = QComboBox()
        self.comboBoxDEM = QComboBox()
        self.comboBoxLanduse = QComboBox()
        self.comboBoxArea = QComboBox()
        self.comboBoxSettlement = QComboBox()
        
        
        self.comboBoxList = {"SoilUnit":[self.comboBoxSoil , "Soil Unit"], 
                             "DEM":[self.comboBoxDEM, "DEM Map"], 
                             "LandCover":[self.comboBoxLanduse, "Landcover Map"], 
                             "AreaMap":[self.comboBoxArea, "Area Map"], 
                             "SettlementMap":[self.comboBoxSettlement, "Settlement Map"]}
        
        self.fillComboBox()
        
        self.pushButtonStart = QPushButton("Start LUC Gen")
        self.pushButtonLoadMaps = QPushButton("Load maps")
        
        row = gridLayout.rowCount()
        gridLayout.addWidget(self.pushButtonStart, row, 0)
        gridLayout.addWidget(self.pushButtonLoadMaps, row, 1)
        
        
        self.restore()
                              
        self.pushButtonStart.clicked.connect(self.triggerRunLut)
        
        self.pushButtonLoadMaps.clicked.connect(self.reloadMaps)
        
        self.spinBox.valueChanged.connect(self.setDirty)
        self.dirty = False
        
    
    def reloadMaps(self):
        pass
    
    
    def restoreComboBox(self, comboBox=None):
        pass
    
    def triggerRunLut(self):
        self.runLUTGenerator.emit()
        d = {}
        for name, itemList in self.comboBoxList.items():
            d[name] = itemList[0].currentText()
        
#         d["callBack"] = self.callbackInTab
        DebugAndLog().writeLog("call RunLUCGenerator", __name__)
        self.p = RunLUCGenerator(self.currentMapsPath.path(), self.spinBox.value(), **d)
        
#         while self.p.p.is_alive():
#             self.p.myCallBack()
#             sleep(0.5)        
        
    def fillComboBox(self):
        # this function is extremely slow
        ''' fill the comboboxes with all maps found in map directory '''
                
        if self.currentMapsPath.exists():
            dir = self.currentMapsPath
            a_list = []
            filter = [ "*.map", "*.MAP" ]

            dir.setNameFilters(filter)
            a_list = dir.entryList(QDir.Files)
            a_list = [str(item) for item in a_list] # convert to normal python list

            if not "Select..." in a_list:
                a_list.insert(0, "Select...")

            a_list = list_remove_duplicates(a_list)
            
            gridLayout = QGridLayout
            gridLayout = self.gridLayout
            
            index_var = gridLayout.rowCount()
            
            for name, itemList in self.comboBoxList.items():
                itemList[0].addItems(a_list)
                gridLayout.addWidget(itemList[0], index_var, 0 )
                gridLayout.addWidget(QLabel("{0}".format(itemList[1])), index_var, 1 )
                index_var +=1
                itemList[0].currentIndexChanged.connect(self.setDirty)

                
            
    def setModels(self, landuseModel, soilModel):
        self.landuseModel = landuseModel
        self.soilModel = soilModel
                
    def setDirty(self, test=True):
        self.dirty = True
            
    def isDirty(self):
        return self.dirty

    def addExplanationText(self, groupBoxText, explanationText):
        self.groupBox.setTitle(groupBoxText)
        self.label.setText(explanationText)

    def restore(self):
        for name, itemList in self.comboBoxList.items():
            if name == 'LandCover':
                index = itemList[0].findText(self.landcoverTab.getMapName(name))
            else:
                index = itemList[0].findText(self.mapTab.getComboBox(name).currentText())
            if (index > -1):
                itemList[0].setCurrentIndex(index) 
        
        tabName = "LucGenTab"
        valuelist = Settings.readTabData(tabName, self.mainWindow.getScenarioSettingsFile())
        for dic in valuelist:
            if "spinBoxYears" in dic:
                self.spinBox.setValue(qt_to_int(dic["spinBoxYears"]))
                continue
                                               
            for name, itemList in self.comboBoxList.items():                                                   
                if name in dic:
                    mapName = qt_to_str(dic[name])
                    index = itemList[0].findText(mapName)
                    mapPath = qt_to_str(self.currentMapsPath.path())
                    fileName = os.path.join(mapPath, mapName)
                    fileExtist = os.path.exists(fileName)
                    if index  > -1 and  fileExtist:
                        itemList[0].setCurrentIndex(index)
                    break
        
    def saveMe(self):
        return self.save()


    def save(self):
        tabName = "LucGenTab"
        Settings.clearTabData(tabName, self.mainWindow.getScenarioSettingsFile())
        successfullSaved = False
        listElementStrings = []
        
        saveString = ''
        saveString += "<" + tabName + " "
        saveString += "spinBoxYears" + "=\"" + qt_to_str(self.spinBox.value()) + "\" "
        saveString += " />" 
        
        listElementStrings.append(saveString)
        
        for name, itemList in self.comboBoxList.items():
            saveString = ''
            saveString += "<" + tabName + " "
            saveString += name + "=\"" + qt_to_str(itemList[0].currentText()) + "\" "
            saveString += " />" 
            listElementStrings.append(saveString)
             
        successfullSaved = Settings.saveTabData(tabName, self.mainWindow.getScenarioSettingsFile(), listElementStrings)
        self.dirty = False
        return successfullSaved
        

'''
    

'''    
            