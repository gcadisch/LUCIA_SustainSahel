'''
Created on 23.03.2010

@author: jequit
'''
from __future__ import unicode_literals
import numpy
import os
import xml.etree.cElementTree as ET
import xml.dom.minidom as xml_dom

from PyQt5.QtWidgets import (QWidget, QTableWidgetItem, QMessageBox,
                         QItemDelegate, QLineEdit, QSpinBox,
                         QTextEdit, QComboBox, QFileDialog,
                         QDateEdit, QDoubleSpinBox, QCalendarWidget)

from PyQt5.QtCore import QDate, QModelIndex, pyqtSignal, pyqtSlot

from PyQt5.Qt import Qt
from src.core.utils import qt_to_str, qt_to_unicode, qt_to_int, qt_to_float, ModelValue

import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from . import ui_ManureTab
import sys

from pathlib import Path

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


HEADER_MANU = ("Manure-\ntype", "C\n[]", "N\n[]", "P\n[]", "K\n[]", "Lignin\n[]", "PP\n[]")

HEADERLIST = ("type", "c", "n", "p", "k", "lignin", "PP")
TYPE, C, N, P, K, LIGNIN, PP = list(range(7))
HEADERLIST_INDEX = [C, N, P, K, LIGNIN, PP]

class ManureTab(QWidget, ui_ManureTab.Ui_ManureTab):
    '''
    classdocs
    '''
    manureChanged = pyqtSignal(name='manureChanged')

    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(ManureTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "manure.lut"
        self.parent = mainWindow
        self.dictFertilTypes = {}
        self.dictManuTypes = {}
        self.setTextLabels()
        self.initTableWidgets()
        self.groupBox.hide()

        self.restore()
        self.dirty = False
        self.pushButtonAddManu.released.connect(self.addManu)
        self.pushButtonDelManu.released.connect(self.delManu)

        self.pushButtonExport.released.connect(self.exportManure)
        self.pushButtonImport.released.connect(self.importManure)

        if not self.groupBox.isHidden():
            self.fertiliserChanged(self.tableWidgetManu.item(0,0))

    def setTextLabels(self):
        self.textUnchecked = "This page is disabled until at least one land cover is fertilised or manured.\n"\
                            "Look in your current scenario:\n"\
                            "tab: \"Management\"\n"\
                            "checkbox : 'Fertilised' ? or 'Manure' ?"
        self.describetext = "Only land uses ticked in the management tab are shown here.\n"\
                            "On the left tab side, please specify name, N, P, K, lignin and condensed tannin (CT) contents of the type(s) of manure available.\n"\
                            "Note: Total polyphenol contents (if available) minus CT should be added to lignin for better resource partitioning.\n"\
                            "On the right tab side, up to 3 dates of application, the respective manure type and amounts are entered."



    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]


        model = self.landuseModel
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(LC.MANUR_DATE_TYPE_INDEX)
        a_list.extend(LC.MANUR_INTEGER_INDEX) #ammount columns
        a_list.extend(LC.MANUR_DONT_SHOW_CNPKLPP)
        a_list.sort()

        columnRange = list(range(len(a_list)))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1

        fileName = Path(str(self.parent.getScenarioPath())) / GLOBAL_VAR.SCENARIO_MAP_FOLDER / self.lut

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
            #write values
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))
                for column in columnRange:
                    manuFlag = qt_to_int(model.index(row, LC.FLAGMANURED).data(Qt.CheckStateRole))

                    if manuFlag == 0:
                        new_row_list.append(unicode(0))
                    elif manuFlag == 2:
                        check_value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])
                        if "-" in check_value and "1999-" not in check_value:
                            check_value = ("1999-")+check_value
                        if QDate().fromString(check_value, Qt.ISODate).isValid():
                            date = QDate().fromString(check_value, Qt.ISODate)
                            value = date.toJulianDay() - QDate(1999,1,1).toJulianDay() + 1
                        else:
                            value = check_value
                        new_row_list.append(unicode(str(value)))
                    elif manuFlag == 2 and a_list[column] <= LC.MANU_STOP:
                        new_row_list.append(unicode(0))
                    elif manuFlag == 2 and a_list[column] >= LC.MANU_START:
                        new_row_list.append(unicode(0))
                    else:
                        new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))
                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)
        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))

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

    def setModel(self, model):
        self.landuseModel = model
        self.delegateFertiliserView = FertiliserDelegate(self)

        for view in (self.tableViewManu,):
            view.setModel(self.landuseModel)
            view.setItemDelegate(self.delegateFertiliserView)
            view.setAlternatingRowColors(True)

        for column in range(LC.WHOLE_COUNT):
            if column < LC.MANU_START or column > LC.MANU_STOP or\
                        column in LC.MANUR_DONT_SHOW_CNPKLPP:
                self.tableViewManu.hideColumn(column)

        self.manureChanged.connect(self.hideUncheckedRows)
