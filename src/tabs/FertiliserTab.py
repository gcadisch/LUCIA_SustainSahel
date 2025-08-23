'''
Created on 23.03.2010

@author: jequit
'''
from __future__ import unicode_literals
import os
import numpy
import xml.etree.cElementTree as ET
import xml.dom.minidom as xml_dom

from PyQt5.QtWidgets import (QWidget, QTableWidgetItem, QMessageBox,
                         QLineEdit, QSpinBox, QDoubleSpinBox,
                         QTextEdit, QComboBox, QItemDelegate,
                         QDateEdit, QCalendarWidget, QFileDialog)
from PyQt5.QtCore import QDate, pyqtSignal
from PyQt5.Qt import Qt
from src.core.utils import qt_to_str, qt_to_unicode, qt_to_int, qt_to_float, ModelValue

import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from . import ui_FertiliserTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


HEADER_FERTIL = ("Fertiliser-\ntype", "N\n[ ]", "P\n[ ]", "K\n[ ]")
HEADERLIST = ("type", "n", "p", "k")


class FertiliserTab(QWidget, ui_FertiliserTab.Ui_FertiliserTab):
    '''
    classdocs
    '''

    manureChanged = pyqtSignal(name='manureChanged')
    fertiliserChangedSignal = pyqtSignal(dict, name='fertiliserChangedSignal')

    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(FertiliserTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "fertiliser.lut"
        self.parent = mainWindow
        self.dictFertilTypes = {}
        self.setTextLabels()
        self.initTableWidgets()
        self.groupBox.hide()

        self.restore()
        self.dirty = False
        self.pushButtonAddFertil.released.connect(self.addFertil)
        self.pushButtonDelFertil.released.connect(self.delFertil)

        self.pushButtonExport.released.connect(self.exportFertil)
        self.pushButtonImport.released.connect(self.importFertil)

        if not self.groupBox.isHidden():
            self.fertiliserChanged(self.tableWidgetFertil.item(0,0))

    def setTextLabels(self):
        self.textUnchecked = "This page is disabled until at least one land cover is fertilised.\n"\
                            "Look in your current scenario:\n"\
                            "tab: \"Management\"\n"\
                            "checkbox : 'Fertilised' ?"
        self.describetext = "Only land uses ticked in the management tab are shown here.\n"\
                            "On the left tab side, please specify name, N, P and K contents of the type(s) of fertiliser(s) available.\n"\
                            "On the right tab side, up to 6 dates of application, the respective fertiliser type and amounts are entered.\n"\
                            "Elemental contents are then calculated automatically.\n"\

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]


        model = self.landuseModel
        rowRange = range(model.rowCount())

        a_list= []
        a_list.extend(LC.FERTIL_DATE_TYPE_INDEX)
        a_list.extend(LC.FERTIL_NOT_EDITABLE_INDEX)
        a_list.extend(LC.FERTIL_INTEGER_INDEX)
        a_list.sort()
        columnRange = list(range(len(a_list)))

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
            #if self.parent.lookUpFlag():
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
            #####################################################################################################
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))

                for column in columnRange:
                    fertilFlag = qt_to_int( model.index(row, LC.FLAGFERTILISED).data(Qt.CheckStateRole) )

                    if fertilFlag == 0:
                        new_row_list.append(unicode(0))
                    elif fertilFlag == 2:
                        check_value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])
                        if "-" in check_value and "1999-" not in check_value:
                            check_value =("1999-")+check_value
                        if QDate().fromString(check_value, Qt.ISODate).isValid():
                            date = QDate().fromString(check_value, Qt.ISODate)
                            value = date.toJulianDay() - QDate(1999,1,1).toJulianDay() + 1
                        else:
                            value = check_value
                        new_row_list.append(unicode(str(value)))
                    elif fertilFlag == 2 and a_list[column] <= LC.FERTILISER_STOP:
                        new_row_list.append(unicode(0))
                    elif fertilFlag == 2 and a_list[column] >= LC.FERTILISER_START:
                        new_row_list.append(unicode(0))
                    else:
                        new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))

                #calculate the lenght of each value for a formatted putput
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
        self.tableViewFertiliser.setModel(self.landuseModel)
        self.tableViewFertiliser.setItemDelegate(self.delegateFertiliserView)
        self.tableViewFertiliser.setAlternatingRowColors(True)

        for column in range(LC.WHOLE_COUNT):
            if column < LC.FERTILISER_START or column > LC.FERTILISER_STOP:
                self.tableViewFertiliser.hideColumn(column)

        self.manureChanged.connect(self.hideUncheckedRows)
        return

    def initTableWidgets(self):
        self.manuAndFertilDelegate = ManuAndFertilDelegate()
        self.tableWidgetFertil.setColumnCount(len(HEADER_FERTIL))
        self.tableWidgetFertil.setHorizontalHeaderLabels(HEADER_FERTIL)
        for i in range(1,len(HEADER_FERTIL)):
            self.tableWidgetFertil.setItemDelegateForColumn(i, self.manuAndFertilDelegate)
        self.tableWidgetFertil.itemChanged.connect(self.fertiliserChanged)

    def restore(self):
        try:
            listFertilTyps = Settings.readTabData("FertilType", self.parent.getScenarioSettingsFile())
            for d in listFertilTyps:
                l = []
                for index, item in enumerate(HEADERLIST):
                    l.append(d[item])
                self.addFertil(l)
        except (KeyError) as e:
            DebugAndLog.writeLog(__name__, "restore manure", str(e))

    def saveMe(self):
        return self.save()

    def save(self):
        tabName = "fertiliser"
        Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())

        self.saveTypes(self.tableWidgetFertil, "FertilType", HEADERLIST)
        self.dirty = False
        return True

    def saveTypes(self, tableWidget, objectName, header_list):
        tabName = "fertiliser"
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

    def calculateNPK(self, row):
        model = self.landuseModel
        model.blockSignals(True)
        for types in LC.FERTIL_DROP_DOWN_INDEX:
            fertilName = qt_to_str(model.index(row, types).data(Qt.DisplayRole) )
            amount = qt_to_int( model.index(row, types + 1).data(Qt.DisplayRole) )
            if types >= LC.FERTILISER_START:
                d = self.getFertilTypes()
            for currentIndex in d:
                if fertilName == d[currentIndex][0]:
                    n =  amount * (d[currentIndex][1])
                    p = amount * (d[currentIndex][2])
                    k = amount * (d[currentIndex][3])

                    self.landuseModel.setData(self.landuseModel.index(row, types + 2), n, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 3), p, Qt.EditRole)
                    self.landuseModel.setData(self.landuseModel.index(row, types + 4), k, Qt.EditRole)
                    break
        model.blockSignals(False)

    def hideUncheckedRows(self):
        self.setEnabled(False)
        self.groupBox.show()
        
        #self.fertiliserChangedSignal.emit(self.dictFertilTypes)
        #self.fertiliserChanged(dictFertilTypes)

