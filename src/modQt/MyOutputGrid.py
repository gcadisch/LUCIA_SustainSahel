'''
Created on 14.05.2010

@author: jequit
'''
from __future__ import unicode_literals
import os
from subprocess import Popen

from PyQt5.Qt import Qt
from PyQt5.QtCore import QDir, QFileInfo, QProcess
from PyQt5.QtGui import QCursor
from PyQt5.QtWidgets import QWidget, QMessageBox, QDialog, QMenu, QAction

from src.core.utils import qt_to_bool, qt_to_int, qt_to_str
import src.globals.landuse as LC
from src.dialogs.SelectParameterDialog import SelectParameterDialog
from src.core.DebugOutput import DebugAndLog
from src.styles.TabStyle import Styles
import src.globals as GLOBAL_VAR
from . import ui_MyOutputGrid

class MyOutputGrid(QWidget, ui_MyOutputGrid.Ui_Form):
    '''
    classdocs
    '''

    def __init__(self, parent=None, objectName="", _reportList=[], _paraList=[]):
        super(MyOutputGrid, self).__init__(parent)
        self.setupUi(self)
        '''
        Constructor
        '''
        self.setObjectName(objectName)
        self.outputTab = parent
        self.reportList =_reportList # self.outputTab.generateReportVarList(lucia_file_decoded)
        self.paraList = _paraList    # self.outputTab.getTrivialNames(lucia_file_decoded)
        self.pushButtonParameter.setContextMenuPolicy(Qt.CustomContextMenu)
        self.clearParameter()
        self.listGrouBox = []
        for groupBox in (self.groupBoxParameter,
                         self.groupBoxTestPoint,
                         self.groupBoxTotal,
                         self.groupBoxMapSeries):
            groupBox.setTitle("")
            self.listGrouBox.append(groupBox)

        self.pushButtonParameter.clicked.connect(self.selectParameter)
        self.groupBoxMapSeries.clicked.connect(self.pushButtonMapSeries.setEnabled)
        self.groupBoxMapSeries.clicked.connect(self.configureGroupBoxes)

        self.groupBoxTestPoint.clicked.connect(self.pushButtonTestPoint.setEnabled)
        self.groupBoxTestPoint.clicked.connect(self.configureGroupBoxes)

        self.groupBoxTotal.clicked.connect(self.pushButtonTotal.setEnabled)
        self.groupBoxTotal.clicked.connect(self.configureGroupBoxes)

        for item in (self.groupBoxMapSeries,self.groupBoxTotal, self.groupBoxTotal,
                     self.checkBoxD, self.checkBoxY, self.checkBoxErosion):
            item.clicked.connect(self.outputTab.setDirty)

        self.pushButtonTestPoint.clicked.connect(self.openTimeSeriesTestPoint)
        self.pushButtonMapSeries.clicked.connect(self.openMapSeries)
        self.pushButtonTotal.clicked.connect(self.openTimeSeriesTotal)
        self.pushButtonParameter.customContextMenuRequested.connect(self.clearParameterAction)
        

    def getGroupBoxes(self):
        return (self.groupBoxParameter,
                self.groupBoxTotal,
                self.groupBoxTestPoint,
                self.groupBoxMapSeries)

    def selectParameter(self, bval):
        self.outputTab.setDirty(True)
        buttonText = self.pushButtonParameter.text()
        self.dialog = SelectParameterDialog(self.outputTab, self)
        if QDialog.Accepted == self.dialog.exec_():
            button = self.pushButtonParameter.text()
            if " IC " in button:
                l_mod = self.outputTab.parent.landuseTab.getLanduseModel()
                ic_checked = False
                for row in range(l_mod.rowCount()):
                    _ = l_mod.index(row, LC.FLAGINTERCROP)
                    _ = qt_to_int(_.data(Qt.CheckStateRole))
                    if _ == 2:
                        ic_checked = True
                        break

                if not ic_checked:
                    msg = []
                    msg.append('You are running LUCIA in sole-cropping ')
                    msg.append('mode. Please deselect all intercropping-')
                    msg.append('specific outputs in the Outputs tab.')
                    msg = ''.join(msg)
                    show_error(msg, QMessageBox.Critical)

            self.clearParameter()
            self.pushButtonParameter.setText(button)
            self.configureGroupBoxes()
            
            
            guiReportLine = self.outputTab.getCurrentTupleByTrivialName(self.pushButtonParameter.text())
            self.pushButtonParameter.setToolTip(guiReportLine[self.outputTab.OUTPUT_FILE_NAME])
            
        else:
            self.pushButtonParameter.setText(buttonText)
            return False

    def clearParameterAction(self, pos):
        menu = QMenu(self)
        action = QAction("Reset parameter", self)
        menu.addAction(action)
        action.triggered.connect(self.clearParameter)
        menu.popup(QCursor.pos())
        self.outputTab.setDirty(True)

    def clearParameter(self, bval=None):
        self.pushButtonParameter.setText("...")
        for checkBox in (self.checkBoxD,
                         self.checkBoxErosion,
                         self.checkBoxY,
                         self.groupBoxMapSeries,
                         self.groupBoxTestPoint,
                         self.groupBoxTotal):
            checkBox.setChecked(False)
            checkBox.setEnabled(False)
        self.outputTab.setDirty(True)

    def configSelectetParameter(self, modelIndex):
        self.pushButtonParameter.setText(qt_to_str(modelIndex.data(Qt.DisplayRole)))


    def setCheckBox(self, checkBox, bval):
        checkBox.setEnabled(bval)

    def configureGroupBoxes(self, bval=True):
        
        def get_after(s, ch):
            parts = str(s).split(ch, 1)
            if len(parts) >= 2:
                return parts[1]
            else:
                return ''

        selectedParameter = self.pushButtonParameter.text()
        parameterList = self.outputTab.getCurrentTupleByTrivialName(selectedParameter)
        if parameterList:
            try:
                self.groupBoxMapSeries.setEnabled(False)
                groupBoxFlag = False
                var = parameterList[self.outputTab.YEARLY].strip().replace(" ", "")
                bval = qt_to_bool(get_after(var, '='))
                self.setCheckBox(self.checkBoxY, bval)
                if bval:
                    groupBoxFlag = True

                var = parameterList[self.outputTab.DAILY].strip().replace(" ", "")
                bval = qt_to_bool(get_after(var, '='))
                self.setCheckBox(self.checkBoxD, bval)
                if bval:
                    groupBoxFlag = True

                var = parameterList[self.outputTab.EROSION].strip().replace(" ", "")
                bval = qt_to_bool(get_after(var, '='))
                self.setCheckBox(self.checkBoxErosion, bval)
                if bval:
                    groupBoxFlag = True
                
                if groupBoxFlag:
                    self.setCheckBox(self.groupBoxMapSeries, True)

                var = parameterList[self.outputTab.T].strip().replace(" ", "")
                bval = qt_to_bool(get_after(var, '='))
                self.setCheckBox(self.groupBoxTotal, bval)

                var = parameterList[self.outputTab.TP].strip().replace(" ", "")
                bval = qt_to_bool(get_after(var, '='))
                self.setCheckBox(self.groupBoxTestPoint, bval)

            except (IndexError) as e:
                DebugAndLog.writeLog(str(e), str(parameterList), "in: configureGroupBoxes", __name__)

    def setGroupBoxtitles(self, a_list):
        for index, groupBox in enumerate(self.listGrouBox):
            groupBox.setTitle(a_list[index])

    def getDirContent(self, filter, folder=""):
        fileNames = []
        file_prefix = ""
        for eachTuple in self.outputTab.generateReportVarList():
            if self.pushButtonParameter.text() in eachTuple:
                self.path =  self.outputTab.parent.getScenarioPath() +  "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + folder
                s = eachTuple[1] + filter
                file_prefix = eachTuple[1] + str(filter).replace("*", "")
                DebugAndLog.writeLog(__name__, "Path:", str(self.path), "Parameter name: ", self.pushButtonParameter.text(), "Filter: ", s, "Prefix: ", file_prefix)
                for i in QDir(self.path).entryInfoList([ s ], QDir.Files):
                    fileNames.append(i.filePath())
                break
        return (fileNames, file_prefix)

    def openTimeSeriesTotal(self, bval):
        print(self.openTimeSeriesTotal.__name__)
        DebugAndLog.writeLog( __name__, self.openTimeSeriesTotal.__name__)
        fileName = ""
        (fileNames, file_prefix) = self.getDirContent("_t.out.tss", "/Outputs")
        if len(fileNames) > 0 :
            fileName = fileNames[0]
            self.runAguila_single(fileName)
        else:
            self.fileNotFoundMessage(fileName)

    def openTimeSeriesTestPoint(self, bval):
        fileName = ""
        DebugAndLog.writeLog( __name__, self.openTimeSeriesTestPoint.__name__)
        (fileNames, file_prefix) = self.getDirContent("_p.out.tss", "/Outputs")
        if len(fileNames) > 0 :
            fileName = fileNames[0]
            self.runAguila_single(fileName)
        else:
            self.fileNotFoundMessage(fileName)

    def openMapSeries(self, bval):
        error = "###"
        DebugAndLog.writeLog( "Start", __name__, self.openMapSeries.__name__)
        ok = True
        if self.checkBoxY.isChecked():
            DebugAndLog.writeLog( "checkBoxY isChecked")
            (fileNames, file_prefix) = self.getDirContent("Y*", "/Outputs")
            if len(fileNames) > 0:
                self.runAguila(fileNames, file_prefix)
            else:
                error += "checkBoxY "
                ok = False

        if self.checkBoxD.isChecked():
            DebugAndLog.writeLog( "checkBoxD isChecked")
            (fileNames, file_prefix) = self.getDirContent("D*", "/Outputs")
            if len(fileNames) > 0:
                self.runAguila(fileNames, file_prefix)
            else:
                error += " checkBoxD"
                ok = False

        if self.checkBoxErosion.isChecked():
            DebugAndLog.writeLog( "checkBoxErosion isChecked")
            (fileNames, file_prefix) = self.getDirContent("E*", "/Outputs")
            if len(fileNames) > 0:
                self.runAguila(fileNames, file_prefix)
            else:
                error += " Erosion"
                ok = False

        if not ok:
            DebugAndLog.writeLog( "some error in checkBox stuff: {0}".format(error))
            self.fileNotFoundMessage()
        DebugAndLog.writeLog( "End", __name__, self.openMapSeries.__name__)


    def runAguila_single(self, fileName):
        DebugAndLog.writeLog( __name__, self.runAguila_single.__name__)
        try:
            aguila = self.outputTab.parent.profile.listFiles[GLOBAL_VAR.AGUILA]
            if not os.path.exists(aguila):
                self.aguilaNotFoundMessage()
                return

            p = QProcess()
            p.startDetached(self.outputTab.parent.profile.listFiles[GLOBAL_VAR.AGUILA], [ fileName ])
        except IOError as e:
            print(str(e))
            self.fileNotFoundMessage(str(e))

    def runAguila_Erosio(self, fileNames, file_prefix):
        a_list = []
        for file in fileNames:
            suffix = str(QFileInfo(file).suffix())
            if suffix.isdigit():
                a_list.append(int(suffix))

