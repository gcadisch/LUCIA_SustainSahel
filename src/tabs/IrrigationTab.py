from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView, QMenu
from PyQt5.QtCore import QDir, QFile, QIODevice, QTextStream, QDate
from PyQt5.QtGui import QCursor
from PyQt5.Qt import Qt
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str, qt_to_int, ModelValue

import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
from . import ui_IrrigationTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class IrrigationTab(QWidget, ui_IrrigationTab.Ui_IrrigationTab):
    def __init__(self, mainWindow, parent=None):
        super(IrrigationTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "irrigation.lut"
        self.parent = mainWindow
        self.dirty = False
        self.landuseModel = None
        self.tableViewIrrigation.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tableViewIrrigation.horizontalHeader().resizeSections(QHeaderView.Custom)
#        self.setEnabled(False)
#        self.label.setText("This tab is disabled")
        self.groupBox.setTitle("Irrigation")
        
        
        self.tableViewIrrigation.customContextMenuRequested.connect(self.showCustomContextMenue)
        
    def showCustomContextMenue(self, pos):
        self.deactivateIndex = self.tableViewIrrigation.indexAt(pos)
        if self.deactivateIndex.column() in LC.DATE_TYPS:
            menu = QMenu(self)
            oneAction = menu.addAction(u"Deactivate")
            oneAction.triggered.connect(self.deactivateModelIndex)
            menu.popup(QCursor.pos())     
    
    def deactivateModelIndex(self):
        self.tableViewIrrigation.model().setData(self.deactivateIndex, ModelValue("0"), Qt.EditRole) 
                
        
    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]
            
            
        model = self.landuseModel        
        rowRange = range(model.rowCount())
        
        a_list = []
        a_list.extend(list(range(LC.IRRIGATION_START, LC.IRRIGATION_STOP + 1)))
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
                value = "ERROR"
                for column in columnRange:
                    value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])
                    if a_list[column] in LC.DATE_TYPS:
                        if not "1999-" in  str(value) and str(value) != "0":
                            value = "1999-{0}".format(str(value))
                        if QDate().fromString(value, Qt.ISODate).isValid():
                            date = QDate().fromString(value, Qt.ISODate)
                            value = date.toJulianDay() - QDate(1999,1,1).toJulianDay() + 1 
                    new_row_list.append(unicode(value))

                #calculate the lenght of each value for a formatted putput
                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                        
                value_list.append(new_row_list)

        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))    
            
            if len(sensi_list) > 0:
                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:   
                numpy.savetxt(fileName, num_array, fmt=fmt_str)


        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False
        
        return lookUpTablesCreated
    
        

    def resizeColumns(self):
        self.tableViewIrrigation.resizeColumnsToContents()
        self.tableViewIrrigation.horizontalHeader().resizeSections(QHeaderView.Custom)

    def isDirty(self):
        return self.dirty
    
    def saveMe(self):
        self.dirty = False
        return True
          
    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        self.tableViewIrrigation.setModel(landuseModel)
        self.landuseModel = landuseModel
        self.tableViewIrrigation.setItemDelegate(landuseDelegate)
        for id in range(LC.WHOLE_COUNT):
            if id < LC.IRRIGATION_START or id > LC.IRRIGATION_STOP:
                self.tableViewIrrigation.hideColumn(id)
        self.tableViewIrrigation.setAlternatingRowColors(True)
#         self.resizeColumns()
        self.hideUncheckedRows()
        
    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int( self.landuseModel.index(row, LC.FLAGIRRIGATED).data(Qt.CheckStateRole) )
            if checkBoxValue == 0:
                self.tableViewIrrigation.hideRow(row)
            else: 
                self.setDisabled(False)
                self.tableViewIrrigation.showRow(row)       
        