#         self.resizeColumns()

    def initTableWidgets(self):
        self.manuAndFertilDelegate = ManuAndFertilDelegate()
        for i in range(1,len(HEADER_MANU)):
            self.tableWidgetManu.setItemDelegateForColumn(i, self.manuAndFertilDelegate)

        self.tableWidgetManu.setColumnCount(len(HEADER_MANU))
        self.tableWidgetManu.setHorizontalHeaderLabels(HEADER_MANU)

        self.tableWidgetManu.itemChanged.connect(self.fertiliserChanged)

    def restore(self):
        try:
            listManuTyps = Settings.readTabData("ManuType", self.parent.getScenarioSettingsFile())
            for d in listManuTyps:
                l = []
                for index, item in enumerate(HEADERLIST):
                    l.append(d[item])
                self.addManu(l)
        except (KeyError) as e:
            DebugAndLog.writeLog(__name__, "restore manure", str(e))

    def saveMe(self):
        return self.save()

    def save(self):
        tabName = "manure"
        Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())

        self.saveTypes(self.tableWidgetManu, "ManuType", HEADERLIST)
        self.dirty = False
        return True

    def saveTypes(self, tableWidget, objectName, header_list):
        tabName = "manure"
        successfullSaved = None
        listElementStrings = []
        for row in range(tableWidget.rowCount()):
            # saveString contains only the landuseObject- XMLElements
            saveString = ''
            saveString += "<" + objectName + " "
            for column in range(tableWidget.columnCount()):
                name = header_list[column]
                value = qt_to_str(tableWidget.item(row, column).data(Qt.DisplayRole))
                saveString += name + "=\"" + value + "\" "
            saveString += " />" #close objects
            listElementStrings.append(saveString)
        successfullSaved = Settings.saveTabData(tabName, self.parent.getScenarioSettingsFile(), listElementStrings)
        return successfullSaved

###############################################################################################
    def createXML(self, elementList, file_name):
        root = ET.Element("LuciaManure")
        root.set("VERSION", "1.0")

        doc = ET.SubElement(root, "ManureList")

        e = ET.SubElement(doc, "manure")
        for name, element in elementList.items():
            e.set(name, element)
#             e.set("c", element["c"] )
#             e.set("n",  element["n"])
#             e.set("p", element["p"])
#             e.set("k",  element["k"])
#             e.set("lignin",  element["lignin"])
#             e.set("PP",  element["PP"])
        t = ET.ElementTree(root)
        folder = str(self.parent.currentScenarioDir.path())

        out_file_name = str(os.path.join(folder, file_name))
        t.write(out_file_name, "utf-8", xml_declaration="1", default_namespace=None, method="xml")




    def getName(self):
        newFile = QFileDialog.getSaveFileName(self,
                                    "Create new manure file or select existing",
                                    self.parent.currentScenarioDir.path(),
                                    "*_manure.xml")
        newFile = newFile[0]
        if newFile == '':
            return (False, "")
        else:
            if not newFile.endswith("_manure.xml"):
                newFile.replace(".xml", "_manure.xml")

            return (True, str(newFile))

    def exportManure(self):
        index = self.tableWidgetManu.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one row")
            return
        elif index.isValid():
            return_tuple = self.getName()
            if return_tuple[0]:
                row = index.row()
                output_dict = {}
                for column in range(self.tableWidgetManu.columnCount()):
                    name = qt_to_str(HEADERLIST[column])
                    value = qt_to_str(self.tableWidgetManu.item(row, column).data(Qt.DisplayRole))
                    output_dict[name] = value

                self.createXML(output_dict, return_tuple[1])

    def importManure(self):
        xml_file = QFileDialog.getOpenFileName(self,
                                                    "Select a manure file",
                                                    self.parent.currentScenarioDir.path(),
                                                    "Fertilizer (*_manure.xml)")
        xml_file = xml_file[0]

        if os.path.exists(str(xml_file)):
            with open(xml_file, "r") as f:
                dom = xml_dom.parse(f)
                manure_lines = dom.getElementsByTagName("manure")
            l = []
            for line in manure_lines:
                for item in HEADERLIST:
                    l.append(line.getAttribute(item))

            self.addManu(l)


