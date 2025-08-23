# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget

from . import IntercropTab_genui as ui_IntercropTab
import src.globals.landuse as LC


class IntercropTab(QWidget, ui_IntercropTab.Ui_IntercropTab):

    def __init__(self, mainWindow,  parent=None):
        super(IntercropTab, self).__init__(parent)
        self.setupUi(self)

    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        try:
            self.landuseModel = landuseModel

            self.tableView.setModel(self.landuseModel)
            self.tableView.setItemDelegate(landuseDelegate)

            for id in range(LC.WHOLE_COUNT):
                if (id not in LC.INTERCROPPING_LIST):
                    self.tableView.hideColumn(id)

            self.hideUncheckedRows()
            self.resizeColumns()
        except Exception as msg:
            print('error in setmodelanddelegate of intercropping tab:', msg)

    def resizeColumns(self):
        self.tableView.resizeColumnsToContents()

    def isDirty(self):
        return

    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row in range(self.landuseModel.rowCount()):
            checkBoxValue = 2 # qt_to_int( self.landuseModel.index(row, LC.FLAG_PLANTATION).data(Qt.CheckStateRole) )
            if checkBoxValue == 0:
                self.tableView.hideRow(row)
            else:
                self.setDisabled(False)
                self.tableView.showRow(row)

        return

    def saveMe(self):
        return True
