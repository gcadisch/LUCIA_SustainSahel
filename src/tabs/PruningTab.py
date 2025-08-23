# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import numpy
from PyQt5.QtWidgets import QWidget

from . import PruningTab_genui as ui_PrunTab
import src.globals.landuse as LC
from src.core.DebugOutput import DebugAndLog
#from src.configuration.SaveSettings import Settings
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.utils import qt_to_unicode
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class PruningTab(QWidget, ui_PrunTab.Ui_PrunTab):

    def __init__(self, mainWindow,  parent=None):
        super(PruningTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = r"prune.lut"
        self.parent = mainWindow

    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        try:
            self.landuseModel = landuseModel

            self.tableView.setModel(self.landuseModel)
            self.tableView.setItemDelegate(landuseDelegate)

            for _id in range(LC.WHOLE_COUNT):
                if (_id not in LC.PRUNING_LIST):
                    self.tableView.hideColumn(_id)

            self.hideUncheckedRows()
            self.resizeColumns()
        except Exception as msg:
            print('error in setmodelanddelegate of pruning tab:', msg)

    def resizeColumns(self):
        self.tableView.resizeColumnsToContents()

    def isDirty(self):
        return

    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = 2 # qt_to_int(self.landuseModel.index(row, LC.FLAG_PLANTATION).data(Qt.CheckStateRole))
            if checkBoxValue == 0:
                self.tableView.hideRow(row)
            else:
                self.setDisabled(False)
                self.tableView.showRow(row)
        return

    def saveMe(self):
        return True

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]

        model = self.tableView.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.PRUNING_LIST[0], LC.PRUNING_LIST[-1] + 1)))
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
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1
                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False

        return lookUpTablesCreated
