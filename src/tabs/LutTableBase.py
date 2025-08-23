# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import re
import os

import numpy as np
from PyQt5.QtWidgets import QWidget, QMenu, QApplication, QMessageBox, QFileDialog
from PyQt5.QtGui import QCursor
from PyQt5.Qt import Qt, QTableWidgetItem
from src.core.utils import qt_to_str, ModelValue

from . import ui_LutGenBase
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

kLUT_FILE_NAME = "file_one.lutgen"
kBACKUP_STACK_SIZE = 50

VERTICAL_HEADER_TOOLTIP = ["BASECLASS TT should never used"]
HORIZONTAL_HEADER_TOOLTIP = ["BASECLASS TT should never used"]

class LutTableBase(QWidget, ui_LutGenBase.Ui_LutGenBase):
    def __init__(self, mainWindow, lutName, parent=None):
        super(LutTableBase, self).__init__(parent)
        self.setupUi(self)
        self.dirty = False
        self.mainWindow = mainWindow

        self.spinBoxHouseHold.hide()
        self.labelHouseHold.hide()

        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tableWidget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tableWidget.customContextMenuRequested.connect(self.showCustomContextMenu)
        styleSheet = ["QHeaderView::section {",
                     "background-color: lightblue;}"]

        self.tableWidget.horizontalHeader().setStyleSheet(" ".join(styleSheet))

        self.lutName = lutName

        self.customContextItem = None

        self.initUndo()

        self.pushButtonClipboard.clicked.connect(self.parse_clipboard)
        self.pushButtonUndo.clicked.connect(self.undoChanges)
        self.pushButtonLoadLUT.clicked.connect(self.load_from_file)
        self.pushButtonUndo.setEnabled(False)
        
        self.maskItemChangedEvent = False


    def getHeaderOffset(self):
        return 0

    def load_from_file(self):
        QMessageBox.warning(QWidget(), "Information", "The data will not be checked to see if it is in the correct range.\nThe program assumes that the input format is correct.\nPlease press cancel in the next dialog if you are not sure.")#, buttons=QMessageBox_Ok, defaultButton=QMessageBox_Ok)
        lut_file = QFileDialog.getOpenFileName(self,
                                               "Select a lookup table file",
                                               self.mainWindow.currentScenarioDir.path(),
                                               "Lookup Table (*.lut)")
        lut_file = lut_file[0]
        if os.path.exists(lut_file):
            self.restore_from_lut(lut_file)

    def addExplanationText(self, groupBoxText, explanationText):
        self.groupBox.setTitle(groupBoxText)
        self.label.setText(explanationText)


    def showCustomContextMenu(self, pos):
        menu = QMenu(self)
        menu.addAction(u"Insert").triggered.connect(self.parse_clipboard)
        a = menu.addAction(u"Undo")
        if len(self.backUpList) == 0:
            a.setEnabled(False)
        else:
            a.triggered.connect(self.undoChanges)

        self.customContextItem = self.tableWidget.itemAt(pos)
        if self.customContextItem:
            menu.popup(QCursor.pos())

    def cleanString(self, aString):
        #http://stackoverflow.com/questions/1059559/python-strings-split-with-multiple-delimiters
        l = []
        try:
            l = filter(None, re.split("[, :;\'\"\n\t]+", aString))
        except TypeError:
            pass
        return l

    def parse_clipboard(self):
        if not self.customContextItem:
            self.customContextItem = self.tableWidget.currentItem()
            if not self.customContextItem:
                QMessageBox.information(self, "Select cell", "please select a cell !")
                self.customContextItem = None
                return

        cb = QApplication.clipboard()
        self.cleanString(cb.text())
        stringList = self.cleanString(cb.text())
        if len(list(stringList)) > 0:
            self.processData(stringList)
        else:
            QMessageBox.information(self, "No Data found", "no data to insert found ...")
            self.customContextItem = None

    def processData(self, stringList):
        errorString = ""
        aList = None
        while True:
            try:
                aList =  [int(stringList[i[0]]) for i in enumerate(stringList)]
                break;
            except ValueError:
                errorString =  str("Cannot convert \nvalue: \"{0}\" \nat index: {1}\nto integer".format( i[1], i[0] + 1 ))
                try:
                    aList = [float(stringList[i[0]]) for i in enumerate(stringList)]
                except ValueError:
                    errorString += str("and cannot convert \nvalue: \"{0}\" \nat index: {1}\nto float ...".format( i[1], i[0] + 1 ))
            finally:
                break
        if not aList:
            QMessageBox.information(self, "Invalid Data found", "The data you are trying to insert is invalid.\n{0}".format(errorString))
            return

        self.insertClipboardData(aList)

    def insertClipboardData(self, aList):
        rowMax = self.tableWidget.rowCount()
        rowStart = self.customContextItem.row()
        self.setDirty()

        self.saveCurrentState()

        index = 0
        for i in range(rowStart, rowMax):
            if len(aList) >= index:
                #self.tableWidget.item(i, self.customContextItem.column()).setData(Qt.DisplayRole, QVarian(str("{}").format("{}".format(aList[index]))))
                self.tableWidget.item(i, self.customContextItem.column()).setData(Qt.DisplayRole, ModelValue(aList[index]))

                index +=1
        self.customContextItem = None

    def setDirty(self):
        self.dirty = True

    def mySetData(self, row, column, data):
        item = self.tableWidget.item(row, column)
        item.setData(Qt.DisplayRole, ModelValue(qt_to_str(data)))

    def myGetData(self, row, column):
        item = self.tableWidget.item(row, column)
        if item:
            data = qt_to_str(item.data(Qt.DisplayRole))
            if data == "":
                data = "-9999"
        else:
            data = "-9999"
        return data

    def configureTableCell(self):
        pass

    def restore_from_lut(self, file_name=None):
        if file_name == None:
            file_name = self.lutName

        self.setDirty()
        _skiprows = 1
        _usecols = list(range(1, 1 + self.tableWidget.columnCount()))
        DebugAndLog.writeLog("restore file: " , file_name,  __name__)

        ar = None
        if os.path.exists(file_name):
            for i in range(0, len(_usecols)):
                l  = _usecols[:len(_usecols) - i]
                try:
                    ar = np.loadtxt(file_name, skiprows=_skiprows, usecols=l)
                    break
                except (IndexError, ValueError) as e:
                    self.setDirty()

            try:
                np.set_printoptions(precision = 5)

                rows = self.tableWidget.rowCount()
                columns = self.tableWidget.columnCount()
                if ar != None:
                    if len(ar.shape) >= 2:
                        DebugAndLog.writeLog("LUT restore dimension size: " , file_name,  str(ar.shape))
                        (rowsArray, columnsArray) = ar.shape
                    else:
                        DebugAndLog.writeLog("LUT seems empty: " , file_name,  str(ar.shape))
                        return
                else:
                    DebugAndLog.writeLog("LUT-File not found: " , file_name)
                    return
            except (AttributeError, ValueError) as e:
                DebugAndLog.writeLog("restore failed: " , file_name,  str(e))
                QMessageBox.information(self, "Could not restore data", "The data you try to restore in LUC generator Tab is invalid or could not be found... \nFile {0}\n{1}\nPlease check this file an restart Lucia".format( self.lutName, str(e)))
                return
            try:
                rows = min(rows, rowsArray)
                columns = min(columns, columnsArray)

                for r in range(rows):
                    for c in range(columns):
                        data = ar[r][c]
                        item = self.tableWidget.item(r, c)
                        if not item:
                            item = QTableWidgetItem()
                            self.tableWidget.setItem(r, c, item)
                        self.mySetData(r, c, data)

            except (IndexError) as e:
                QMessageBox.information(self, "Invalid Data found", "The data you try to restore is invalid ... \nRow {0}\nColumn: {1} is has error {2}".format( r, c, str(e)))

    def onItemChanged(self):
        if self.maskItemChangedEvent:
            return
        self.setDirty()
        self.saveCurrentState()

    def restore(self):
        self.configureTableCell()
        try:
            for row in range(self.tableWidget.rowCount()):
                for column in range(self.tableWidget.columnCount()):
                    self.mySetData(row, column, "-9999")

            for row in range(self.tableWidget.rowCount()):
                rows_list = Settings.readTabData(self.tabName + str(row), self.mainWindow.getScenarioSettingsFile())
                for row_dict in rows_list:
                    for column in range(self.tableWidget.columnCount()):
                        name = ""
                        if column < len(self.parameterList):
                            name = self.parameterList[column].getParaName()
                        else:
                            s = qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)).strip()
                            s = s.replace("\n", "")
                            s = s.replace(" ", "")
                            name = "DYN PARAMETER {}".format(s)
                        if name == "":
                            name = "KEIN NAME"
                        if "column_{0}".format(column) in row_dict:
                            data = row_dict["column_{0}".format(column)]
                            self.mySetData(row, column, data)
                        else:
                            self.mySetData(row, column, "-9999")
        except (KeyError) as e:
            DebugAndLog.writeLog("restore {0} error: {1}".format(self.tabName, str(e)))

        self.tableWidget.itemChanged.connect(self.onItemChanged)

    def getHorizontalHeaderItem(self, column):
        name = '{}'.format(qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)))
        name = ''.join(name.split())
        return name

    def getVerticalHeaderItem(self, row):
        name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
        name = ''.join(name.split())
        return name


    def save(self):
        try:
            successfullSaved = None
            Settings.clearTabData(self.tabName, self.mainWindow.getScenarioSettingsFile())
            listElementStrings = []
            if hasattr(self, "saveSpecificTabValues"):
                listElementStrings.append(self.saveSpecificTabValues())

            for row in range(self.tableWidget.rowCount()):
                # saveString contains only the landuseObject- XMLElements
                saveString = ''
                row_name = self.getVerticalHeaderItem(row)

                saveString += "<" + self.tabName + str(row)  + " "  + "nameRow=\"{}\" ".format(row_name)
                for column in range(self.tableWidget.columnCount()):
                    column_n = self.getHorizontalHeaderItem(column)
                    column_name =  "column_{}".format(column)
                    value = self.myGetData(row, column)
                    if value == "":
                        value = "-9999"
                    saveString += column_name + "=\"" + value + "\" " + "nameColumn=\"{}\" ".format(column_n)
                saveString += " />" #close objects
                listElementStrings.append(saveString)
            successfullSaved = Settings.saveTabData(self.tabName, self.mainWindow.getScenarioSettingsFile(), listElementStrings)
            if successfullSaved:
                self.dirty = False
        except ValueError as e:
            successfullSaved = False

        return successfullSaved
        
    def saveMe(self):
        flag = False
        flag = self.save()
        flag = self.generateLUT()
        if flag:
            self.dirty = False
        return flag

    def createLookUpTable(self, a_dict=None):
        return self.generateLUT()

    def generateLUT(self):
        lRow = []
        lColumn = []
        header_with_name = []
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()

        # generate a list with all parameter Names
        # this is for debug output inside the lut
        if self.mainWindow.lookUpFlag():
            header_with_name.append(unicode("None"))
            for column in range(columns):
                item = self.tableWidget.horizontalHeaderItem(column)
                s = qt_to_str(item.data(Qt.DisplayRole))
                header_with_name.append(str(s))

            lRow.append(header_with_name)

        l = [str(k) for k in range(1, columns + 1)]
        l.insert(0, "-9")
        lRow.append(l)
        try:
            for r in range(rows):
                lColumn = []
                lColumn.append(str("{0}".format(r + 1)))
                for c in range(columns):
                    s = str(self.myGetData(r, c).replace(",", "."))
                    lColumn.append(s)

                lRow.append(lColumn)
        except (IndexError)  as e:
            QMessageBox.information(self, "Invalid Data found", "The data you try to save is invalid ... \nRow {0}\nColumn: {1} is has error {2}".format( r, c, str(e)))
            return False

        num_array = np.array(lRow, dtype=unicode)
        fmt_str = str('%{0}s'.format(len(l)))
        np.savetxt( self.lutName, num_array, fmt=fmt_str )
        return True

    def getCurrentItems(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()

        lColumns = []
        for c in range(columns):
            lRows = []
            for r in range(rows):
                lRows.append(self.tableWidget.item(r, c).data(Qt.DisplayRole))
#                 print("PACK C{} -- R{} Value {}".format(c , r, self.tableWidget.item(r, c).data(Qt.DisplayRole)))
            lColumns.append(lRows)
        return lColumns

    def saveCurrentState(self):
        # if list stack ist kBACKUP_STACK_SIZE remove the oldest item
        # first in last out
        if len(self.backUpList) > kBACKUP_STACK_SIZE:
            self.backUpList.pop()
        #add all items to the beginning of the list
        new_list = self.getCurrentItems()
        for i in new_list:
            if not i == []:
                self.backUpList.insert(0, new_list)
                break

        if len(self.backUpList) != 0:
            self.pushButtonUndo.setEnabled(True)


    def undoChanges(self):
        #get the last added item
        if len(self.backUpList) == 0:
            self.pushButtonUndo.setEnabled(False)
            return
        self.setDirty()
        currentList = self.backUpList.pop(0)
        if len(self.backUpList) == 0:
            self.pushButtonUndo.setEnabled(False)
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        try:
            self.tableWidget.blockSignals(True)
            lenColumns = len(currentList)
            if lenColumns != columns:
                self.tableWidget.setColumnCount(max(lenColumns, columns))

            for c in range(columns):
                for r in range(len(currentList[c])):
                    if len(currentList[c]) != rows:
                        self.tableWidget.setRowCount(max(len(currentList[c]), rows))

                    data = currentList[c][r]
                    item = self.tableWidget.item(r, c)
                    if not item:
                        item = QTableWidgetItem()
                        self.tableWidget.setItem(r, c, item)
                    item.setData(Qt.DisplayRole, data)
        except IOError:
            pass
        finally:
            self.tableWidget.blockSignals(False)

    def initUndo(self):
        self.backUpList = []

    def setTableHeader(self, orientation, a_list):
        toolTipList = self.getToolTipList(orientation)
        for index, text in enumerate(a_list):
            item = QTableWidgetItem(text)
            toolTip = toolTipList[-1]
            if index < len(toolTipList):
                toolTip = toolTipList[index]

            item.setToolTip(toolTip)
            if orientation == "vertical":
                self.tableWidget.setVerticalHeaderItem(index, item)

            elif orientation == "horizontal":
                self.tableWidget.setHorizontalHeaderItem(index, item)
            else:
                raise ValueError("set orientation vertical or horizontal")

    def getToolTipList(self, orientation):
        raise NotImplementedError("Implement tooltips in inheriting class")

    def initItems(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()

        self.maskItemChangedEvent = True

        for c in range(columns):
            for r in range(rows):
                if not self.tableWidget.item(r, c):
                    self.tableWidget.setItem(r, c, QTableWidgetItem())

        self.maskItemChangedEvent = False
        
        self.configureTableCell()

    def initColumns(self, _H_headerList):
        if _H_headerList:
            self.setMyColumnCount(len(_H_headerList), _H_headerList )

    def initRows(self, _V_headerList):
        if _V_headerList:
            self.setMyRowCount(len(_V_headerList), _V_headerList)

    def setMyRowCount(self, count, headerList=None, save_current_state=True):
        if save_current_state:
            self.saveCurrentState()
        self.tableWidget.setRowCount(count)
        if headerList:
             self.setTableHeader("vertical", headerList)
        self.initItems()

    def setMyColumnCount(self, count, headerList=None):
        self.saveCurrentState()
        self.tableWidget.setColumnCount(count)
        if headerList:
            self.setTableHeader("horizontal", headerList)
        self.initItems()

    def isDirty(self):
        return self.dirty

    def increment(self, name):
        name += 1
        return name


class LuGenParameter(object):
    def __init__(self, paraName="",  rowIndex=-1, columnIndex=-1, header="", theRange=(0.0, 1.0), toolTip="", isDouble=False, decimals=2, singleStepSize=0.01):
        self._toolTip = toolTip
        self._range = theRange
        self._header = header
        self._columnIndex = columnIndex
        self._rowIndex = rowIndex
        self._isDouble = isDouble
        self._decimals = decimals
        self._stepSize = singleStepSize
        self.paraName = paraName

    def getParaName(self):
        return self.paraName

    def getDecimals(self):
        return self._decimals

    def getSingleStepSize(self):
        return self._stepSize

    def getIsDouble(self):
        return self._isDouble

    def getRowIndex(self):
        return self._rowIndex

    def getColumnIndex(self):
        return self._columnIndex

    def getToolTip(self):
        return self._toolTip

    def getRange(self):
        return self._range

    def setRange(self, newRange):
        self._range = newRange

    def getHeader(self):
        return self._header
