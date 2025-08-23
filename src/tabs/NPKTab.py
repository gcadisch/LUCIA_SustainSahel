from __future__ import unicode_literals

import numpy
from PyQt5.QtWidgets import QWidget, QHeaderView

from src.core.DebugOutput import DebugAndLog
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.utils import qt_to_unicode
from src.core.LookUpTable import generateAndManipulate_LUT
from . import ui_NPKTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class NPKTab(QWidget, ui_NPKTab.Ui_NPKTab):

    def __init__(self, landuseModel, mainWindow, parent = None):
        super(NPKTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "npkplant.lut"
        self.parent = mainWindow
        self.dirty = False
        self.landuseModel = landuseModel
        self.tableViewNPK.setModel(self.landuseModel)
        self.tableViewNPK.horizontalHeader().resizeSections(QHeaderView.Custom)
        self.tableViewNPK.setAlternatingRowColors(True)

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]


        model = self.tableViewNPK.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.NPK_START, LC.NPK_STOP + 1)))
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


    def resizeColumns(self):
#        self.tableViewNPK.resizeColumnsToContents()
        self.tableViewNPK.horizontalHeader().resizeSections(QHeaderView.ResizeToContents)

    def isDirty(self):
        return self.dirty

    def saveMe(self):
        self.dirty = False
        return True

    def setDelegate(self, landuseDelegate):
        self.tableViewNPK.setItemDelegate(landuseDelegate)
        for id in range(LC.WHOLE_COUNT):
            if id < LC.NPK_START or id > LC.NPK_STOP:
                self.tableViewNPK.hideColumn(id)
#         self.resizeColumns()
