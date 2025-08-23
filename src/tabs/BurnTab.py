'''
Created on 29.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView
from PyQt5.QtCore import QDir, QFile, QIODevice, QTextStream, QDate
from PyQt5.Qt import Qt

from src.core.DebugOutput import DebugAndLog
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR

import numpy
import sys
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.utils import qt_to_str, qt_to_int, qt_to_unicode
from . import ui_BurnTab

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str




class BurnTab(QWidget, ui_BurnTab.Ui_BurnTab):
    '''
    classdocs
    '''


    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(BurnTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "burn.lut"
        self.parent = mainWindow
        self.dirty = False
        self.landuseModel = None
        self.tableView.horizontalHeader().resizeSections(QHeaderView.Custom)

    def mySetEnabled(self, bool):
        self.setEnabled(bool)
        
    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]
        
        model = self.tableView.model()
        rowRange = range(model.rowCount())
        
        a_list = []
        a_list.extend(list(range(LC.BURN_START, LC.BURN_STOP + 1)))
        
        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1
        
        fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut
        
        objectList = model.getObjectList()
        if len(objectList) > 0:#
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
                    # o=False and 2=True. This is necessary fpr the lucia-skript  
                    if a_list[column] == LC.BURN_COLLECT:
                        if qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2]) == "2":
                            new_row_list.append(unicode(1))
                        else:
                            new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))
                    else:
                        value = qt_to_str( objectList[row].getAllModelAttributes()[a_list[column]][2] )
                        if a_list[column] in LC.DATE_TYPS:
                            if not "1999-" in  str(value) and str(value) != "0":
                                value = "1999-{0}".format(str(value))
                            if QDate().fromString(value, Qt.ISODate).isValid():
                                date = QDate().fromString(value, Qt.ISODate)
                                value = date.toJulianDay() - QDate(1999,1,1).toJulianDay() + 1 
                        new_row_list.append(unicode(value))
                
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
#        self.tableView.resizeColumnsToContents()
        self.tableView.horizontalHeader().resizeSections(QHeaderView.ResizeToContents)
    
    def isDirty(self):
        return self.dirty

    def saveMe(self):
        self.dirty = False
        return True

    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        self.landuseModel = landuseModel
        self.tableView.setModel(landuseModel)
        self.tableView.setItemDelegate(landuseDelegate)
        for id in range(LC.WHOLE_COUNT):
            if id < LC.BURN_START or id > LC.BURN_STOP:
                self.tableView.hideColumn(id)
        self.tableView.setAlternatingRowColors(True)
#         self.resizeColumns()
        self.hideUncheckedRows()
        
    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = qt_to_int( self.landuseModel.index(row, LC.FLAGBURNED).data(Qt.CheckStateRole) )
            if checkBoxValue == 0:
                self.tableView.hideRow(row)
            else: 
                self.setDisabled(False)
                self.tableView.showRow(row)  
        
        
        