#        self.label.setStyleSheet(Styles().labelGreen)
        self.label.setText(self.textUnchecked)

        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int( self.landuseModel.index(row, LC.FLAGFERTILISED).data(Qt.CheckStateRole) )
            if checkBoxValue == 0:
                self.tableViewFertiliser.hideRow(row)
            if checkBoxValue == 2:
                self.calculateNPK(row)
                self.tableViewFertiliser.showRow(row)
                self.label.setText(self.describetext)
                self.setEnabled(True)
                self.checkButtonState()

    def fertiliserChanged(self, item):
        dictNewType = {}
        for row in range(item.tableWidget().rowCount()):
            newList= []
            for column in range(item.tableWidget().columnCount()):
                if column == 0: # first column is the fertiltype-text
                    newList.append(qt_to_str(item.tableWidget().item(row, column).data(Qt.DisplayRole)))
                else:
                    newList.append(qt_to_float(item.tableWidget().item(row, column).data(Qt.DisplayRole)))
            dictNewType[row] = newList

        if item.tableWidget() == self.tableWidgetFertil:
            self.dictFertilTypes = dictNewType
            #self.fertiliserChangedSignal.emit()

    def getFertilTypes(self):
        return self.dictFertilTypes

    def getFertilList(self):
        return [self.dictFertilTypes[k][0] for k in self.dictFertilTypes]

    def addFertil(self, savedList=None):
        self.tableWidgetFertil.insertRow(self.tableWidgetFertil.rowCount())
        if not savedList:
            defaultName = "Fertiliser " + qt_to_str(self.tableWidgetFertil.rowCount())
            savedList = [defaultName, "0.0000", "0.0000", "0.0000"]
        self.tableWidgetFertil.blockSignals(True)
        for index, content in enumerate(HEADERLIST):
            item = QTableWidgetItem()
            item.setData(Qt.DisplayRole, ModelValue(savedList[index]))
            self.tableWidgetFertil.setItem(self.tableWidgetFertil.rowCount()-1, index, item)
        self.tableWidgetFertil.blockSignals(False)
        self.fertiliserChanged(self.tableWidgetFertil.item(0,0))
        self.checkButtonState()
        self.setDirty()

    def checkButtonState(self):
        if self.tableWidgetFertil.rowCount() > 9:
            self.pushButtonAddFertil.setEnabled(False)
        else:
            self.pushButtonAddFertil.setEnabled(True)

    def getFertilList2(self):
