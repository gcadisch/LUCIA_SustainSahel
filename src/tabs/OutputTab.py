# -*- coding: utf-8 -*-

'''
Created on 14.05.2010

@author: jequit
'''
from __future__ import unicode_literals
import os
import imp
import xml.etree.cElementTree as ET

from PyQt5.QtCore import QFile, QDir, QRegExp
from PyQt5.QtWidgets import QWidget, QMessageBox
from src.core.utils import qt_to_str, qt_to_bool

from src.core.DebugOutput import DebugAndLog
from src.modQt.MyOutputGrid import MyOutputGrid
from src.configuration.SaveSettings import Settings
from src.lupy.report_templates import GUIReport_List
import src.globals as GLOBAL_VAR
from . import ui_OutputTab
import sys
import re

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class OutputTab(QWidget, ui_OutputTab.Ui_OutputTab):
    '''
    classdocs
    '''
    def __init__(self, profil, objectName, mainWindow, parent = None):
        '''
        This tab handles the output of lucia, gegerated by pcraster.
        the user can click one or both checkboxes. Each checkbox will
        write an line in the lucia.txt file which will gerate the maps
        for this parameter.
        The parameter list will be generated from lucia.txt file searching for the
        line "GUIReport=(VarName, FileName, TrivialName, ExpertFlag)
        The trivialName will be shown in the Combobox if ExpertFlag is ONE the
        parameter will only selectable when the CheckBoxExperts in this Tab is checked
        While parsing the file, the Row in which the line is found will be stored as well to
        write the line on the right place
        '''
        super(OutputTab, self).__init__(parent)
        self.setupUi(self)
        self.setObjectName(objectName)

        self.OUTPUT_VAR_NAME,\
        self.OUTPUT_FILE_NAME,\
        self.OUTPUT_TRIVIAL_NAME,\
        self.YEARLY,\
        self.DAILY,\
        self.TP,\
        self.T,\
        self.EROSION,\
        self.GROUP=list(range(9))

        self.parent = mainWindow
        self.completeGUIReportList = []
        self.listOutputGrid = []
        
        self.rep_temp_loc_imp = None
        
        try:
            in_path = os.path.join(str(self.parent.currentMapsPath.path()), 'report_templates.py')
            self.rep_temp_loc_imp = imp.load_source('GUIReport_List', in_path)
            print("run version of report_templates in " + in_path)
        except (ImportError, IOError) as e:
            pass
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                print(str(trc).strip('\n'))

        # self.outputTab.generateReportVarList(lucia_file_decoded)
        # self.outputTab.getTrivialNames(lucia_file_decoded)
        repotList = self.generateReportVarList()
        paraList = self.getTrivialNames()

        self.groupBoxErosion.hide()

        outputGrid_1 = MyOutputGrid(self, "outputGrid_1", repotList, paraList)
        outputGrid_1.setGroupBoxtitles(["Parameter", "Test point time series", "Total time series", "Map series"])
        self.listOutputGrid.append(outputGrid_1)
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_2", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_3", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_4", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_5", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_6", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_7", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_8", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_9", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_10", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_11", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_12", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_13", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_14", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_15", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_16", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_17", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_18", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_19", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_20", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_21", repotList, paraList))
        self.listOutputGrid.append(MyOutputGrid(self, "outputGrid_22", repotList, paraList))

        offset = self.gridLayoutParameters.rowCount()
        for row, grid in enumerate(self.listOutputGrid):
            for column, box in enumerate(grid.getGroupBoxes()):
                self.gridLayoutParameters.addWidget(box, row + offset, column)

        try:
            self.restore()
        except KeyError as e:
            DebugAndLog.writeLog(str(e), __name__, "restore")
        self.dirty = False
        self.pushButtonDeleteMapSeries.clicked.connect(self.deleteAllMapSeries)


    def deleteAllMapSeries(self, bool):
        replay = QMessageBox.question(self,
                             "Delete all older map series",
                             '''Do you really want to delete all map series for scenario:\n%s''' % self.parent.currentScenarioName,
                             QMessageBox.Yes, QMessageBox.No)
        if replay == QMessageBox.Yes:
            d = QDir(self.parent.currentScenarioDir.path() + "/maps" + "/Outputs" )
            for f in d.entryList(QDir.Files):
                if re.search("\.[0-9]{1,3}$", f) is not None or f.endswith("tss") :
                    try:
                        QFile().remove(d.path() + "/" + f)
                    except IOError as e:
                        DebugAndLog.writeLog(str(e),str(d.path() + "/" + str(f)))
        else:
            print("OK")

    def saveMe(self):
        DebugAndLog().dBug( "saveMe", __name__)
        return self.save()

    def getAlreadySelectedParameters(self):
        list = [str(text.pushButtonParameter.text()) for text in self.listOutputGrid]
        return list

    def getReportListColumnByIndex(self, index):
        ''' get list of "index" '''
        newList = []
        try:
            for item in self.generateReportVarList():
                newList.append(item[index])
        except TypeError:
            DebugAndLog().dBug( "TypeError OuputTab getReport", __name__)
        return newList

    def getTrivialNames(self, lucia_decoded_file=None):
        ''' get all the trivalNames out of the list '''
        newList = []
        try:
            for item in self.generateReportVarList():
                newList.append(item[self.OUTPUT_TRIVIAL_NAME])
        except TypeError:
            DebugAndLog().dBug( "TypeError OuputTab getTrivialNames", __name__)
        return newList

    def getCurrentTupleByTrivialName(self, trivialName):
        for item in self.generateReportVarList():
            if trivialName in item:
                return item

    def getReportListFromTo(self, columnStart, columnStop):
        pass

    def generateReportVarList(self):
        if self.rep_temp_loc_imp is not None:
            return self.rep_temp_loc_imp.GUIReport_List()
        else:
            return GUIReport_List()

    def isDirty(self):
        return self.dirty

    def setDirty(self, bool):
        self.dirty = True

    def getReportDict(self):
        lineDict = {}
        for grid in self.listOutputGrid:
            guiReportLine = self.getCurrentTupleByTrivialName(grid.pushButtonParameter.text())
            if guiReportLine:
                newLines = u""
                if grid.groupBoxTestPoint.isChecked():
                    newLines = unicode(self.getTimeSeriesTestPointLine(guiReportLine))
                if grid.groupBoxTotal.isChecked():
                    newLines += unicode(self.getTimeSeriesTotalLine(guiReportLine))
                if grid.groupBoxMapSeries.isChecked():
                    if grid.checkBoxY.isChecked():
                        newLines += unicode(self.getMapSeriesLine(guiReportLine, "(repyearly)", "Y"))
                    if grid.checkBoxD.isChecked():
                        newLines += unicode(self.getMapSeriesLine(guiReportLine, "", "D"))
                    if grid.checkBoxErosion.isChecked():
                        newLines += unicode(self.getMapSeriesLine(guiReportLine, "(erosion)", "E"))
                lineDict[unicode(grid.pushButtonParameter.text())] = newLines
        return lineDict

    def getReportXMLExport(self, groupNames):
        lineDict = {}
        groupNameList =  [x.upper() for x in groupNames]
        for grid in self.listOutputGrid:
            guiReportLine = self.getCurrentTupleByTrivialName(grid.pushButtonParameter.text())
            if guiReportLine:
                groupName = guiReportLine[self.GROUP].split('=')[1].upper()
                if groupName.upper() in groupNameList:
                    newLine = { "parameter_name" : guiReportLine[self.OUTPUT_VAR_NAME], "outfile_name": guiReportLine[self.OUTPUT_FILE_NAME], "T": "False",  "TP": "False",  "D": "False",  "Y": "False",  "EROSION": "False"}
                    if grid.groupBoxTestPoint.isChecked():
                        newLine["TP"]                = "True"
                    if grid.groupBoxTotal.isChecked():
                        newLine["T"]                = "True"
                    if grid.groupBoxMapSeries.isChecked():
                        if grid.checkBoxY.isChecked():
                            newLine["Y"]                = "True"
                        if grid.checkBoxD.isChecked():
                            newLine["D"]                = "True"
                        if grid.checkBoxErosion.isChecked():
                            newLine["EROSION"]                = "True"
                    lineDict[unicode(grid.pushButtonParameter.text())] = newLine
        return lineDict

    def createLookUpTable(self, valueDict=0):
        ok = True

        fileName = str(os.path.join(str(self.parent.currentScenarioDir.path()),  GLOBAL_VAR.SCENARIO_MAP_FOLDER, GLOBAL_VAR.GUI_REPORT_FILE))
        self.createXML(self.getReportXMLExport(['Hydro', 'soil', 'Plant', 'som']), fileName)
        fileName = str(os.path.join(str(self.parent.currentScenarioDir.path()),  GLOBAL_VAR.SCENARIO_MAP_FOLDER, GLOBAL_VAR.GUI_REPORT_CHOICE_FILE))
        self.createXML(self.getReportXMLExport(["choice"]), fileName)
