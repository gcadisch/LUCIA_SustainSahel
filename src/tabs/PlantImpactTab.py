'''
Created on 29.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView
from PyQt5.QtCore import QDir, QFile, QIODevice, QTextStream
from PyQt5.Qt import Qt
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_unicode
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
from src.core.LookUpTable import generateAndManipulate_LUT
from . import ui_PlantImpactTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class PlantImpactTab(QWidget, ui_PlantImpactTab.Ui_PlantImpactTab):
    '''
    classdocs
    '''
    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(PlantImpactTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "plantimpact.lut"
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
        a_list.extend(list(range(LC.PLANTIMPACT_START, LC.PLANTIMPACT_STOP + 1)))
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
                    new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))

                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)
                
                
        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))    
            
            if len(sensi_list) > 0:
                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1
                        break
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
            if id < LC.PLANTIMPACT_START or id > LC.PLANTIMPACT_STOP:
                self.tableView.hideColumn(id)
        self.tableView.setAlternatingRowColors(True)
#         self.resizeColumns()
