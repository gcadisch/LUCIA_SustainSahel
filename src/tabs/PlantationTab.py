'''
Created on 29.01.2013

@author: Carsten
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView
from PyQt5.QtCore import QDir, QFile, QIODevice, QTextStream, QDate, QModelIndex, QSortFilterProxyModel
from PyQt5.Qt import Qt
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str, qt_to_unicode, qt_to_int, qt_to_float, ModelValue

import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
from src.core.LookUpTable import generateAndManipulate_LUT
from . import ui_PlantationTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class PlantationTab(QWidget, ui_PlantationTab.Ui_PlantationTab):
    '''
    classdocs
    '''

    def __init__(self, mainWindow, parent=None):
        '''
        Constructor
        '''
        super(PlantationTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "plantation.lut"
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
        a_list.extend(LC.PLANTATION_LIST)
        a_list.extend(LC.INTERCROPPING_LIST)

        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1
        fileName = str(self.parent.getScenarioPath()) + "/" + \
            GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()

            # generate a list with all parameter Names
            # this is for debug output inside the lut
            if self.parent.lookUpFlag():
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(
                        unicode(dictModelAttr[a_list[column]][1]))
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
                    if self.tableView.isRowHidden(row):
                        new_row_list.append(unicode(0))
                    else:
                        if qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][1]).startswith("flag"):
                            if qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2]) == "2":
                                new_row_list.append(unicode(1))
                            else:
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
#                 print('sensitivity_dict["parameter_identifier"]:', sensitivity_dict["parameter_identifier"])
                #==============================================================
                # changing planting density values if the two rows affecting it
                # are chosen for sensitivity analysis
                #==============================================================
                _cond_1 = sensitivity_dict["parameter_identifier"] == u'plantationInnerRowDistance'
                _cond_2 = sensitivity_dict["parameter_identifier"] == u'plantationRowDistance'
                row_no = sensitivity_dict["line"]

                p_dens_list = []

                if _cond_1:
                    dist = qt_to_float(self.landuseModel.index(row_no, LC.PLANTATIONROWDISTANCE).data(Qt.DisplayRole))
                    for val in sensi_list:
                        p_dens_list.append(self.get_p_dens(val, dist))
#                         print(val, dist, self.get_p_dens(val, dist))
                elif _cond_2:
                    inRow = qt_to_float(self.landuseModel.index(row_no, LC.PLANTATIONINERROWDISTANCE).data(Qt.DisplayRole))
                    for val in sensi_list:
                        p_dens_list.append(self.get_p_dens(inRow, val))
#                         print(inRow, val, self.get_p_dens(inRow, val))
                
                extra_update_params = None
                if p_dens_list:
#                     print('Updating planting densities too...')
                    
                    sel_idx = None
                    for i in range(len(a_list)):
                        if a_list[i] == LC.PARA_PLANTINGDENS:
                            sel_idx = i
                            break
                    
                    assert sel_idx, 'No planting density index!'
                    
                    extra_update_params = []
                    extra_update_params.append([sel_idx + 1, p_dens_list])
                
                #==============================================================
                # done updating planting densities
                #==============================================================

                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1
                        break

                lookUpTablesCreated = generateAndManipulate_LUT(fileName,
                                                                num_array,
                                                                sensi_list,
                                                                format_count,
                                                                sensitivity_dict,
                                                                fmt_str,
                                                                extra_update_params=extra_update_params)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False
            print('Error in createLookUpTable of plantationtab: %s' % why)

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

#         self.pModel = QSortFilterProxyModel()
#
#         self.pModel.setSourceModel(landuseModel)
#
        self.tableView.setModel(self.landuseModel)
        self.tableView.setItemDelegate(landuseDelegate)

        for id in range(LC.WHOLE_COUNT):
            if (id not in LC.PLANTATION_LIST):
                self.tableView.hideColumn(id)

#        self.tableView.horizontalHeader().moveSection(
#            LC.PARA_PLANTINGDENS, LC.PLANTATIONINERROWDISTANCE)
#         swapSection()

        self.tableView.setAlternatingRowColors(True)
        self.hideUncheckedRows()

    def get_p_dens(self, inRow, dist):
        try:
            new_dens = unicode(round(10000. / (inRow * dist), 0))
        except Exception as msg:
            new_dens = unicode(0.0)
            print('Error while computing planting density: %s' % msg)

        return new_dens

    def calculatePlantingDens(self):
        self.landuseModel.blockSignals(True)

        for row in range(self.landuseModel.rowCount()):
            #checkBoxValue = qt_to_int(self.landuseModel.index(row, LC.FLAG_PLANTATION).data(Qt.CheckStateRole))
            #print('checkBoxValue is:', checkBoxValue)
            #if checkBoxValue == 2:

            # calculate new density from given rows and distance
            inRow = qt_to_float(self.landuseModel.index(row, LC.PLANTATIONINERROWDISTANCE).data(Qt.DisplayRole))
            dist = qt_to_float(self.landuseModel.index(row, LC.PLANTATIONROWDISTANCE).data(Qt.DisplayRole))
            targetIndex = self.landuseModel.index(row, LC.PARA_PLANTINGDENS)

            new_dens = self.get_p_dens(inRow, dist)

            # disable only those rows that are checked for planting design
            self.landuseModel.setData(
                targetIndex, ModelValue(new_dens), Qt.EditRole)

        self.landuseModel.blockSignals(False)

    def hideUncheckedRows(self):
        self.calculatePlantingDens()
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            # qt_to_int(self.landuseModel.index(row, LC.FLAG_PLANTATION).data(Qt.CheckStateRole))
            checkBoxValue = 2
            if checkBoxValue == 0:
                self.tableView.hideRow(row)
            else:
                self.setDisabled(False)
                self.tableView.showRow(row)

        return
