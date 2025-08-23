# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/ModulesTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_ModulesTab(object):
    def setupUi(self, ModulesTab):
        ModulesTab.setObjectName("ModulesTab")
        ModulesTab.resize(1108, 495)
        self.gridLayout_2 = QtWidgets.QGridLayout(ModulesTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.groupBox_2 = QtWidgets.QGroupBox(ModulesTab)
        self.groupBox_2.setObjectName("groupBox_2")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout(self.groupBox_2)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.label_3 = QtWidgets.QLabel(self.groupBox_2)
        self.label_3.setWordWrap(True)
        self.label_3.setObjectName("label_3")
        self.verticalLayout_2.addWidget(self.label_3)
        self.verticalLayout.addWidget(self.groupBox_2)
        self.groupBox = QtWidgets.QGroupBox(ModulesTab)
        self.groupBox.setObjectName("groupBox")
        self.verticalLayout_3 = QtWidgets.QVBoxLayout(self.groupBox)
        self.verticalLayout_3.setObjectName("verticalLayout_3")
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.grasslandCheckbox = QtWidgets.QCheckBox(self.groupBox)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.grasslandCheckbox.sizePolicy().hasHeightForWidth())
        self.grasslandCheckbox.setSizePolicy(sizePolicy)
        self.grasslandCheckbox.setObjectName("grasslandCheckbox")
        self.horizontalLayout.addWidget(self.grasslandCheckbox)
        self.label = QtWidgets.QLabel(self.groupBox)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(4)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label.sizePolicy().hasHeightForWidth())
        self.label.setSizePolicy(sizePolicy)
        self.label.setWordWrap(True)
        self.label.setObjectName("label")
        self.horizontalLayout.addWidget(self.label)
        self.verticalLayout_3.addLayout(self.horizontalLayout)
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        self.erosionCheckbox = QtWidgets.QCheckBox(self.groupBox)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.erosionCheckbox.sizePolicy().hasHeightForWidth())
        self.erosionCheckbox.setSizePolicy(sizePolicy)
        self.erosionCheckbox.setObjectName("erosionCheckbox")
        self.horizontalLayout_2.addWidget(self.erosionCheckbox)
        self.label_2 = QtWidgets.QLabel(self.groupBox)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(4)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label_2.sizePolicy().hasHeightForWidth())
        self.label_2.setSizePolicy(sizePolicy)
        self.label_2.setWordWrap(True)
        self.label_2.setObjectName("label_2")
        self.horizontalLayout_2.addWidget(self.label_2)
        self.verticalLayout_3.addLayout(self.horizontalLayout_2)
        spacerItem = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_3.addItem(spacerItem)
        self.verticalLayout.addWidget(self.groupBox)
        self.gridLayout_2.addLayout(self.verticalLayout, 0, 0, 1, 1)

        self.retranslateUi(ModulesTab)
        QtCore.QMetaObject.connectSlotsByName(ModulesTab)

    def retranslateUi(self, ModulesTab):
        _translate = QtCore.QCoreApplication.translate
        ModulesTab.setWindowTitle(_translate("ModulesTab", "Modules"))
        self.groupBox_2.setTitle(_translate("ModulesTab", "Plug-in external modules"))
        self.label_3.setText(_translate("ModulesTab", "<html><head/><body><p>Please select additional modules to be plugged into the core LUCIA engine.</p></body></html>"))
        self.groupBox.setTitle(_translate("ModulesTab", "Active Modules"))
        self.grasslandCheckbox.setText(_translate("ModulesTab", "Dormancy"))
        self.label.setText(_translate("ModulesTab", "<html><head/><body><p>Module by Benjamin Warth that regulates temperature sum counts in case of dormancy (all other components of dormancy and reserve pools have been included in the core module)</p></body></html>"))
        self.erosionCheckbox.setText(_translate("ModulesTab", "Erosion"))
        self.label_2.setText(_translate("ModulesTab", "<html><head/><body><p>ERODEP: a module based on Lippe at al. (2014) that includes texture-specific sediment transport and deposition following the Rose concept. (LUCIA erosion / deposition does not account for different texture fractions).</p></body></html>"))
