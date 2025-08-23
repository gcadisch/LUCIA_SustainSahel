#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jan 18 21:59:06 2022

@author: goerlitz
"""

from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_MainObjectTab2(object):
    def setupUi(self, MainObjectTab2):
        MainObjectTab2.setObjectName("MainObjectTab2")
        self.horizontalLayout_4.addWidget(self.label)
        spacerItem = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_4.addItem(spacerItem)
        self.verticalLayout_3.addLayout(self.horizontalLayout_4)
        self.tableViewObjectList = QtWidgets.QTableView(MainObjectTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewObjectList.sizePolicy().hasHeightForWidth())
        self.tableViewObjectList.setSizePolicy(sizePolicy)
        self.tableViewObjectList.setObjectName("tableViewObjectList")

   