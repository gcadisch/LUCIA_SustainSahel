# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file '.\src\tabs\McTab.ui'
#
# Created: Mon Nov 30 23:31:00 2015
#      by: PyQt4 UI code generator 4.9.6
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtWidgets

try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

try:
    _encoding = QtWidgets.QApplication.UnicodeUTF8
    def _translate(context, text, disambig):
        return QtWidgets.QApplication.translate(context, text, disambig, _encoding)
except AttributeError:
    def _translate(context, text, disambig):
        return QtWidgets.QApplication.translate(context, text, disambig)

class Ui_McTab(object):
    def setupUi(self, McTab):
        McTab.setObjectName(_fromUtf8("McTab"))
        McTab.resize(891, 940)
        self.gridLayout_3 = QtWidgets.QGridLayout(McTab)
        self.gridLayout_3.setObjectName(_fromUtf8("gridLayout_3"))
        self.groupBox = QtWidgets.QGroupBox(McTab)
        self.groupBox.setObjectName(_fromUtf8("groupBox"))
        self.verticalLayout = QtWidgets.QVBoxLayout(self.groupBox)
        self.verticalLayout.setObjectName(_fromUtf8("verticalLayout"))
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName(_fromUtf8("label"))
        self.verticalLayout.addWidget(self.label)
        self.gridLayout_3.addWidget(self.groupBox, 0, 0, 1, 2)
        self.splitter = QtWidgets.QSplitter(McTab)
        self.splitter.setOrientation(QtCore.Qt.Horizontal)
        self.splitter.setObjectName(_fromUtf8("splitter"))
        self.layoutWidget = QtWidgets.QWidget(self.splitter)
        self.layoutWidget.setObjectName(_fromUtf8("layoutWidget"))
        self.verticalLayout_4 = QtWidgets.QVBoxLayout(self.layoutWidget)
        #self.verticalLayout_4.setMargin(0)
        self.verticalLayout_4.setObjectName(_fromUtf8("verticalLayout_4"))
        self.groupBoxPara = QtWidgets.QGroupBox(self.layoutWidget)
        self.groupBoxPara.setMinimumSize(QtCore.QSize(0, 100))
        self.groupBoxPara.setMaximumSize(QtCore.QSize(350, 350))
        self.groupBoxPara.setObjectName(_fromUtf8("groupBoxPara"))
        self.verticalLayout_3 = QtWidgets.QVBoxLayout(self.groupBoxPara)
        self.verticalLayout_3.setObjectName(_fromUtf8("verticalLayout_3"))
        self.verticalLayout_4.addWidget(self.groupBoxPara)
        self.treeWidget = QtWidgets.QTreeWidget(self.splitter)
        self.treeWidget.setColumnCount(4)
        self.treeWidget.setObjectName(_fromUtf8("treeWidget"))
        self.treeWidget.headerItem().setText(0, _fromUtf8("1"))
        self.treeWidget.headerItem().setText(1, _fromUtf8("2"))
        self.treeWidget.headerItem().setText(2, _fromUtf8("3"))
        self.treeWidget.headerItem().setText(3, _fromUtf8("4"))
        self.treeWidget.setMinimumSize(QtCore.QSize(750, 100))
        self.gridLayout_3.addWidget(self.splitter, 1, 0, 1, 2)
        self.pushButtonRun = QtWidgets.QPushButton(McTab)
        self.pushButtonRun.setObjectName(_fromUtf8("pushButtonRun"))
        self.gridLayout_3.addWidget(self.pushButtonRun, 3, 0, 1, 1)
        self.pushButtonShow = QtWidgets.QPushButton(McTab)
        self.pushButtonShow.setObjectName(_fromUtf8("pushButtonShow"))
        self.gridLayout_3.addWidget(self.pushButtonShow, 3, 1, 1, 1)
        self.splitter_2 = QtWidgets.QSplitter(McTab)
        self.splitter_2.setOrientation(QtCore.Qt.Horizontal)
        self.splitter_2.setObjectName(_fromUtf8("splitter_2"))
        self.listWidget = QtWidgets.QListWidget(self.splitter_2)
        self.listWidget.setObjectName(_fromUtf8("listWidget"))
        self.textEdit = QtWidgets.QTextEdit(self.splitter_2)
        self.textEdit.setObjectName(_fromUtf8("textEdit"))
        self.gridLayout_3.addWidget(self.splitter_2, 5, 0, 1, 2)

        self.retranslateUi(McTab)
        QtCore.QMetaObject.connectSlotsByName(McTab)

    def retranslateUi(self, McTab):
        McTab.setWindowTitle(_translate("McTab", "Form", None))
        self.groupBox.setTitle(_translate("McTab", "Description", None))
        self.label.setText(_translate("McTab", "NOTE: First fit a cdf to a given parameter in the FitCDF subtab and then use the output file as input here.\n\n" +
                                      "Following are the steps to perform a Monte Carlo simulation in LUCIA:\n" +
                                      "1. Double click on a parameter and browse to file containing the CDF text file.\n" + 
                                      "2. Tick the checkbox in the Monte Carlo column inorder to include it in the Monte Carlo simulation.\n" +
                                      "3. Type-in a preferred analysis name.\n" +
                                      "4. Type-in the number of Monte Carlo simulations to perform.\n" +
                                      "5. Type-in the number of CPUs to use on this machine.\n" + 
                                      "6. Finally, click \'Run Monte Carlo Simulation\' to start the simulation.\n\n" + 
                                      "Some notes about Monte Carlo:\n" +
                                      "Monte Carlo is performing simulations of a given process by selecting the input parameters randomly from a given distribution.\n" +
                                      "This provides us the variation that we can expect in our final results and by averaging the results (e.g. yield).\n" + 
                                      "Given we perform enough simulations, we can find the mean outcome of the process as well as well as the confidence intervals can also be calculated.\n" +
                                      "Usually, thousands or millions of simulations are required to get stable results.\n" +
                                      "The required number of simulations can be judged by defining some arbitrary critera.\n" +
                                      "Some tricks are also available to reduce the number of required simulations.\n" +
                                      "These capabilities will be added later on.", None))
        self.groupBoxPara.setTitle(_translate("McTab", "Parameter name:", None))
        self.pushButtonRun.setText(_translate("McTab", "Run Monte Carlo Simulation", None))
        self.pushButtonShow.setText(_translate("McTab", "Select Results Folders", None))

