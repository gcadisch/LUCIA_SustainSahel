'''
Created on 09.12.2009

@author: jequit
'''
from __future__ import unicode_literals

from src.core.DebugOutput import DebugAndLog
from PyQt5.QtWidgets import (QMdiArea, QWidget, QSizePolicy, 
                         QTabWidget, QAction, QGridLayout, 
                         QInputDialog, QLineEdit, QMessageBox, QMenu,
                         QTableView, QHeaderView, QApplication,
                         QAbstractItemView, QFileDialog, QInputDialog)
from PyQt5.QtCore import (QDir, QFile, QFileInfo, 
                          QIODevice, QTextStream, QDataStream,
                          QTime, QRegExp)
from PyQt5.QtGui import QCursor, QKeySequence, QPen
from PyQt5.Qt import Qt, QSize
from src.core.utils import qt_to_str, qt_to_int, qt_to_float
from src.modQt.MyMdiSubWindow import MyMdiSubWindow
from src.qwtClasses.MyQwtPlot import MyXYPlot
from src.configuration.SaveSettings import Settings
from src.styles.TabStyle import Styles
from src.models.WeatherModel import WeatherModel, WeatherDelegate

import src.globals as GLOBAL_VAR
import os
import sys
import re
from difflib import SequenceMatcher

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


TAB_MAX = 3
TAB_MIN = 1
COLUMN_NAMES = (u"airtemperature", u"eto", u"rain", u"soiltemperature", u"solarradiation")   
AIR_TMP, ETO, RAIN, SOIL_TMP, SOLAR_RAD = list(range(5))
MAGIC_NUMBER = 0x570C4
FILE_VERSION = 1
EROSION_MAX = 30

from . import ui_WeatherTab

class WeatherTab(QWidget, ui_WeatherTab.Ui_WeatherTab):
    '''
    classdocs
    '''
    def __init__(self, mainWindow,parent = None):
        '''
        Constructor
        '''
        super(WeatherTab, self).__init__(parent)
        self.setupUi(self)

        self.parent = mainWindow
        self.lastBrowsDir = self.parent.getScenarioPath() + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER
        fileInfo = QFileInfo(self.parent.getScenarioSettingsFile().fileName())
#        self.currentDir = fileInfo.absoluteDir().path()
        self.currentDir = self.parent.currentScenarioDir.path()
        self.dirty = False
        self.parent = mainWindow
        self.spinBoxSeaLevel.setRange(-200, 5000)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.weatherDelegate = WeatherDelegate()
        self.label_2.setText(u"Elevation of weather stations")
                
        self.spinBoxErosion.setValue(30)
        
        
        self.tabWidget = QTabWidget(self)
        self.tabWidget.setObjectName(u"tabWidget")
        self.tabWidget.setStyleSheet(Styles().tabBarBlackGrey)
        self.gridLayout = QGridLayout()
        self.horizontalLayout.insertWidget(0,self.tabWidget)  
#         self.tabWidget.setSizePolicy(QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred))  
        self.actionChangeName = QAction(u"Change name:", self)
        self.actionDelTab = QAction(u"Delete tab:", self)
#################################################
        self.pushButtonAdd.setDisabled(True)
        self.pushButtonAdd.hide()
        self.pushButtonRemove.setDisabled(True)
        self.pushButtonRemove.hide()
        self.pushButtonAdd.setToolTip(u"This function is disabled for now")
        self.pushButtonRemove.setToolTip(u"This function is disabled for now")