#         with open(str(os.path.join(str(self.parent.currentScenarioDir.path()),  GLOBAL_VAR.SCENARIO_MAP_FOLDER, "GUIReport.txt")), 'w') as target:
#             for button, line in lineDict.items():
#                 target.write(line)
    #        writeGUIReportLine(unicode(button), unicode(line), unicode(luciaFile.fileName()))
    #            self.writeLine(button, line, luciaFile)
        return ok

    def createXML(self, elementList, fileName):
        root = ET.Element("GUIReports")
        root.set("VERSION", "1.0")

        doc = ET.SubElement(root, "ReportList")

        for button, element in elementList.items():
            e = ET.SubElement(doc, "report")
            e.set("parameter_name", element["parameter_name"] )
            e.set("outfile_name", element["outfile_name"] )
            e.set("T",  element["T"])
            e.set("TP", element["TP"])
            e.set("Y",  element["Y"])
            e.set("D",  element["D"])
            e.set("EROSION",  element["EROSION"])
        t = ET.ElementTree(root)
        t.write(fileName, "utf-8", xml_declaration="1", default_namespace=None, method="xml")

    def writeLine(self, name, newLine, _luciaFile):
        raise NotImplementedError

    def getTimeSeriesTestPointLine(self, dataSet):
        return "report " + dataSet[self.OUTPUT_FILE_NAME] + "_p.out=timeoutput(TestPoints," + dataSet[self.OUTPUT_VAR_NAME] + ");\n";

    def getTimeSeriesTotalLine(self, dataSet):
        return "report " + dataSet[self.OUTPUT_FILE_NAME] + "_t.out=timeoutput(outflow.map," + dataSet[self.OUTPUT_VAR_NAME] + ");\n";

    def getMapSeriesLine(self, dataSet, mapSetType="", identifier=""):
        return  "report " + mapSetType + " " + dataSet[self.OUTPUT_FILE_NAME] + identifier + "=" + dataSet[self.OUTPUT_VAR_NAME] + ";\n";

    def save(self):
        DebugAndLog().dBug( __name__, ".save()")
        listElementStrings = []
        successfullSaved = True
        #this function removes all entries in the xml-file
        # assigned to this tab
        try:
            Settings.clearTabData(self.objectName(), self.parent.getScenarioSettingsFile())
            # saveString contains only the landuseObject- XMLElements
            saveString = ''
            for grid in self.listOutputGrid:
                saveString = ""
                saveString += "<grid name=\"" + grid.objectName() + "\" "
                saveString += grid.groupBoxTestPoint.objectName() + "=\"" + str(grid.groupBoxTestPoint.isChecked()) + "\" "
                saveString += grid.groupBoxTotal.objectName() + "=\"" + str(grid.groupBoxTotal.isChecked()) + "\" "
                saveString += grid.groupBoxMapSeries.objectName() + "=\"" + str(grid.groupBoxMapSeries.isChecked()) + "\" "

                saveString += grid.checkBoxD.objectName() + "=\"" + str(grid.checkBoxD.isChecked()) + "\" "
                saveString += grid.checkBoxY.objectName() + "=\"" + str(grid.checkBoxY.isChecked()) + "\" "
                saveString += grid.checkBoxErosion.objectName() + "=\"" + str(grid.checkBoxErosion.isChecked()) + "\" "

                saveString += grid.pushButtonParameter.objectName() + "=\"" + qt_to_str(grid.pushButtonParameter.text()) + "\" "
                
                saveString += grid.pushButtonParameter.objectName() + "ToolTip=\"" + qt_to_str(grid.pushButtonParameter.toolTip()) + "\" "
                
                saveString += "/>\n"
                listElementStrings.append(saveString)
            successfullSaved = Settings.saveTabData(self.objectName(), self.parent.getScenarioSettingsFile(), listElementStrings)
            if successfullSaved:
                self.dirty = False
        except(IOError) as e:
            print(__name__, str(e))
            return False
        return successfullSaved

    def restore(self):
        scenarioValues = Settings.readTabData("grid", self.parent.getScenarioSettingsFile())
        for dic in scenarioValues:
            for grid in self.listOutputGrid:
                if dic['name'] == grid.objectName():
                    #this must restored at first. Otherwise the grid.configureGroupBoxes()
                    #function will fail
                    grid.pushButtonParameter.setText(qt_to_str(dic[str(grid.pushButtonParameter.objectName())]))

                    if str(grid.pushButtonParameter.objectName() + "ToolTip") in dic:
                        toolTip = qt_to_str(dic[str(grid.pushButtonParameter.objectName())])
                    else:
                        toolTip = ""
                    
