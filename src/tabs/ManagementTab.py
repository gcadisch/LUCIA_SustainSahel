from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QMessageBox, QHeaderView, QMenu, QToolTip
from PyQt5.QtCore import QDate, QEvent
from PyQt5.QtGui import QCursor
from PyQt5.Qt import Qt
from src.core.utils import qt_to_float, qt_to_str, ModelValue
# from globals.landuse import PARA_CUTTREEDAY


import math
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.utils import qt_to_int, qt_to_unicode
import numpy
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.DebugOutput import DebugAndLog
from src.configuration.SaveSettings import Settings
from . import ui_ManagementTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str



class Management(QWidget, ui_ManagementTab.Ui_ManagementTab):

# InitTab ist now called Management
    def __init__(self, mainWindow, parent=None):
        super(Management, self).__init__(parent)
        self.setupUi(self)
        self.lut = "management.lut"
        self.parent = mainWindow
        self.dirty = False
        self.groupBox.setTitle("Management options")
        self.labelDescribeText.setText("Please tick boxes for annual plants and vegetation present before the simulation starts.\nAlso tick those land uses ploughed or where fertiliser, manure, water are applied (this will activate the resp tabs).\nTwo planting days can be specified, whereby the second crop may differ from the first. If this is the case, specify ID of the second crop.\nDetermine day of slashing in case of LUC from perennials to any other land cover.")
        self.initSpinBoxes()
        self.setMouseTracking(True)
        self.tableView.setContextMenuPolicy(Qt.CustomContextMenu)
        self.landuseModel = None

        self.setObjectName("managementTab")
        self.restore()

        self.radioButton.toggled.connect(self.convertDegreeRadian)
        self.radioButton_2.toggled.connect(self.convertDegreeRadian)
        self.doubleSpinBox.valueChanged.connect(self.convertDegreeRadian)
        self._doubleSpinBoxRadians.valueChanged.connect(self.convertDegreeRadian)
        self._spinBoxTimesteps.valueChanged.connect(self.setDirty)
#       self.spinBox.valueChanged.connect(self.setDirty)
        self.tableView.customContextMenuRequested.connect(self.showCustomContextMenue)

    def showCustomContextMenue(self, pos):
        self.deactivateIndex = self.tableView.indexAt(pos)
        if self.deactivateIndex.column() in LC.DATE_TYPS:
            menu = QMenu(self)
            oneAction = menu.addAction(u"Deactivate")
            oneAction.triggered.connect(self.deactivateModelIndex)
            menu.popup(QCursor.pos())

    def deactivateModelIndex(self):
        self.tableView.model().setData(self.deactivateIndex, ModelValue("0"), Qt.EditRole)

    def resizeColumns(self):
        self.tableView.resizeColumnsToContents()


    def setModelAndDelegate(self, model, delegate):
        self.landuseModel = model
        self.tableView.setModel(model)

        self.tableView.setItemDelegate(delegate)
        for i in range(LC.WHOLE_COUNT):
            if (i not in LC.MANAGEMENT_FLAG_RANGE and (i not in LC.MANAGEMENT_PARA_RANGE)) or (i == LC.FLAGINTERCROP):
                self.tableView.hideColumn(i)
        self.tableView.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)



    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]



        model = self.tableView.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(LC.MANAGEMENT_FLAG_RANGE)
        a_list.extend(LC.MANAGEMENT_PARA_RANGE)

        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1

        fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()

            # generate a list with all parameter Names
            # this is for debug output inside the lut
            if self.parent.lookUpFlag():
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(unicode(dictModelAttr[a_list[column]][1]))
                value_list.append(header_with_name)

                for i in header_with_name:
                    if len(i) > format_count:
                        format_count = len(i)


            # write column number
            header_list.append(unicode("-9"))
            for cIndex, column in enumerate(columnRange):
                header_list.append(unicode(cIndex + 1))

            value_list.append(header_list)
            for i in header_list:
                    if len(i) > format_count:
                        format_count = len(i)



            # write values
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))

                for column in columnRange:
                    # this changes the True False values of the checkboxes
                    # to 0=False and 1=True instead of
                    # 0=False and 2=True. This is necessary fpr the lucia-skript
                    value = "ERROR"
                    if qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][1]).startswith("flag"):
                        if qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2]) == "2":
                            new_row_list.append(unicode(1))
                        else:
                            new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))
                    else:
                        if a_list[column] in LC.DATE_TYPS:
                            value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])

                            if not "1999-" in  str(value) and str(value) != "0":
                                value = "1999-{0}".format(str(value))
                                if not QDate().fromString(value, Qt.ISODate).isValid():
                                    QMessageBox.information(QWidget(),
                                            "Warning",
                                            "row: {0}- Parameter: {1} --- {2}: is not valid\nPlease check the line in \"Management tab\" and fix it.".format(row + 1, unicode(dictModelAttr[a_list[column]][1]), value),
                                            buttons=(QMessageBox.Ok),
                                            defaultButton=QMessageBox.Ok)
                            if QDate().fromString(value, Qt.ISODate).isValid():
                                if a_list[column] == LC.PARA_CUTTREEDAY and qt_to_int(model.index(row, LC.FLAGANNUAL).data(Qt.CheckStateRole)) == 2:
                                    value = "0"
                                else:
                                    date = QDate().fromString(value, Qt.ISODate)
                                    value = date.toJulianDay() - QDate(1999, 1, 1).toJulianDay() + 1
                            elif value == "deactivated":
                                value = "0"
                        else:
                            value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])
                        new_row_list.append(unicode(value))

                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)


        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))