################################################
        self.pushButtonAdd.released.connect(self.addTab)
        self.pushButtonRemove.released.connect(self.removeTab)
        self.actionChangeName.triggered.connect(self.changeName)
        self.actionDelTab.triggered.connect(self.removeTab)
        self.tabWidget.currentChanged.connect(self.currentChanged)
        self.spinBoxSeaLevel.valueChanged.connect(self.changeSeaLevel)
        self.spinBoxDays.editingFinished.connect(self.changeRows)
        self.pushButtonLoad.released.connect(self.loadWeatherDataFile)

        self.weatherDelegate.dataChanged.connect(self.replotPlots)
        self.customContextMenuRequested.connect(self.showCustomContextMenu)

        self.checkBox.clicked.connect(self.checkIt)
        self.checkBox.clicked.connect(self.setDirty)

        self.initPlotAirTemp()
        self.initPlotEt0()
        self.initPlotRain()
        self.initPlotSoilTmp()
        self.initPlotRadiation()

        self.restore()
        
        self.spinBoxErosion.valueChanged.connect(self.setDirty)
        
        self.setButtonStatus()
        
        self.replotPlots()
        self.mdiArea.cascadeSubWindows()
        self.mdiArea.setViewMode(QMdiArea.TabbedView)
        self.setTextLabe()
        if self.spinBoxDays.value() == 0:
            self.spinBoxDays.setValue(1)
        self.changeRows()
                
                
    def checkIt(self, value):
        self.tabWidget.currentWidget().model().disableColumn(SOIL_TMP, value)
        self.tabWidget.currentWidget().model().layoutChanged.emit()
        if value:
            try:
                self.qwtSoilTmp.getCurve().setData([], [])
                self.qwtSoilTmp.setTitle('Auto soil temperature - calculated at runtime')
                self.qwtSoilTmp.replot()
            except Exception as msg:
                print('Error in checkIt:', msg)
        else:
            self.replotSoilTmp()
        
    def getErosionList(self):
        ''' 
        '''
        erosionList = ""
        dataSet = self.load("weather0")
        for index, value in enumerate(dataSet[RAIN]):
            e_value = self.spinBoxErosion.value()
            if value >= e_value:
                # index + 1 because the array starts from zero
                # but this is already day one of the weatherdataset
                erosionList += str(index + 1)
                erosionList += ","
        #remove last comma
        erosionList = erosionList.rstrip(',')
        #default incase the list is empty
        if len(erosionList) <= 0:
            erosionList = "0"
        return erosionList
        
    def setTextLabe(self):
        self.labelDescribe.setText(u"The number of daily observations must cover at least the model run time.\n"\
                                       "Please give the elevation above sea level of the weather station,\n"\
                                       "because temperature is calculated as a function of elevation.\n"\
                                       "Values can be copied from a spreadsheet or text editor\n"\
                                       "or loaded from file (left column day, right column parameter value).\n"\
                                       "Soil temperature can be calculated automatically after Kang et al 2007 ('Auto' tick box).\n"\
                                       "The erosion level is a precipitation threshold for which outputs can be selectively reported (see output tab).")
      

    def createLookUpTable(self, sensitivity_dict , file=None):
        lookUpTablesCreated = True
        scenarioPath = self.parent.getScenarioPath()

        for tabIndex in range(self.tabWidget.count()):
            model = self.tabWidget.widget(tabIndex).model()
            dataSet = model.getDataSet()
            rowRange = range(model.rowCount())
            columnRange = list(range(model.columnCount()))
            for column in columnRange:
                dataList = dataSet[column]
                if not file:
                    fileName = scenarioPath + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + COLUMN_NAMES[column] + u"{0}".format(tabIndex + 1) + u".tss"
                else:
                    fileName = file
                try:
                    lookUpFile = QFile(fileName)
                    
                    if lookUpFile.open(QIODevice.WriteOnly):
                        textStream = QTextStream(lookUpFile)
                        for rIndex, row in enumerate(rowRange):
                            textStream << rIndex + 1 << u"\t" << dataList[rIndex] << u"\n"
                except IOError as e:
                    pass
                finally:
                    if lookUpFile is not None:
                        lookUpFile.close() 
        return lookUpTablesCreated

    def setDirty(self):
        self.dirty = True
        
    def isDirty(self):
        if self.tabWidget.currentWidget().model().isDirty():
            self.setDirty()
        return self.dirty

    def addTab(self):
        ok = False
        name = ""
        while True:
            name , ok = QInputDialog.getText(self, u"Weatherstaion name", u"Insert name", QLineEdit.Normal)
            if not ok or name != u"":
                break
            elif name == "" and ok:
                QMessageBox.critical(self,
                            u"Error",
                            u"Name should be something\nplease try again:")
        if ok:
            self.createTab(name)
            self.setDirty()
            
        else:
            return
        self.setButtonStatus()
    
