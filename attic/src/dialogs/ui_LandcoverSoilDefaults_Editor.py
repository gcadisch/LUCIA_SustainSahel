# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/LandcoverSoilDefaults_Editor.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_LandcoverSoilDefaults_Editor(object):
    def setupUi(self, LandcoverSoilDefaults_Editor):
        LandcoverSoilDefaults_Editor.setObjectName("LandcoverSoilDefaults_Editor")
        LandcoverSoilDefaults_Editor.resize(546, 551)
        self.gridLayout = QtWidgets.QGridLayout(LandcoverSoilDefaults_Editor)
        self.gridLayout.setObjectName("gridLayout")
        self.labelCurrentPath = QtWidgets.QLabel(LandcoverSoilDefaults_Editor)
        self.labelCurrentPath.setObjectName("labelCurrentPath")
        self.gridLayout.addWidget(self.labelCurrentPath, 0, 0, 1, 2)
        self.listWidgetClasses = QtWidgets.QListWidget(LandcoverSoilDefaults_Editor)
        self.listWidgetClasses.setObjectName("listWidgetClasses")
        self.gridLayout.addWidget(self.listWidgetClasses, 2, 0, 1, 2)
        self.textEdit = QtWidgets.QTextEdit(LandcoverSoilDefaults_Editor)
        self.textEdit.setObjectName("textEdit")
        self.gridLayout.addWidget(self.textEdit, 5, 0, 2, 1)
        self.labelParameters = QtWidgets.QLabel(LandcoverSoilDefaults_Editor)
        self.labelParameters.setObjectName("labelParameters")
        self.gridLayout.addWidget(self.labelParameters, 4, 1, 1, 1)
        self.labelDescription = QtWidgets.QLabel(LandcoverSoilDefaults_Editor)
        self.labelDescription.setObjectName("labelDescription")
        self.gridLayout.addWidget(self.labelDescription, 4, 0, 1, 1)
        self.labelClasses = QtWidgets.QLabel(LandcoverSoilDefaults_Editor)
        self.labelClasses.setObjectName("labelClasses")
        self.gridLayout.addWidget(self.labelClasses, 1, 0, 1, 1)
        self.pushButton = QtWidgets.QPushButton(LandcoverSoilDefaults_Editor)
        self.pushButton.setObjectName("pushButton")
        self.gridLayout.addWidget(self.pushButton, 3, 0, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(296, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem, 3, 1, 1, 1)
        self.listWidgetParameters = QtWidgets.QListWidget(LandcoverSoilDefaults_Editor)
        self.listWidgetParameters.setObjectName("listWidgetParameters")
        self.gridLayout.addWidget(self.listWidgetParameters, 5, 1, 2, 1)

        self.retranslateUi(LandcoverSoilDefaults_Editor)
        QtCore.QMetaObject.connectSlotsByName(LandcoverSoilDefaults_Editor)

    def retranslateUi(self, LandcoverSoilDefaults_Editor):
        _translate = QtCore.QCoreApplication.translate
        LandcoverSoilDefaults_Editor.setWindowTitle(_translate("LandcoverSoilDefaults_Editor", "Dialog"))
        self.labelCurrentPath.setText(_translate("LandcoverSoilDefaults_Editor", "Selected Path:"))
        self.labelParameters.setText(_translate("LandcoverSoilDefaults_Editor", "Class parameter"))
        self.labelDescription.setText(_translate("LandcoverSoilDefaults_Editor", "Class description text"))
        self.labelClasses.setText(_translate("LandcoverSoilDefaults_Editor", "Soil and Landcover Classes"))
        self.pushButton.setText(_translate("LandcoverSoilDefaults_Editor", "Open Defaults"))
