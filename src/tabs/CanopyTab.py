'''
Created on 29.01.2013

@author: Carsten
'''
from __future__ import unicode_literals

import numpy
from PyQt5.QtWidgets import QWidget, QHeaderView

from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT
from . import ui_CanopyTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class CanopyTab(QWidget, ui_CanopyTab.Ui_CanopyTab):
    '''
    classdocs
    '''


    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(CanopyTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "canopystructure.lut"
        self.parent = mainWindow
        self.dirty = False
        self.landuseModel = None
        self.tableView.horizontalHeader().resizeSections(QHeaderView.Custom)

    def mySetEnabled(self, bool):
        self.setEnabled(bool)

    def resizeColumns(self):
        self.tableView.resizeColumnsToContents()

    def createLookUpTable(self, sensitivity_dict):
#        import pdb
#        pdb.set_trace()
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if str(self.lut) == str(sensitivity_dict["lut"]):
            sensi_list = sensitivity_dict["list_range"]

        model = self.tableView.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.CANOPY_START, LC.CANOPY_STOP + 1)))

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
                    value = qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2])
                    new_row_list.append(unicode(value))

                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)


        try:
#            pdb.set_trace()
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

    def saveMe(self):
        self.dirty = False
        return True

    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        self.landuseModel = landuseModel
        self.tableView.setModel(landuseModel)
        self.tableView.setItemDelegate(landuseDelegate)
        for id in range(LC.WHOLE_COUNT):
            if id < LC.CANOPY_START or id > LC.CANOPY_STOP:
                self.tableView.hideColumn(id)
        self.tableView.setAlternatingRowColors(True)
        self.resizeColumns()
        self.hideUncheckedRows()

    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = 2 # qt_to_int( self.landuseModel.index(row, LC.FLAG_PLANTATION).data(Qt.CheckStateRole) )
            if checkBoxValue == 0:
                self.tableView.hideRow(row)
            else:
                self.setDisabled(False)
                self.tableView.showRow(row)