#    def resizeView(self):
#        # this call takes time and is verry verry slow ...
#        view = self.tabWidget.currentWidget()
#        view.resizeColumnsToContents()
    
    def changeRows(self):
        self.spinBoxDays.blockSignals(True)
        model = self.tabWidget.currentWidget().model()
        dataSet = model.getDataSet()
        newRowCount = self.spinBoxDays.value()
        currentRowCount = model.rowCount()
        
        rows = newRowCount - currentRowCount
        
        if rows > 0:
            li = [0*i for i in range(rows)]
            for l in dataSet:
                l.extend(li)
        elif rows < 0:
            rows = rows*(-1)
            diff = currentRowCount - rows
            reply = QMessageBox.question(self, 
                                         u"Notification ....",
                                         u"This will delete the last %s rows of all\n"
                                         "columns in this weather station!\n"
                                         "Are you sure ?" % rows, 
                                         QMessageBox.Ok | QMessageBox.No)
            if reply == QMessageBox.Ok:
                for l in dataSet:
                    del l[diff:]
            else:
                self.spinBoxDays.setValue(currentRowCount)
        #TODO model.reset()
        self.spinBoxDays.blockSignals(False)

        
    def changeSeaLevel(self, newValue):
        self.tabWidget.currentWidget().model().setSeaLevel(newValue)
        
    def currentChanged(self, index):
        self.spinBoxDays.setValue(self.tabWidget.currentWidget().model().rowCount())
        self.spinBoxSeaLevel.setValue(self.tabWidget.currentWidget().model().getSeaLevel())
        self.replotPlots()
    
    def createTab(self, name, seaLevel=0, dataSet=([],[],[],[],[])):
        self.newTableView = QTableView()
        self.weatherModel = WeatherModel(self, seaLevel, dataSet)
        self.newTableView.setModel(self.weatherModel)
        
        self.newTableView.setItemDelegate(self.weatherDelegate)
        self.newTableView.setAlternatingRowColors(True)
        self.newTableView.horizontalHeader().setDefaultSectionSize(60)
#         self.newTableView.horizontalHeader().resizeSections(QHeaderView.Fixed)
#         self.newTableView.verticalHeader().resizeSections(QHeaderView.Fixed)
         
        newIndex = self.tabWidget.addTab(self.newTableView, name)
        self.splitter.setSizes([(self.newTableView.width() + 60), self.newTableView.width()*2])
        
        self.tabWidget.setCurrentIndex(newIndex)
        self.spinBoxDays.setValue(self.tabWidget.currentWidget().model().rowCount())
        self.spinBoxSeaLevel.setValue(self.tabWidget.currentWidget().model().getSeaLevel())
        self.newTableView.setContextMenuPolicy(Qt.CustomContextMenu)
        self.newTableView.setSelectionMode(QAbstractItemView.SingleSelection)
        self.newTableView.customContextMenuRequested.connect(self.showCustomContextMenu)
#        self.resizeView()
    
    def removeTab(self):
        reply = QMessageBox.question(self,
                                     u"Delete station:",
                                     u"Do you really want to delete station:\n" + self.tabWidget.tabText(self.tabWidget.currentIndex()), 
                                     QMessageBox.Yes|QMessageBox.No|QMessageBox.Cancel)
        if reply == QMessageBox.Yes:
            self.tabWidget.removeTab(self.tabWidget.currentIndex())
        self.setButtonStatus()
        self.setDirty()
        
    def setButtonStatus(self):
#### temporary return !!!!!!!!!!!!!!!!!!!!!!!!!!!!
###########################################
        return