#         print("import")

    def calculateNPK(self, row):
        model = self.landuseModel
        model.blockSignals(True)
        for types in LC.MANUR_DROP_DOWN_INDEX:
            manureName = qt_to_str(model.index(row, types).data(Qt.DisplayRole))
            amount = qt_to_int(model.index(row, types + 1).data(Qt.DisplayRole))
            if types >= LC.MANU_START:
                d = self.getManuTypes()
            for currentIndex in d:
                if manureName == d[currentIndex][0]:
                    c = d[currentIndex][1]
                    n =  d[currentIndex][2]
                    p = d[currentIndex][3]
                    k = d[currentIndex][4]
                    l = d[currentIndex][5]
                    pp = d[currentIndex][6]

                    self.landuseModel.setData(self.landuseModel.index(row, types + 2), c, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 3), n, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 4), p, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 5), k, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 6), l, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 7), pp, Qt.EditRole)
                    break
        model.blockSignals(False)

    def hideUncheckedRows(self):
        self.setEnabled(False)
        self.groupBox.show()
        # self.manureChanged.emit()
        self.label.setText(self.textUnchecked)

        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int(self.landuseModel.index(row, LC.FLAGMANURED).data(Qt.CheckStateRole))
            if checkBoxValue == 0:
                self.tableViewManu.hideRow(row)
            if checkBoxValue == 2:
                self.calculateNPK(row)
                self.tableViewManu.showRow(row)
                self.label.setText(self.describetext)
                self.setEnabled(True)
                self.checkButtonState()


    def fertiliserChanged(self, item):
        dictNewType = {}
        for row in range(item.tableWidget().rowCount()):
            newList= []
            for column in range(item.tableWidget().columnCount()):
                if column == 0: # first column is the manuretype-text
                    newList.append(qt_to_str(item.tableWidget().item(row, column).data(Qt.DisplayRole)))
                else:
                    newList.append(qt_to_float(item.tableWidget().item(row, column).data(Qt.DisplayRole)))
            dictNewType[row] = newList

        self.dictManuTypes = dictNewType
        self.manureChanged.emit()

    def getManuTypes(self):
        return self.dictManuTypes

    def getManuList(self):
        return [self.dictManuTypes[k][0] for k in self.dictManuTypes]


    def checkButtonState(self):
        if self.tableWidgetManu.rowCount() > 9:
            self.pushButtonAddManu.setEnabled(False)
        else:
            self.pushButtonAddManu.setEnabled(True)

    def setDirty(self):
        self.dirty = True

    def addManu(self, savedList=None):
        self.tableWidgetManu.insertRow(self.tableWidgetManu.rowCount())
        if not savedList:
            defaultName = "Manuretype " + qt_to_str(self.tableWidgetManu.rowCount())
            savedList = [defaultName, "0.0", "0.0", "0.0", "0.0", "0.0", "0.0"]
        self.tableWidgetManu.blockSignals(True)
        for index, content in enumerate(HEADERLIST):
            item = QTableWidgetItem()
            item.setData(Qt.DisplayRole, ModelValue(savedList[index]))
            self.tableWidgetManu.setItem(self.tableWidgetManu.rowCount()-1, index, item)
        self.tableWidgetManu.blockSignals(False)
        self.fertiliserChanged(self.tableWidgetManu.item(0,0))
        self.checkButtonState()
        self.setDirty()


    def delManu(self):
        index = self.tableWidgetManu.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one row")
            return
        elif index.isValid():
            row = index.row()
            try:
                name = qt_to_str(self.tableWidgetManu.item(row, 0).data(Qt.EditRole))
            except (AttributeError):
                self.tableWidgetManu.removeRow(row)
                return

            if QMessageBox.question(self, "Manure - Remove",
                "Remove manure type: {0} ?".format(name),
                QMessageBox.Yes|QMessageBox.No) == QMessageBox.No:
                return
            else:
                self.tableWidgetManu.removeRow(row)
                self.fertiliserChanged(self.tableWidgetManu.item(0,0))
        self.checkButtonState()
        self.setDirty()

    def resizeColumns(self):
        self.tableViewManu.resizeColumnsToContents()
        self.tableWidgetManu.resizeColumnsToContents()

    def message(self, text):
        QMessageBox.warning(self,
                            "",
                            text)

