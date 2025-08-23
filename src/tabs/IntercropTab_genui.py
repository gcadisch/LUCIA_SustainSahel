# -*- coding: utf-8 -*-

from PyQt5 import QtCore, QtGui, QtWidgets
try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

class Ui_IntercropTab(object):
    def setupUi(self, IntercropTab):
        IntercropTab.setObjectName("IntercropTab")
        
        # have a grid layout to hold all of our widgets
        self.gridLayout = QtWidgets.QGridLayout(IntercropTab)
        
        # a counter for rows
        i = 0
        
        # add the description widget
        self.descBox = QtWidgets.QGroupBox(IntercropTab)
        self.descBox.setTitle(str("Description"))
        self.descLayout = QtWidgets.QVBoxLayout(self.descBox)
        self.desc = QtWidgets.QLabel(self.descBox)
        self.descLayout.addWidget(self.desc)
        self.desc.setText(str("Intercropped systems consist of two species (SpA and SpB) grown on the same pixel. Typically, SpA is the tree or larger canopy component and SpB is interplanted\nSpecify whether SpA is intercropped (col 1), with which SpB (col 2) and how many rows of SpB are intercalated between rows of SpA (col 3).\nMore info is given in the tooltips."))
        self.gridLayout.addWidget(self.descBox, i, 0)
        i += 1

        # add a table to hold the input values
        self.tableView = QtWidgets.QTableView(IntercropTab)        
        self.gridLayout.addWidget(self.tableView, i, 0)
        
        QtCore.QMetaObject.connectSlotsByName(IntercropTab)