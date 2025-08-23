# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/IrrigationTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_IrrigationTab(object):
    def setupUi(self, IrrigationTab):
        IrrigationTab.setObjectName("IrrigationTab")
        IrrigationTab.resize(817, 541)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(IrrigationTab.sizePolicy().hasHeightForWidth())
        IrrigationTab.setSizePolicy(sizePolicy)
        self.gridLayout = QtWidgets.QGridLayout(IrrigationTab)
        self.gridLayout.setObjectName("gridLayout")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.groupBox = QtWidgets.QGroupBox(IrrigationTab)
        self.groupBox.setObjectName("groupBox")
        self.formLayout = QtWidgets.QFormLayout(self.groupBox)
        self.formLayout.setObjectName("formLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.LabelRole, self.label)
        self.verticalLayout.addWidget(self.groupBox)
        self.tableViewIrrigation = QtWidgets.QTableView(IrrigationTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewIrrigation.sizePolicy().hasHeightForWidth())
        self.tableViewIrrigation.setSizePolicy(sizePolicy)
        self.tableViewIrrigation.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableViewIrrigation.setObjectName("tableViewIrrigation")
        self.verticalLayout.addWidget(self.tableViewIrrigation)
        self.gridLayout.addLayout(self.verticalLayout, 0, 0, 1, 1)

        self.retranslateUi(IrrigationTab)
        QtCore.QMetaObject.connectSlotsByName(IrrigationTab)

    def retranslateUi(self, IrrigationTab):
        _translate = QtCore.QCoreApplication.translate
        IrrigationTab.setWindowTitle(_translate("IrrigationTab", "Form"))
        self.groupBox.setTitle(_translate("IrrigationTab", "Irrigation"))
        self.label.setText(_translate("IrrigationTab", "This tab is not yet active! Select different irrigation methods and their efficacy, irrigation dates and amounts to water selected land uses."))