###########################################    
        count = self.tabWidget.count()
        if count >= TAB_MAX:
            self.pushButtonAdd.setDisabled(True)
        else:
            self.pushButtonAdd.setEnabled(True)
        if count <= TAB_MIN:
            self.pushButtonRemove.setDisabled(True)
            self.actionDelTab.setEnabled(False)
        else:
            self.pushButtonRemove.setEnabled(True)
            self.actionDelTab.setEnabled(True)
            
    def showCustomContextMenu(self, pos):
        self.setButtonStatus()
        menu = QMenu(self)
        
        oneAction = menu.addAction(u"Insert")
        oneAction.setShortcuts(QKeySequence.Paste)
        oneAction.triggered.connect(self.paste)
        menu.popup(QCursor.pos())
        return
        index = self.tabWidget.indexAt(pos)
        if not index.isValid():
            menu.addAction(self.actionChangeName)
            menu.addAction(self.actionDelTab)
        else:
            oneAction = menu.addAction(u"Insert")
            oneAction.setShortcuts(QKeySequence.Paste)
            oneAction.triggered.connect(self.paste)
       
     
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_V:
            if event.modifiers() & Qt.ControlModifier:
                self.paste()
        QWidget.keyPressEvent(self,event)
    
    def paste(self):
        # should be one. SelectionMode is 
        # QAbstractItemView::SingleSelection
        selectedIndexes = self.tabWidget.currentWidget().selectedIndexes() 
        if 0 >= len(selectedIndexes):
            QMessageBox.information(self, u"Information ...", 
                                    u"Please select on cell", QMessageBox.Ok)
            return
        else:
            # find out where to start inserting
            for item in selectedIndexes:
                row = item.row()
                column = item.column()
            cb = QApplication.clipboard()
            stringList = cb.text().split(u"\n")
            self.processData(stringList, column, row)
    
    def selectColumnDialog(self, file):
        guessed_index = 0
        match = 0
        string_file_name = os.path.basename(str(file))
        for index, column_name in enumerate(COLUMN_NAMES):
            current_match =  SequenceMatcher(None, column_name, string_file_name).ratio()
            if current_match >= match:
                match = current_match
                guessed_index = index

        column = QInputDialog.getItem(self, u"Select target column",
                                      u"Select the target column for this file:\n\n%s\n" % QFileInfo(file).fileName(), COLUMN_NAMES, guessed_index, False)
        
        if column[1]:
            for i , element in enumerate(COLUMN_NAMES):
                if element == str(column[0]):
                    return i
        else:
            return -1
        
            
    def loadWeatherDataFile(self):
        file = None
        file = QFileDialog.getOpenFileName(self,
                                           u"Select *.tss file",
                                           self.lastBrowsDir,
                                           u"*.tss")
        file = file[0]
        if len(file) > 0:
            self.setDirty()
            self.lastBrowsDir = QDir().absoluteFilePath(file)
            column = self.selectColumnDialog(file)
            if column < 0:
                return
            file = QFile(file)

            lineList = []
            rowColumn = []
            valueColumn = []
            
            if file.open(QIODevice.ReadOnly | QIODevice.Text):
                streamIn = QTextStream(file)
                while not streamIn.atEnd():
                    lineList.append(streamIn.readLine())
                
                for line in lineList:
                    elementsInLine = line.strip().split()
                    if len(elementsInLine) > 2:
                        self.fileParsError(u"Error 1: " + line)
                        return
                    if len(elementsInLine) == 2:
                        rowColumn.append(elementsInLine[0])
                        valueColumn.append(elementsInLine[1])
                    if len(elementsInLine) == 1:
                        valueColumn.append(elementsInLine[0])
                
                if len(rowColumn) > 0:
                    for index, element in enumerate(rowColumn):
                        if (index + 1) != qt_to_int(element):
                            self.fileParsError(u"Error 2: " + element)
                            return
                self.processData(valueColumn, column)
            file.close()
                    
                
    def fileParsError(self, error):
        QMessageBox.warning(self, u"To many values",
                                            u"Sorry can't handle this file.\n"\
                                            "Please make sure that the file contains only either two columns\n"\
                                            "with row number and value, delimited by whitespaces or tab\n"\
                                            "or one column containing only values\n%s" % error)

    def processData(self, stringList, column=0, row=0):
        model = self.tabWidget.currentWidget().model()
        replacePointFlag = False
        valueList , dummyList = [], []
        firstIndexRow = row
        firstIndexColumn = column
        for index, s in enumerate(stringList):
            # from excel copied values containing often an empty string at the end
            if s == '':
                stringList.removeAt(index)
                continue
            if ("," in s) and (not replacePointFlag):
                reply = QMessageBox.question(self,
                                    "Warning",
                                    "your numbers contains\n"
                                    ", as decimal point\n"
                                    "all \",\" will be replaced by \".\"\n"
                                    " Continue?",
                                    QMessageBox.Yes|QMessageBox.Abort)
                if reply == QMessageBox.Abort: return
                else: 
                    replacePointFlag = True
            if replacePointFlag:
                stringList[index] = s.replace(",", ".")
            
            try:
                valueList.append(qt_to_float(s))
            except ValueError:
                e = "row: {0}, value: ".format(index) + s
                self.errorPast(e)
                return

        try:
            if firstIndexRow + len(valueList) > model.rowCount(): 
                diff = firstIndexRow + len(valueList) - model.rowCount()
                dummyList = [0*i for i in range(diff)]
                for index, li in enumerate(model.getDataSet()):
                    if index != firstIndexColumn:
                        li.extend(dummyList)
                    if index == firstIndexColumn:
                        del li[firstIndexRow:]
                        li.extend(valueList)
            else:
                li = model.getDataSet()[firstIndexColumn]
                li[firstIndexRow:firstIndexRow+len(valueList)] = valueList
            self.setDirty()
        except (IndexError) as e:
            DebugAndLog().writeLog(str(__name__, e))        
        #model.reset()
        model.layoutChanged.emit()
        self.spinBoxDays.blockSignals(True)
        self.spinBoxDays.setValue(len(model.getDataSet()[0]))
        self.spinBoxDays.blockSignals(False)
        self.replotPlots()
                
    def errorPast(self, errorString):
        QMessageBox.warning(self,
                          u"Error",
                          u"Error while parsing ....\n" + errorString + "\n" 
                          "Please select only one value per\n"
                          "line from your data source.\n"
                          "For example\n"
                          "\n26.5\n"
                          "2.5\n"
                          "25")

    def changeName(self):
        ok = False
        name = ""
        while True:
            name , ok = QInputDialog.getText(self, u"New name", u"Insert name", QLineEdit.Normal)
            if not ok or name != "":
                break
            elif name == "" and ok:
                QMessageBox.critical(self,
                            u"Error",
                            u"Name should be something\nplease try again:")
        if ok:
            self.tabWidget.setTabText(self.tabWidget.currentIndex(), name)
            self.setDirty()
    
    def replotPlots(self):
        self.replotAir()
        self.replotET0()
        self.replotRain()
        self.replotSoilTmp()
        self.replotRadiation()
        
    def initPlotRain(self):
        self.qwtRainPlot = MyXYPlot(u"Rain ...", u"Days", u"Rain [mm]" )
        self.qwtRainPlot.newCurve(u"Rain ...")
        self.qwtRainPlot.getCurve().setPen(QPen(Qt.yellow))
        subWindowRain = MyMdiSubWindow()
        subWindowRain.setWidget(self.qwtRainPlot)
        self.mdiArea.addSubWindow(subWindowRain)
        subWindowRain.setWindowTitle(u"Rainfall")
    
    def initPlotAirTemp(self):
        self.qwtAirTemp = MyXYPlot(u"Air temperature", u"Days",  unicode(u"Air temperature [degrees C]"))
        self.qwtAirTemp.newCurve(u"Air temperature")
        self.qwtAirTemp.getCurve().setPen(QPen(Qt.blue))
        subWindowAirTemp = MyMdiSubWindow()
        subWindowAirTemp.setWidget(self.qwtAirTemp)
        self.mdiArea.addSubWindow(subWindowAirTemp)
        subWindowAirTemp.setWindowTitle(u"Air temperature")

    def initPlotEt0(self):
        self.qwtEt0Plot = MyXYPlot(u"ET 0", u"Days", u"ET 0 [mm]")
        self.qwtEt0Plot.newCurve(u"ET 0")
        self.qwtEt0Plot.getCurve().setPen(QPen(Qt.red))
        subWindowEt0 = MyMdiSubWindow()
        subWindowEt0.setWidget(self.qwtEt0Plot)
        self.mdiArea.addSubWindow(subWindowEt0)
        subWindowEt0.setWindowTitle(u"ET 0")
        
    def initPlotRadiation(self):
        self.qwtRadiationPlot = MyXYPlot(u"Radiation", "Days", u"Radiation [W.m\u00AF\u00B2]")
        self.qwtRadiationPlot.newCurve(u"Radiation")
        self.qwtRadiationPlot.getCurve().setPen(QPen(Qt.magenta))
        subWindowRadiation = MyMdiSubWindow()
        subWindowRadiation.setWidget(self.qwtRadiationPlot)
        self.mdiArea.addSubWindow(subWindowRadiation)
        subWindowRadiation.setWindowTitle(u"Radiation")
    
    def initPlotSoilTmp(self):
        self.qwtSoilTmp = MyXYPlot(u"Soil temperature", u"Days", u"Soil temperature [degrees C]")
        self.qwtSoilTmp.newCurve(u"Soil temperature")
        self.qwtSoilTmp.getCurve().setPen(QPen(Qt.green))
        subWindowRadiation = MyMdiSubWindow()
        subWindowRadiation.setWidget(self.qwtSoilTmp)
        self.mdiArea.addSubWindow(subWindowRadiation)
        subWindowRadiation.setWindowTitle(u"Soil temperature")
    
    def replotRain(self):
        plotList = self.tabWidget.currentWidget().model().getDataList(RAIN)
        days = list(range(1, len(plotList) + 1))