#                     try:
#                         toolTip = qt_to_str(dic[str(grid.pushButtonParameter.objectName() + "ToolTip")])
#                     except AttributeError:
#                         toolTip = ""

                    grid.pushButtonParameter.setToolTip(toolTip)

                    grid.groupBoxTestPoint.setChecked(qt_to_bool(dic[str(grid.groupBoxTestPoint.objectName())]))
                    grid.pushButtonTestPoint.setEnabled(qt_to_bool(dic[str(grid.groupBoxTestPoint.objectName())]))

                    grid.groupBoxTotal.setChecked(qt_to_bool(dic[str(grid.groupBoxTotal.objectName())]))
                    grid.pushButtonTotal.setEnabled(qt_to_bool(dic[str(grid.groupBoxTotal.objectName())]))

                    grid.groupBoxMapSeries.setChecked(qt_to_bool(dic[str(grid.groupBoxMapSeries.objectName())]))
                    grid.pushButtonMapSeries.setEnabled(qt_to_bool(dic[str(grid.groupBoxMapSeries.objectName())]))

                    grid.checkBoxD.setChecked(qt_to_bool(dic[str(grid.checkBoxD.objectName())]))
                    grid.checkBoxY.setChecked(qt_to_bool(dic[str(grid.checkBoxY.objectName())]))
                    grid.checkBoxErosion.setChecked(qt_to_bool(dic[str(grid.checkBoxErosion.objectName())]))

                    grid.configureGroupBoxes()
                    break