class FertiliserDelegate(QItemDelegate):
    
    amountHasChanged = pyqtSignal(QModelIndex, int, name = "amountHasChanged")
    fertiliserIndexChanged = pyqtSignal(QModelIndex, int, name = "fertiliserIndexChanged")
    
    def __init__(self, manureTab, parent = None):
        super(FertiliserDelegate, self).__init__(parent)
        self.manureTab = manureTab

    def createEditor(self, parent, option, index):
        column = index.column()
        if column in LC.MANUR_DROP_DOWN_INDEX:
            combobox = QComboBox(parent)
            combobox.addItems(self.manureTab.getManuList())
            combobox.setEditable(False)
            return combobox

        elif column in LC.MANUR_INTEGER_INDEX:
            sb = QSpinBox(parent)
            sb.setRange(0, 65000)
            sb.setAlignment(Qt.AlignRight | Qt.AlignHCenter)
            return sb

        elif column in LC.MANUR_DATE_TYPE_INDEX:
            dateEdit = QDateEdit(parent)
            dateEdit.setCalendarPopup(True)
            dateEdit.setDateRange(QDate(1999, 1, 1), QDate(1999,12,31))
            calendarWidget = QCalendarWidget()
            calendarWidget.setHorizontalHeaderFormat(QCalendarWidget.NoHorizontalHeader)
            calendarWidget.setSelectionMode(QCalendarWidget.SingleSelection)
            calendarWidget.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
            calendarWidget.setGridVisible(True)
            dateEdit.setCalendarWidget(calendarWidget)
            return dateEdit
        return QItemDelegate.createEditor(self, parent, option,index)

    def commitAndCloseEditor(self):
        editor = self.sender()
        if isinstance(editor, (QTextEdit, QLineEdit)):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor)


    def setEditorData(self, editor, index):
        column = index.column()
        try:
            text = qt_to_str(index.model().data(index, Qt.DisplayRole))
        except AttributeError:
            text = "Select ..."
        if column in LC.MANUR_INTEGER_INDEX:
            value = qt_to_int(text)
            editor.setValue(value)
        elif column in LC.MANUR_DROP_DOWN_INDEX:
            i = editor.findText(text)
            if i == -1:
                i = 0
            editor.setCurrentIndex(i)
        elif column in LC.MANUR_DATE_TYPE_INDEX:
            date = QDate().fromString(text, Qt.ISODate)
            if date.isValid():
                editor.calendarWidget().setSelectedDate(date)
            else:
                editor.setDate(QDate(1999,1,1))
        else:
            QItemDelegate.setEditorData(self, editor, index)

    def setModelData(self, editor, model, index):
        column = index.column()
        if column in LC.MANUR_INTEGER_INDEX:
            model.setData(index, ModelValue(editor.value()))
            self.amountHasChanged.emit(index, ModelValue(editor.value()))
        elif column in LC.MANUR_DROP_DOWN_INDEX:
            text = editor.currentIndex()
            model.setData(index, ModelValue(text))
            self.fertiliserIndexChanged.emit(index, editor.currentIndex())
        elif column in LC.MANUR_DATE_TYPE_INDEX:
            model.setData(index, ModelValue(editor.date().toString(Qt.ISODate)))
        else:
            QItemDelegate.setModelData(self, editor, model, index)

class ManuAndFertilDelegate(QItemDelegate): 
    

    manureDataChanged = pyqtSignal(QModelIndex, name="manureDataChanged")
    
    def __init__(self, parent = None):
        super(ManuAndFertilDelegate, self).__init__(parent)


    def createEditor(self, parent, option, index):
        column = index.column()
        if column == 0:
            editor = QLineEdit(parent)
            editor.returnPressed.connect(self.commitAndCloseEditor)
            return editor
        elif column > 0:
            sb = QDoubleSpinBox(parent)
            sb.setRange(0, 1)
            sb.setDecimals(4)
            sb.setSingleStep(0.0001)
            sb.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            return sb

        return QItemDelegate.createEditor(self, parent, option,index)

    def commitAndCloseEditor(self):
        editor = self.sender()
        if isinstance(editor, (QLineEdit)):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor)


    def setEditorData(self, editor, index):
        column = index.column()
        text = qt_to_str(index.model().data(index, Qt.DisplayRole))
        if column == 0:
            editor.setText(text)
        elif column > 0:
            value = qt_to_float(text)
            editor.setValue(value)
        else:
            QItemDelegate.setEditorData(self, editor, index)
            
    # @pyqtSlot()
    def setModelData(self, editor, model, index):
        column = index.column()
        if column == 0:
            model.setData(index, ModelValue(editor.text()))
            self.manureDataChanged.emit(index)
        if column > 0:
            model.setData(index, ModelValue(editor.value()))
            self.manureDataChanged.emit(index)
        else:
            QItemDelegate.setModelData(self, editor, model, index)