#        self.qwtRainPlot.setAxisScale(1, 1.0, len(plotList), 1)
        self.qwtRainPlot.getCurve().setData(days, plotList)
        self.qwtRainPlot.replot()
    
    def replotAir(self):
        plotList = self.tabWidget.currentWidget().model().getDataList(AIR_TMP)
        days = list(range(1, len(plotList) + 1))
        self.qwtAirTemp.getCurve().setData(days, plotList)
        self.qwtAirTemp.replot()
        
    def replotET0(self):
        plotList = self.tabWidget.currentWidget().model().getDataList(ETO)
        days = list(range(1, len(plotList) + 1))
        self.qwtEt0Plot.getCurve().setData(days, plotList)
        self.qwtEt0Plot.replot()            
    
    def replotRadiation(self):
        plotList = self.tabWidget.currentWidget().model().getDataList(SOLAR_RAD)
        days = list(range(1, len(plotList) + 1))
        self.qwtRadiationPlot.getCurve().setData(days, plotList)
        self.qwtRadiationPlot.replot() 

    def replotSoilTmp(self):
        plotList = self.tabWidget.currentWidget().model().getDataList(SOIL_TMP)
        days = list(range(1, len(plotList) + 1))
        self.qwtSoilTmp.getCurve().setData(days, plotList)
        self.qwtSoilTmp.setTitle(u"Soil temperature")
        self.qwtSoilTmp.replot() 


    def load(self, fileName):
        exception = None
        fh = None
        dataSet = ([],[],[],[],[])
        try:
            file = qt_to_str(self.parent.currentScenarioDir.path()) + u"/" + fileName
            if file == '':
                raise IOError(u"no filename specified for loading")
            fh = QFile(file)
            if not fh.open(QIODevice.ReadOnly):
                raise IOError(fh.errorString())
            stream = QDataStream(fh)
            magic = stream.readInt32()
            if magic != MAGIC_NUMBER:
                raise IOError(u"unrecognized file type")
            fileVersion = stream.readInt16()
            if fileVersion != FILE_VERSION:
                raise IOError(u"unrecognized file type version")

            while not stream.atEnd():
                dataSet[RAIN].append(stream.readDouble())
                dataSet[ETO].append(stream.readDouble())
                dataSet[AIR_TMP].append(stream.readDouble())
                dataSet[SOLAR_RAD].append(stream.readDouble())
                dataSet[SOIL_TMP].append(stream.readDouble())
            self.dirty = False
            
            
        except IOError as e:
            exception = e
        finally:
            if fh is not None:
                fh.close()
            if exception is not None:
                DebugAndLog().writeLog(__name__,
                                       "Error while loading weather data\n%s\n"
                                       "fileName: %s\n"
                                       "current dir: %s\n" 
                                       "file: %s" % (str(exception), str(fileName), str(self.parent.currentScenarioDir.path()), str(file)))
                QMessageBox.critical(self, u"Error while loading",
                                     u"Error while loading weather data: %s\n"
                                     "fileName: %s\n"
                                     "current dir: %s\n" 
                                     "file: %s" % (str(exception), str(fileName), str(self.parent.currentScenarioDir.path()), str(file)),
                                     QMessageBox.Ok)
        return dataSet


    def save(self, fileName, tabIndex):
        file = self.parent.currentScenarioDir.path() + u"/" + fileName
        exception = None
        fh = None
        try:
            if file == '':
                raise IOError(u"no filename specified for saving")
            fh = QFile(file)
            if not fh.open(QIODevice.WriteOnly):
                raise IOError(fh.errorString())
            stream = QDataStream(fh)
            stream.writeInt32(MAGIC_NUMBER)
            stream.writeInt16(FILE_VERSION)
            stream.setVersion(QDataStream.Qt_4_5)
            dataSet = self.tabWidget.widget(tabIndex).model().getDataSet()
            for rows in range(len(dataSet[0])):
                stream.writeDouble(dataSet[RAIN][rows])             
                stream.writeDouble(dataSet[ETO][rows])
                stream.writeDouble(dataSet[AIR_TMP][rows])
                stream.writeDouble(dataSet[SOLAR_RAD][rows])
                stream.writeDouble(dataSet[SOIL_TMP][rows])
            self.dirty = False
        except IOError as e:
            exception = e
        finally:
            if fh is not None:
                fh.close()
            if exception is not None:
                raise exception

    def saveMe(self):
        DebugAndLog().writeLog(__name__, u"saveMe")
        successfullSaved = None
        objectName = u"weatherObject"
        tabName = u"weather"

        Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())
        listElementStrings = []
        
        for tabIndex in range(self.tabWidget.count()):
            indexOfTab = u" index" + u"=\"" + u"{0}".format(tabIndex) + u"\" "
            nameOfTab = u"name" + u"=\"" + self.tabWidget.tabText(tabIndex) + u"\" "
            seaLevel = u"seaLevel" + u"=\"" + u"{0}".format(self.tabWidget.widget(tabIndex).model().getSeaLevel()) + u"\" "
            fileName = u"fileName" + u"=\"" + tabName + u"{0}".format(tabIndex) + u"\" "
            erosion_value = u"erosionValue" + u"=\"" + u"{0}".format(self.spinBoxErosion.value()) + u"\" "
            
            soil_auto = u"soilAutoGen" + u"=\"" + u"{0}".format(self.checkBox.isChecked()) + u"\" "
            
            saveString = ''
            saveString += u"<" + objectName + indexOfTab + nameOfTab + seaLevel + fileName + erosion_value + soil_auto + u" >"
            self.save(tabName + u"{0}".format(tabIndex), tabIndex)
            saveString += u"</" + objectName + " >" #close objects
            listElementStrings.append(saveString)
        
        successfullSaved = Settings.saveTabData(tabName, self.parent.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
            self.tabWidget.widget(tabIndex).model().setDirtyFalse()
        return successfullSaved

    def restore(self):
        tabName = u"weather"
        dataSet = ([],[],[],[],[])
        tabList = []
        seaLevel = 0
        fileName = u""
        name = u""
        dictTabs = Settings.readTabData(u"weatherObject", self.parent.getScenarioSettingsFile())
        for index , d in enumerate(dictTabs):
            if index >= TAB_MAX:
                break
            for k in d:
                if k == u"index":
                    try:
                        name = d[u"name"]
                        seaLevel = d[u"seaLevel"]
                        fileName = d[u"fileName"]
                        erosionValue = d[u"erosionValue"]
                        self.spinBoxErosion.setValue(int(erosionValue))
                        checkBoxSoilTmp = d[u"soilAutoGen"]
                        if checkBoxSoilTmp == "True":  
                            self.checkBox.setChecked(True) 
                        else: 
                            self.checkBox.setChecked(False)  
                    except (KeyError):
                        if u"soilAutoGen" not in d:
                            self.checkBox.setChecked(False)
                        pass
                    tabList.insert(qt_to_int(d[k]), (name, seaLevel, fileName))
        
        if len(tabList) == 0:
                    self.createTab(u"Weather Station", 0, dataSet)  
        else:
            for index, item in enumerate(tabList):
                fileName = item[2]
                DebugAndLog().writeLog(__name__, u"load this file: ", self.parent.currentScenarioDir.path() + u"/" + fileName)
                if QFile(self.parent.currentScenarioDir.path() + u"/" + fileName).exists():
                    DebugAndLog().writeLog(__name__, u"fileExists ...")
                    newDataSet = self.load(fileName)
                    self.createTab(item[0], qt_to_int(item[1]), newDataSet)
                    
                else:
                    self.createTab(item[0], 0, dataSet)