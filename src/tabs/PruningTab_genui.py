# -*- coding: utf-8 -*-

from PyQt5 import QtCore, QtGui, QtWidgets
try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

class Ui_PrunTab(object):
    def setupUi(self, PrunTab):
        PrunTab.setObjectName("pruningTab")

        # have a grid layout to hold all of our widgets
        self.gridLayout = QtWidgets.QGridLayout(PrunTab)

        # a counter for rows
        i = 0

        # add the description widget
        self.descBox = QtWidgets.QGroupBox(PrunTab)
        self.descBox.setTitle(str("Description"))
        self.descLayout = QtWidgets.QVBoxLayout(self.descBox)
        self.desc = QtWidgets.QLabel(self.descBox)
        self.descLayout.addWidget(self.desc)
        self.desc.setText(str("Set pruning dates and rates"))
        self.gridLayout.addWidget(self.descBox, i, 0)
        i += 1

        # add a table to hold the input values
        self.tableView = QtWidgets.QTableView(PrunTab)
        self.gridLayout.addWidget(self.tableView, i, 0)

        QtCore.QMetaObject.connectSlotsByName(PrunTab)
        return