#        for index, element in enumerate(a_list):
#            s_index = str(index).rjust(3, "0")
#            new_file_name = "{0}{1}.{2}".format(file_prefix, "000",s_index )
#             QFile(element).rename()

    def runAguila(self, fileNames, file_prefix):
        DebugAndLog.writeLog( __name__, self.runAguila.__name__)
        for file in fileNames:
            if str(QFileInfo(file).suffix()).isdigit():
                aguila = self.outputTab.parent.profile.listFiles[GLOBAL_VAR.AGUILA]
                if not os.path.exists(aguila):
                    self.aguilaNotFoundMessage()
                    return

                range_str = str("[0,{0}]").format(self.outputTab.parent.getCurrentTabByName("managementTab")._spinBoxTimesteps.value())
                argument_list = [aguila, "--timesteps", range_str, str(file_prefix)]
                Popen(argument_list,  cwd=str(self.path))

                break
            
    def aguilaNotFoundMessage(self):
        QMessageBox.question(self,
                             "Error open Aguila",
                             "Could not open Aguila\n"\
                             "Please check your PCRaster Settings " )

    def fileNotFoundMessage(self, fileName="\"No filename\""):
        QMessageBox.question(self,
                             "Error open file",
                             "Could not open %s\n"\
                             "are you sure you already run the model ?" % fileName)

    def getSelectedParameters(self):
        return (self.groupBoxTestPoint.isChecked(),
                self.groupBoxTotal.isChecked(),
                self.groupBoxMapSeries.isChecked(),
                self.checkBoxErosion.isChecked(),
                self.checkBoxY.isChecked(),
                self.checkBoxD.isChecked())

    def noParameter(self):
        raise NotImplementedError("HMMMMM")

    def noCheckBoxSelected(self, cb1, cb2):
        for c in (cb1, cb2):
            c.setStyleSheet(Styles().checkBoxRed)

def show_error(msg, icon, details=''):
    '''
    Show an error message box
    '''
    widget = QWidget()
    err_box = QMessageBox(widget)
    err_box.setIcon(icon)
    err_box.setText(msg)
    err_box.setWindowTitle('Error')
    err_box.setDetailedText('The details are as follow:\n' + details)
    err_box.setStandardButtons(QMessageBox.Ok)
    err_box.exec_()