#         print('this reads in the chosen fertilizers')
        i = 0
        while i <= self.tableWidgetFertil.rowCount():
#             print(self.tableWidgetFertil.item(i,0))
            i += 1
        return

    def createXML(self, elementList, file_name):
        root = ET.Element("LuciaManure")
        root.set("VERSION", "1.0")

        doc = ET.SubElement(root, "FertilList")

        e = ET.SubElement(doc, "fertilizer")
        for name, element in elementList.items():
            e.set(name, element)

        t = ET.ElementTree(root)
        folder = str(self.parent.currentScenarioDir.path())
        out_file_name = str(os.path.join(folder, file_name))
        t.write(out_file_name, "utf-8", xml_declaration="1", default_namespace=None, method="xml")
        return

    def getName(self):
        newFile = QFileDialog.getSaveFileName(self,
                                    "Create new fertilizer file or select existing",
                                    self.parent.currentScenarioDir.path(),
                                    "*_fertilizer.xml")
        newFile = newFile[0]
        if newFile == '':
            return (False, "")
        else:
            if not newFile.endswith("_fertilizer.xml"):
                newFile.replace(".xml", "_fertilizer.xml")
            return (True, str(newFile))

    def exportFertil(self):
        index = self.tableWidgetFertil.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one row")
            return
        elif index.isValid():
            return_tuple = self.getName()
            if return_tuple[0]:
                row = index.row()
                output_dict = {}
                for column in range(self.tableWidgetFertil.columnCount()):
                    name = HEADERLIST[column]
                    value = qt_to_str(self.tableWidgetFertil.item(row, column).data(Qt.DisplayRole))
                    output_dict[str(name)] = str(value)

                self.createXML(output_dict, return_tuple[1])


    def importFertil(self):
        xml_file = QFileDialog.getOpenFileName(self,
                                               "Select a fertilizer file",
                                               self.parent.currentScenarioDir.path(),
                                               "Fertilizer (*_fertilizer.xml)")
        xml_file = xml_file[0]
        
        if os.path.exists(str(xml_file)):
            with open(xml_file, "r") as f:
                dom = xml_dom.parse(f)
                fertilizer_lines = dom.getElementsByTagName("fertilizer")

            l = []
            for line in fertilizer_lines:
                for item in HEADERLIST:
                    l.append(line.getAttribute(item))

            self.addFertil(l)

    def delFertil(self):
        index = self.tableWidgetFertil.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one row")
            return
        elif index.isValid():
            row = index.row()
            try:
                name = qt_to_str(self.tableWidgetFertil.item(row, 0).data(Qt.EditRole))
            except (AttributeError):
                self.tableWidgetFertil.removeRow(row)
                return

            if QMessageBox.question(self, "Fertilser - Remove",
                "Remove fertiliser type: {0} ?".format(name),
                QMessageBox.Yes|QMessageBox.No) == QMessageBox.No:
                return
            else:
                self.tableWidgetFertil.removeRow(row)
                self.fertiliserChanged(self.tableWidgetFertil.item(0,0))
        self.checkButtonState()
        self.setDirty()

    def setDirty(self):
        self.dirty = True


    def resizeColumns(self):
        self.tableViewFertiliser.resizeColumnsToContents()
        self.tableWidgetFertil.resizeColumnsToContents()


    def message(self, text):
        QMessageBox.warning(self,
                            "",
                            text)

    def overwriteNPKvalues(self, fertilizerName, fertAmount):
        #hjkh
        model = self.landuseModel
        model.blockSignals(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int( self.landuseModel.index(row, LC.FLAGFERTILISED).data(Qt.CheckStateRole) )
            if checkBoxValue == 2:
                #then we are in the desired row
                for types in LC.FERTIL_DROP_DOWN_INDEX:
                    if fertilizerName == qt_to_str(model.index(row, types).data(Qt.DisplayRole)):
                        # then overwrite the amount with the value from the sensitivity tab
                        self.landuseModel.setData(self.landuseModel.index(row, types + 1), fertAmount, Qt.EditRole)
                        fertilName = qt_to_str(model.index(row, types).data(Qt.DisplayRole))
                        amount = qt_to_int(model.index(row, types + 1).data(Qt.DisplayRole))
                        if types >= LC.FERTILISER_START:
                            d = self.getFertilTypes()
                        for currentIndex in d:
                            if fertilName == d[currentIndex][0]:
                                n =  amount * (d[currentIndex][1])
                                p = amount * (d[currentIndex][2])
                                k = amount * (d[currentIndex][3])

                                self.landuseModel.setData(self.landuseModel.index(row, types + 2), n, Qt.EditRole)
                                self.landuseModel.setData(self.landuseModel.index(row, types + 3), p, Qt.EditRole)
                                self.landuseModel.setData(self.landuseModel.index(row, types + 4), k, Qt.EditRole)
                                break
        model.blockSignals(False)

class FertiliserDelegate(QItemDelegate):
    
    def __init__(self, fertiliserTab, parent = None):
        super(FertiliserDelegate, self).__init__(parent)
        self.fertiliserTab = fertiliserTab

    def createEditor(self, parent, option, index):
        column = index.column()
        if column in LC.FERTIL_DROP_DOWN_INDEX: # type
            combobox = QComboBox(parent)
            combobox.addItems(self.fertiliserTab.getFertilList())
            combobox.setEditable(False)
            return combobox

        elif column in LC.FERTIL_INTEGER_INDEX: # Amount
            sb = QSpinBox(parent)
            sb.setRange(0, 65000)
            sb.setAlignment(Qt.AlignRight | Qt.AlignHCenter)
            return sb

        elif column in LC.FERTIL_DATE_TYPE_INDEX: # day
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
        except (AttributeError):
            text = "Select ..."
        if column in LC.FERTIL_INTEGER_INDEX: # Amount
            value = int(text)
            editor.setValue(value)
        elif column in LC.FERTIL_DROP_DOWN_INDEX: # type
            i = editor.findText(text)
            if i == -1:
                i = 0
            editor.setCurrentIndex(i)
        elif column in LC.FERTIL_DATE_TYPE_INDEX:
            date = QDate().fromString(text, Qt.ISODate)
            if date.isValid():
                editor.calendarWidget().setSelectedDate(date)
            else:
                editor.setDate(QDate(1999,1,1))
        else:
            QItemDelegate.setEditorData(self, editor, index)

    def setModelData(self, editor, model, index):
        column = index.column()
        if column in LC.FERTIL_INTEGER_INDEX:
            model.setData(index, ModelValue(editor.value()))
            # self.amountHasChanged.emit(index, ModelValue(editor.value()))
        elif column in LC.FERTIL_DROP_DOWN_INDEX:
            text = editor.currentIndex()
            model.setData(index, ModelValue(text))
            # self.fertiliserIndexChanged.emit(index, editor.currentIndex())
        elif column in LC.FERTIL_DATE_TYPE_INDEX:
#            ju = editor.date().toJulianDay() - QDate(0001,1,1).toJulianDay() + 1
#            model.setData(index, ModelValue(ju))
            model.setData(index, ModelValue(editor.date().toString(Qt.ISODate)))
        else:
            QItemDelegate.setModelData(self, editor, model, index)


#this delegate handels the fertiliser table on the left side of the tab
class ManuAndFertilDelegate(QItemDelegate):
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

    def setModelData(self, editor, model, index):
        column = index.column()
        if column == 0:
            model.setData(index, ModelValue(editor.text()))
            # self.dataChanged.emit(index)
        if column > 0:
            model.setData(index, ModelValue(editor.value()))
            # self.dataChanged.emit(index)
        else:
            QItemDelegate.setModelData(self, editor, model, index)