#             if len(sensi_list) > 0:
#                 lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
#             else:
#                 numpy.savetxt(fileName, num_array, fmt=fmt_str)


            if len(sensi_list) > 0:
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1
                        break
                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False

        return lookUpTablesCreated

    def isDirty(self):
        return self.dirty

    def setDirty(self):
        self.dirty = True

    def saveMe(self):
        DebugAndLog().dBug("saveMe", __name__)
        return self.save()


    def restore(self):
        scenarioValues = Settings.readTabData(self.objectName(), self.parent.getScenarioSettingsFile())
        for dic in scenarioValues:
            for val in dic:
                if val == "timeSteps":
                    self._spinBoxTimesteps.setValue(qt_to_float(dic[val]))
                elif val == "radians":
                    self._doubleSpinBoxRadians.setValue(qt_to_float(dic[val]))
#                 elif val == "pixelsize":
#                     self.spinBox.setValue(qt_to_int(dic[val]))
        self.convertDegreeRadian()

    def getDays(self):
        return self._spinBoxTimesteps.value()


    def initSpinBoxes(self):
        self.radioButton.setChecked(True)
        self._spinBoxTimesteps.setRange(1, 365000)
        self._doubleSpinBoxRadians.setDecimals(3)
        self._doubleSpinBoxRadians.setRange(-1.571, 1.571)
        self._doubleSpinBoxRadians.setSingleStep(0.001)
        self.doubleSpinBox.setRange(-90, 90)
        self.doubleSpinBox.setDecimals(2)
        self.doubleSpinBox.setSingleStep(0.01)
        self.convertDegreeRadian()

    def convertDegreeRadian(self):
        if self.radioButton.isChecked():
            self.doubleSpinBox.setDisabled(True)
            self._doubleSpinBoxRadians.setDisabled(False)
            rad = self._doubleSpinBoxRadians.value()
            deg = rad * (180 / math.pi)
            if deg > 0:
                self.doubleSpinBox.setPrefix("N ")
            elif deg < 0:
                self.doubleSpinBox.setPrefix("S ")
            else:
                self.doubleSpinBox.setPrefix("")

            self.doubleSpinBox.setValue(round(deg, 2))
        elif self.radioButton_2.isChecked():
            self._doubleSpinBoxRadians.setDisabled(True)
            self.doubleSpinBox.setDisabled(False)
            deg = self.doubleSpinBox.value()
            if deg > 0:
                self.doubleSpinBox.setPrefix("N ")
            elif deg < 0:
                self.doubleSpinBox.setPrefix("S ")
            else:
                self.doubleSpinBox.setPrefix("")
            rad = deg * (math.pi / 180)
            self._doubleSpinBoxRadians.setValue(round(rad, 3))


    def validateSlashingDay(self):
        flag = True
        self.error_string = ""
        if not self.landuseModel:
            return
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int(self.landuseModel.index(row, LC.FLAGANNUAL).data(Qt.CheckStateRole))
            landuse = self.landuseModel.getLanduseObject()[row]
            slashingDayValue = qt_to_str(landuse.getAllModelAttributes()[LC.PARA_CUTTREEDAY][2])

            if checkBoxValue == 0:
                if QDate().fromString(slashingDayValue, Qt.ISODate).isValid():
                    j = QDate().fromString(slashingDayValue, Qt.ISODate).toJulianDay() - QDate(1999, 1, 1).toJulianDay() + 1
                    if j < 2:
                        self.error_string += "<b><tr> <td>{0}</td><td>{1}</td></tr> </b>".format(landuse.getName(), landuse.getAllModelAttributes()[LC.PARA_CUTTREEDAY][4])
                        flag = False
        #self.landuseModel.reset()
        return flag


    def event(self, event):
        if event.type() == QEvent.ToolTip:
            helpEvent = event
            tableIndex = self.tableView.indexAt(helpEvent.pos())
            if tableIndex.row() != -1 and tableIndex.column() != -1:
                if not self.validateSlashingDay():
                    self.setToolTip(" <font color='red'> please check your SlashingDay date.</font><table border='0'> <tr> <th>Line</th> <th>Parameter</th>  </tr>{0}</table> ".format(self.error_string))
                    QToolTip.showText(helpEvent.globalPos(), self.toolTip())
                else:
                    QToolTip.hideText()
                    event.ignore()

            return True
        return QWidget.event(self, event)


    def save(self):
        DebugAndLog().dBug(__name__, ".save()")
        listElementStrings = []
        successfullSaved = True
        # this function removes all entries in the xml-file
        # belonging to this tab
        try:
            Settings.clearTabData(self.objectName(), self.parent.getScenarioSettingsFile())
            # saveString contains only the landuseObject- XMLElements
            saveString = ''
            saveString += "<" + self.objectName() + " "
            saveString += "timeSteps=\"" + qt_to_str(self._spinBoxTimesteps.value()) + "\" "
            saveString += "radians=\"" + qt_to_str(self._doubleSpinBoxRadians.value()) + "\" "
#             saveString += "pixelsize=\"" + qt_to_str(self.spinBox.value()) + "\" "
            saveString += " />\n"  # close objects
            listElementStrings.append(saveString)
            successfullSaved = Settings.saveTabData(self.objectName(), self.parent.getScenarioSettingsFile(), listElementStrings)
            if successfullSaved:
                self.dirty = False
        except(IOError) as e:
            print('Error in:', __name__, str(e))
        return successfullSaved




