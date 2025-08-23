# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './attic/FunktionTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_FunktionTab(object):
    def setupUi(self, FunktionTab):
        FunktionTab.setObjectName("FunktionTab")
        FunktionTab.resize(223, 83)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(FunktionTab.sizePolicy().hasHeightForWidth())
        FunktionTab.setSizePolicy(sizePolicy)
        self.gridLayout = QtWidgets.QGridLayout(FunktionTab)
        self.gridLayout.setObjectName("gridLayout")
        self.label = QtWidgets.QLabel(FunktionTab)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)

        self.retranslateUi(FunktionTab)
        QtCore.QMetaObject.connectSlotsByName(FunktionTab)

    def retranslateUi(self, FunktionTab):
        _translate = QtCore.QCoreApplication.translate
        FunktionTab.setWindowTitle(_translate("FunktionTab", "Form"))
        self.label.setText(_translate("FunktionTab", "TextLabel"))
