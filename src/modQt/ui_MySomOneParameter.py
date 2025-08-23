# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/modQt/MySomOneParameter.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_MySomOneParameter(object):
    def setupUi(self, MySomOneParameter):
        MySomOneParameter.setObjectName("MySomOneParameter")
        MySomOneParameter.resize(400, 300)
        self.gridLayout = QtWidgets.QGridLayout(MySomOneParameter)
        self.gridLayout.setObjectName("gridLayout")
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setSizeConstraint(QtWidgets.QLayout.SetMaximumSize)
        self.horizontalLayout.setObjectName("horizontalLayout")
        spacerItem = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem)
        self.label = QtWidgets.QLabel(MySomOneParameter)
        self.label.setObjectName("label")
        self.horizontalLayout.addWidget(self.label)
        self.label_2 = QtWidgets.QLabel(MySomOneParameter)
        self.label_2.setObjectName("label_2")
        self.horizontalLayout.addWidget(self.label_2)
        self.gridLayout.addLayout(self.horizontalLayout, 0, 0, 1, 1)

        self.retranslateUi(MySomOneParameter)
        QtCore.QMetaObject.connectSlotsByName(MySomOneParameter)

    def retranslateUi(self, MySomOneParameter):
        _translate = QtCore.QCoreApplication.translate
        MySomOneParameter.setWindowTitle(_translate("MySomOneParameter", "Form"))
        self.label.setText(_translate("MySomOneParameter", "name"))
        self.label_2.setText(_translate("MySomOneParameter", "einheit"))
