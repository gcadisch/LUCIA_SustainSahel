# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import math
import re
import shutil
from subprocess import Popen

import numpy
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import Qt as QtCore_Qt
from PyQt5.QtGui import QDoubleValidator, QValidator, QIntValidator
from PyQt5.Qt import Qt, QTreeWidgetItemIterator
from PyQt5.QtWidgets import QWidget, QTreeWidgetItem, QSpinBox, QDoubleSpinBox, \
                        QPushButton, QRadioButton, QButtonGroup,\
                        QMessageBox, QGroupBox, QAbstractItemView,\
                        QListView, QFileDialog, QLabel, QLineEdit, \
                        QHBoxLayout, QVBoxLayout, QDialog

import src.globals as GLOBAL_VAR
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str
from src.tabs import ui_SensitivityTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

class SensitivityTab(QWidget, ui_SensitivityTab.Ui_SensitivityTab):

    def __init__(self, mainWindow, _model, _soilmodel, _mgmt_model, parent=None):
        super(SensitivityTab, self).__init__(parent)
        self.setupUi(self)
        self.mainwindow = mainWindow
        self.model = _model
        self.soilmodel = _soilmodel
        self.mgmt_model = _mgmt_model
        self.para_dict = {}
        self._var_col_idx = 1 # column index of variable names in tree widget
        self.groupBoxRange.setTitle("Config")
        self.groupBoxManuel.setTitle("Insert values manually:")
        self.configLayout = self.groupBoxRange.layout()
        self.manualLayout = self.groupBoxManuel.layout()
        self.verticalLayoutGroupBox = self.groupBoxPara.layout()

        self.textEdit.hide()

        self.finalList = []

        self.buttonGroup = QButtonGroup()
        self.buttonGroup.buttonClicked.connect(self.resetLandcoverGroupBox)

        self.groupBoxManuel.setChecked(False)
        self.fill_list(self.soilmodel)
        self.fill_list(self.model)
#         self.fill_list(self.mgmt_model)

        self.treeWidget.setColumnCount(3)

        self.doubleSpinBoxMin = QDoubleSpinBox()
        self.doubleSpinBoxMax = QDoubleSpinBox()

        self.doubleSpinBoxMin.setMaximumSize(150, 30)
        self.doubleSpinBoxMin.setMinimumSize(150, 30)

        self.doubleSpinBoxMax.setMaximumSize(150, 30)
        self.doubleSpinBoxMax.setMinimumSize(150, 30)

        self.spinBoxSteps = QSpinBox()

        self.spinBoxSteps.setMaximumSize(150, 30)
        self.spinBoxSteps.setMinimumSize(150, 30)

        self.labelRange = QLabel("Range Min - Max:")

        self.labelSteps = QLabel("Steps:")

        self.labelManualWrongValues = QLabel("")
        self.labelManual = QLabel("Comma-separated values")

        self.lineEditManuel = QLineEdit()

        self.lineEditManuel.setMinimumSize(150, 30)
        self.lineEditManuel.setMaximumSize(300, 30)

        self.pushButtonReset = QPushButton("Reset Current")

        self.n_cpus = QLineEdit()
        self.n_cpus.setText("1")
        self.n_cpus.setMaximumSize(50, 30)
        self.n_cpus.setMinimumSize(60, 30)
        self.n_cpus.setValidator(QIntValidator())

        self.n_cpus_label = QLabel("# of CPUs to use:")
        self.n_cpus_label.setStyleSheet('QLabel { color: %s; font: bold; }' % "#000000")


        hbox = QHBoxLayout()


        self.labelAnalyse = QLabel("Analysis Name:")
        self.labelAnalyse.setStyleSheet('QLabel { color: %s; font: bold; }' % "#000000")

        self.lineEditName = QLineEdit()
        self.lineEditName.setMaxLength(20)
        #self.lineEditName.setInputMask(str('N'* 20))
        self.lineEditName.clear()
        self.lineEditName.home(True)
        self.lineEditName.setPlaceholderText("Enter a name for the analysis")
        self.lineEditName.setMaximumSize(160, 30)
        self.lineEditName.setMinimumSize(80, 30)

        hbox = QHBoxLayout()
        hbox.addWidget(self.labelAnalyse)
        hbox.addSpacing(5)
        hbox.addWidget(self.lineEditName)
        hbox.addSpacing(5)
        hbox.addWidget(self.n_cpus_label)
        hbox.addSpacing(5)
        hbox.addWidget(self.n_cpus)
        hbox.addStretch()
        self.verticalLayoutGroupBox.insertLayout(0, hbox)

        self.labelCurrentPara = QLabel("No parameter selected")
        color = '#00aa00'
        self.labelCurrentPara.setStyleSheet('QLabel { color: %s; font: bold; }' % color)


        hbox = QHBoxLayout()
        hbox.addWidget(QLabel("Selected Parameter:"))
        hbox.addSpacing(5)
        hbox.addWidget(self.labelCurrentPara)
        hbox.addStretch()
        self.verticalLayoutGroupBox.insertLayout(0, hbox)


        self.configLayout.addWidget(self.labelRange, self.configLayout.rowCount(), 0)
        r = self.configLayout.rowCount()
        self.configLayout.addWidget(self.doubleSpinBoxMin, r, 0)
        self.configLayout.addWidget(self.doubleSpinBoxMax, r, 1)

        self.configLayout.addWidget(self.labelSteps, self.configLayout.rowCount(), 0)
        r = self.configLayout.rowCount()
        self.configLayout.addWidget(self.spinBoxSteps, r, 0)
        self.labelPreView = QLabel("Pre-View:")

        self.configLayout.addWidget(self.labelPreView, r, 1)
        self.configLayout.addWidget(self.pushButtonReset, self.configLayout.rowCount(), 0)

        r = self.manualLayout.rowCount()
        self.manualLayout.addWidget(self.labelManual, r, 0)
        self.manualLayout.addWidget(self.labelManualWrongValues, r, 1)

        self.manualLayout.addWidget(self.lineEditManuel, self.manualLayout.rowCount(), 0, 1, 2)

        self.initMinMaxSpinBox()
        self.initSpinBoxStepWidth()

        self.groupBoxRange.toggled.connect(self.enableInputSelection)
        self.groupBoxManuel.toggled.connect(self.enableInputSelection)

        self.doubleSpinBoxMax.valueChanged.connect(self.initSpinBoxStepWidth)
        self.doubleSpinBoxMin.valueChanged.connect(self.initSpinBoxStepWidth)

        self.spinBoxSteps.valueChanged.connect(self.calculateRange)

        self.pushButtonReset.clicked.connect(self.a_item_selected)
        self.treeWidget.itemSelectionChanged.connect(self.a_item_selected)
        self.pushButtonShow.released.connect(self.show_result)
        self.pushButtonRun.released.connect(self.run_analyse)

        self.lineEditManuel.textChanged.connect(self.check_state)
        self.lineEditManuel.textChanged.emit(self.lineEditManuel.text())
        self.lineEditName.textChanged.connect(self.lineEditNameReset)

        for item in [self.pushButtonReset]:
            item.released.connect(self.setDirty)

        self.lineEditName.textChanged.connect(self.setDirty)
        self.lineEditManuel.textChanged.connect(self.setDirty)

        for item in [self.spinBoxSteps, self.doubleSpinBoxMax, self.doubleSpinBoxMin]:
            item.valueChanged.connect(self.setDirty)

        self.lineEditName.cursorPositionChanged.connect(self.setCursorLineEdit)

        self.a_item_selected()

        self.groupBoxLandCover.setStyleSheet("QGroupBox {   background-color: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #f6989d, stop: 1 #FFFFFF);} QGroupBox::title {color: black}")
        self.groupBoxLandCover.setTitle("Select Land Cover:")
        self.lineEditName.setStyleSheet('QLineEdit { background-color: #f6989d }')

        self.listWidget.itemDoubleClicked.connect(self.startAguila)
        self.checkIfRunCanStart()

        self.treeWidget.setSortingEnabled(True)
        self.treeWidget.sortByColumn(1, QtCore_Qt.AscendingOrder)

        self.dirty = False
        return

    def isDirty(self):
        return self.dirty

    def setDirty(self):
        self.dirty = True
        return

    def saveMe(self):
        _saved = self.save()
        self.dirty = False
        return _saved

    def save(self):
        successfullSaved = None
        self.tabName = self.objectName()
        Settings.clearTabData(self.tabName, self.mainwindow.getScenarioSettingsFile())
        listElementStrings = []

        saveString = ''

        saveString += "<" + self.tabName + " "
        name = "VariationName"
        value = str(self.lineEditName.text())
        saveString += name + "=\"" + value + "\" "

        name = "ncpus"
        value = str(self.n_cpus.text())
        saveString += name + "=\"" + value + "\" "

        name = "SelectedItemIndex"
        value = str(self.treeWidget.indexOfTopLevelItem(self.treeWidget.currentItem()))
        saveString += name + "=\"" + value + "\" "

        name = "SelectedSoilLandCoverIndex"
        value = str(self.getSelectedLandCoverID())
        saveString += name + "=\"" + value + "\" "

        current_item = self.treeWidget.currentItem()
        if current_item:
            para = self.para_dict[qt_to_str(current_item.data(self._var_col_idx, Qt.DisplayRole))]
            name = "SelectedParameterName"
            value = str(para.getIdentifier())
            saveString += name + "=\"" + value + "\" "

        name = "MaxRangeValue"
        value = str(self.doubleSpinBoxMax.value())
        saveString += name + "=\"" + value + "\" "

        name = "MinRangeValue"
        value = str(self.doubleSpinBoxMin.value())
        saveString += name + "=\"" + value + "\" "

        name = "StepsRangeValue"
        value = str(self.spinBoxSteps.value())
        saveString += name + "=\"" + value + "\" "

        name = "groupBoxRange"
        value = str(self.groupBoxRange.isChecked())
        saveString += name + "=\"" + value + "\" "

        name = "grouBoxManu"
        value = str(self.groupBoxManuel.isChecked())
        saveString += name + "=\"" + value + "\" "

        name = "manuValueList"
        value = str(self.lineEditManuel.text())
        saveString += name + "=\"" + value + "\" "

        saveString += " />" #close objects
        listElementStrings.append(saveString)

        successfullSaved = Settings.saveTabData(self.tabName, self.mainwindow.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def restore(self):
        self.tabName = self.objectName()
        try:
            a_list = Settings.readTabData(self.tabName, self.mainwindow.getScenarioSettingsFile())
            if len(a_list) > 0:
                if "VariationName" in a_list[0]:
                    self.lineEditName.setText(a_list[0]["VariationName"])

                if "ncpus" in a_list[0]:
                    self.n_cpus.setText(a_list[0]["ncpus"])

                if "SelectedParameterName" in a_list[0]:
                    data = a_list[0]["SelectedParameterName"]

                    for i in self.para_dict.values():
                        if data == i.getIdentifier():
                            item = None
                            it = QTreeWidgetItemIterator(self.treeWidget)
                            while it.value():

                                if str(i.getHeader()).replace("\n", " ") == it.value().text(1):
                                    item = it
                                    break
                                it += 1
                            if item:
                                self.treeWidget.setCurrentItem(item.value())

                if "SelectedSoilLandCoverIndex" in a_list[0]:
                    try:
                        id = int(a_list[0]["SelectedSoilLandCoverIndex"])
                        self.selectLandcoverID(id)
                    except ValueError:
                        pass

                if "MaxRangeValue" in a_list[0]:
                    try:
                        value = float(a_list[0]["MaxRangeValue"])
                        self.doubleSpinBoxMax.setValue(value)
                    except ValueError:
                        pass

                if "MinRangeValue" in a_list[0]:
                    try:
                        value = float(a_list[0]["MinRangeValue"])
                        self.doubleSpinBoxMin.setValue(value)
                    except ValueError:
                        pass

                if "StepsRangeValue" in a_list[0]:
                    try:
                        value = int(a_list[0]["StepsRangeValue"])
                        self.spinBoxSteps.setValue(value)
                    except ValueError:
                        pass

                if "manuValueList" in a_list[0]:
                    try:
                        value = a_list[0]["manuValueList"]
                        self.lineEditManuel.setText(value)
                    except ValueError:
                        pass

                if "groupBoxRange" in a_list[0]:
                    try:
                        value = a_list[0]["groupBoxRange"]
                        if value == "True":
                            self.groupBoxRange.setChecked(True)
                            self.calculateRange()
                        else:
                            self.groupBoxRange.setChecked(False)
                    except ValueError:
                        pass

                if "grouBoxManu" in a_list[0]:
                    try:
                        value = a_list[0]["grouBoxManu"]
                        if value == "True":
                            self.groupBoxManuel.setChecked(True)
                            self.lineEditManuel.textChanged.emit(self.lineEditManuel.text())
                        else:
                            self.groupBoxManuel.setChecked(False)
                    except ValueError:
                        pass

        except (KeyError) as e:
            DebugAndLog.writeLog("restore {0} error: {1}".format(self.tabName, str(e)))

#         self.tableWidget.itemChanged.connect(self.setDirty)
        self.checkIfRunCanStart()
        self.dirty = False
        return

    def checkIfRunCanStart(self):
        self.pushButtonRun.setStyleSheet(QPushButton().styleSheet())
        self.pushButtonRun.setEnabled(False)
        t = str(self.lineEditName.text()).strip()
        if t and self.getSelectedLandCoverID() > 0:
            self.pushButtonRun.setEnabled(True)
            self.pushButtonRun.setStyleSheet('QPushButton { background-color: green }')
            self.groupBoxLandCover.setStyleSheet(QGroupBox().styleSheet())
        return

    def setCursorLineEdit(self, old, new):
        if len(self.lineEditName.text()) == 0:
            self.lineEditName.home(True)
#             self.lineEditName.blockSignals(True)
#             self.lineEditName.setCursorPosition(1)
#             self.lineEditName.blockSignals(False)
        return

    def lineEditNameReset(self, text):
        self.checkIfRunCanStart()
        if len(text) == 0:
            self.lineEditName.setStyleSheet('QLineEdit { background-color: #f6989d }')
        else:
            self.lineEditName.setStyleSheet(QLineEdit().styleSheet())
        return

    def resetLandcoverGroupBox(self, id):
        self.checkIfRunCanStart()
        self.groupBoxLandCover.setStyleSheet(QGroupBox().styleSheet())
        return

    def check_state(self, *args, **kwargs):
        self.labelManualWrongValues.clear()
        sender = self.sender()
        valueList = str(sender.text()).split(",")
        valueList = [x.strip() for x in valueList]
#        pdb.set_trace()
        try:
            current_item = self.treeWidget.currentItem()
            if current_item is None:
                return
            para = self.para_dict[qt_to_str(current_item.data(self._var_col_idx, Qt.DisplayRole))]
        except Exception as msg:
            print('SensitivityTab: Warning: ' + str(msg))
            return
        min = para.getEditorRange()[0]
        max = para.getEditorRange()[1]

        digits = para.getEditorDigits()
        double_or_int = para.getEditorType()
        if double_or_int == 0:
            validator = QIntValidator()
            validator.setRange(int(min), int(max))
        else:
            validator = QDoubleValidator()
            validator.setRange(min, max, digits)


        a_error = False
        wrongValue = "faulty value(s):"
        for value in valueList:
            if not value:
                continue
            state = validator.validate(qt_to_str(value), 0)[0]
            if state == QValidator.Acceptable:
                color = '#c4df9b' # green
            elif state == QValidator.Intermediate:
                color = '#fff79a' # yellow
                a_error = True
                wrongValue += value
            else:
                color = '#f6989d' # red
                a_error = True
                wrongValue += value

            sender.setStyleSheet('QLineEdit { background-color: %s }' % color)
        if a_error:
            sender.setStyleSheet('QLineEdit { background-color: #f6989d }')
            self.labelManualWrongValues.setText(wrongValue)
        else:
            self.finalList = valueList
            self.printPreView(valueList)
            self.printWholeList(valueList)
        return

    def printPreView(self, a_list):
        min = 1
        max = 5
        if len(a_list) == min:
            t = "PreView:"
            for i, value in enumerate(a_list):
                t += "{0}".format(value)

        elif len(a_list) > min and len(a_list) <= max:
            t = "PreView:"
            for i, value in enumerate(a_list):
                t += "{0},".format(value)
#                 if i < (len(a_list) - 1):
#                     t += ",\n"

        if len(a_list) > max:
            t = "PreView:{0},{1},{2},...,{3},{4},{5}".format(a_list[0], a_list[1], a_list[2], a_list[len(a_list) - 3], a_list[len(a_list) - 2], a_list[len(a_list) - 1])
     #       t = "PreView:{0},{1},{2},...,{3},{4},{5}".format(a_list[0], a_list[1], a_list[2], a_list[len(a_list) - 3], a_list[len(a_list) - 2], a_list[len(a_list) - 1])
        self.labelPreView.setText(t)
        return

    def calculateRange(self):
        start = self.doubleSpinBoxMin.value()
        stop = self.doubleSpinBoxMax.value()
		# Changed by CM 23/05/2021, because it threw an error for negativ num values
        # num = self.spinBoxSteps.value()
        num = max(1, self.spinBoxSteps.value())

        if int(self.doubleSpinBoxMax.singleStep()) == 1:
            nl = numpy.linspace(int(start), int(stop), num, True)
            a_list = [int(x) for x in nl]
        else:
            nl = numpy.linspace(start, stop, num, True)
            digits = self.doubleSpinBoxMax.decimals()
            a_list = [round(x, digits) for x in nl]

        self.finalList = a_list
        self.printPreView(a_list)
        self.printWholeList(a_list)
        return

    def printWholeList(self, a_list):
        return
        self.textEdit.clear()
        if len(a_list) > 10000:
            self.textEdit.setText(str("Liste ist zu lang ...."))
            return
        t = ""
        for i, value in enumerate(a_list):
            t += "{0},".format(value)
            if i % 5 == 4:
                t += "\n"
        self.textEdit.setText(str(a_list))
        if len(a_list) != len(set(a_list)):
            print("Achtung !!!!!!!!:  " + str(len(a_list)), str(len(set(a_list))))
        return

    def enableInputSelection(self, flag):
        sender = self.sender()

        self.groupBoxRange.blockSignals(True)
        self.groupBoxManuel.blockSignals(True)

        if sender == self.groupBoxManuel:
            self.groupBoxRange.setChecked(not flag)
        elif sender == self.groupBoxRange:
            self.groupBoxManuel.setChecked(not flag)

        self.groupBoxRange.blockSignals(False)
        self.groupBoxManuel.blockSignals(False)
        return

    def replace_N_with(self, the_string, count, with_string):
        new_String = ""
        word_list = the_string.split(" ")
        for i in range(len(word_list)):
            if i % 3 == 0 and i > 0:
                new_String = new_String.strip()
                new_String += with_string

            new_String += word_list[i]
            new_String += " "
        return new_String.strip()

    def initMinMaxSpinBox(self, item=None):
#         if not item:
#             item = self.treeWidget.topLevelItem(random.randint(0, len(self.para_dict)))
#
        if not item:
            return

        self.treeWidget.blockSignals(True)
        self.treeWidget.setCurrentItem(item)
        self.treeWidget.scrollToItem(item)

        self.treeWidget.blockSignals(False)

        para = self.para_dict[qt_to_str(self.treeWidget.currentItem().data(self._var_col_idx, Qt.DisplayRole))]

        #self.labelCurrentPara.setText("\t" + self.replace_N_with(unicode(para.getToolTip()), 3, "\n\t"))
        self.labelCurrentPara.setText(para.getToolTip())

        if para.getEditorType() == 0:
            self.doubleSpinBoxMin.setDecimals(0)
            self.doubleSpinBoxMax.setDecimals(0)
        else:
            self.doubleSpinBoxMin.setDecimals(para.getEditorDigits())
            self.doubleSpinBoxMax.setDecimals(para.getEditorDigits())

        stepSize = para.getEditorStepSize()
        self.labelSteps.setText("Steps:   --   smallest step size: {0}".format(stepSize))
        self.doubleSpinBoxMin.setSingleStep(stepSize)
        self.doubleSpinBoxMax.setSingleStep(stepSize)

        min = para.getEditorRange()[0]
        max = para.getEditorRange()[1]

        self.doubleSpinBoxMin.setRange(min, max)
        self.doubleSpinBoxMax.setRange(min, max)

        self.doubleSpinBoxMin.setValue(para.getEditorRange()[0])
        self.doubleSpinBoxMax.setValue(para.getEditorRange()[1])
        return

    def initSpinBoxStepWidth(self):
        min = self.doubleSpinBoxMin.value()
        max = self.doubleSpinBoxMax.value()
        singleStep = self.doubleSpinBoxMin.singleStep()

        self.doubleSpinBoxMin.setMaximum(max - singleStep)
        self.doubleSpinBoxMax.setMinimum(min + singleStep)

        self.spinBoxSteps.setSingleStep(1)

        new_max = int((max - min) / singleStep) + 1

        self.spinBoxSteps.setMinimum(1)
        self.spinBoxSteps.setMaximum(new_max)

        self.spinBoxSteps.blockSignals(True)
        self.spinBoxSteps.setValue(new_max)
        self.spinBoxSteps.blockSignals(False)
        return

    def a_item_selected(self):
#        pdb.set_trace()
        item = self.treeWidget.currentItem()
        if item:
            para = self.para_dict[qt_to_str(item.data(self._var_col_idx, Qt.DisplayRole))]
            if para.getVariationType() == "soil":
                self.fill_landcover(self.soilmodel)
            elif para.getVariationType() == "landcover":
                self.fill_landcover(self.model)
            elif para.getVariationType() == "som":
                print("SOM Parameter noch implementieren")

            self.initMinMaxSpinBox(item)
            self.initSpinBoxStepWidth()
            self.calculateRange()
        return

    def extractTimeSteps(self, contentList, out_file):
        return_int = None
        non_dec = re.compile(r'[^\d]+')
        tmp_list = []
        for file in contentList:
            if out_file in file:
                tmp_list.append(file)

        if len(tmp_list) > 0:
            if '_' in out_file:
                p = -10
                for tmp in tmp_list:
                    second_part = tmp.split('_')[1]
                    second_part = non_dec.sub("", second_part)
                    tmp_p = int(second_part)
                    if tmp_p > p:
                        p = tmp_p
            else:
                p = non_dec.sub("", tmp_list[-1])
            try:
                return_int = int(p)
            except ValueError as why:
                print('Error in extractTimeSteps of SensitivityTab:', why)
                return_int = 1
        return return_int

    def displaymatch(self, match):
        if match is None:
            return None
        return match.group(0)

    def generateFileList(self, fileList):
        p = set()
        non_dec = re.compile(r'[\D]+')
        for file in fileList:
            p.add(self.displaymatch(non_dec.match(file)))

        if None in p:
            p.remove(None)
        return list(p)

    def show_result(self):
        self.listWidget.clear()
        analyse_name = str(self.lineEditName.text()).strip()
        if analyse_name:
            path = os.path.join(str(self.mainwindow.getCurrentScenarioMapPath()), analyse_name, "outputs")
        else:
            path = os.path.join(str(self.mainwindow.getCurrentScenarioMapPath()))
        if not os.path.isdir(path):
            path = os.path.join(str(self.mainwindow.getCurrentScenarioMapPath()))
            
        directory_contents = os.listdir(path)
        dirs = []
        for item in directory_contents:
            if os.path.isdir(os.path.join(path, item)):
                dirs.append(item)
        dirs.sort()

        dlg = ChecklistDialog('Choose Folders', dirs, checked=False, parent=self)
        if dlg.exec_() != QtWidgets.QDialog.Accepted:
            return

        # w = QFileDialog(self)
        # #w.setOption(QFileDialog.DontUseNativeDialog,True)
        # w.setDirectory(path)
        # w.setFileMode(QFileDialog.DirectoryOnly)
        # listView = w.findChild(QListView, 'listView')
        # if listView:
        #     listView.setSelectionMode(QAbstractItemView.ExtendedSelection)
        # w.exec_()

        self.selectedFolderList = []
        self.folderContent = []

        tmp_list = []
        for folder in dlg.choices:
            tmp_list.append(os.path.join(path, folder))
        
        flag = True
        if len(tmp_list) > 0:
            # check if there's something in there
            # toss out empty folders
            for folder in tmp_list:
                if len(os.listdir(folder)) > 0:
                    self.selectedFolderList.append(folder)
                    if flag: # save only the first content of the folder
                        self.folderContent = os.listdir(folder)
                        flag = False

#            dir = os.path.dirname(str(self.selectedFolderList[0]))
#            lFolders = [ name for name in os.listdir(dir) if os.path.isdir(os.path.join(dir, name)) ]

            l = self.generateFileList(self.folderContent)
            self.listWidget.addItems(l)
        return

    def startAguila(self, list_widget_item):
        out_file = qt_to_str(list_widget_item.data(Qt.DisplayRole))
        aguila = self.mainwindow.profile.listFiles[GLOBAL_VAR.AGUILA]
        range_str = str("{")
        for index, filePath in enumerate(self.selectedFolderList):
            range_str += str("{0}").format(filePath)
            if index < (len(self.selectedFolderList) - 1):
                range_str += ","
        range_str += str("}")

        resolution = "{0}x{1}".format(self.getRow_Line_Aguila(len(self.selectedFolderList))[0], self.getRow_Line_Aguila(len(self.selectedFolderList))[1])
        if True:
            out_file = out_file.rstrip('0123456789.')
            self.folderContent.sort()
            last_step = self.extractTimeSteps(self.folderContent, out_file)
            if not last_step:
                last_step = self.mainwindow.getCurrentTabByName("managementTab")._spinBoxTimesteps.value()
            timestep_range = '[0,{0}]'.format(last_step)
            if '_' in out_file:
                argument_list = [aguila, "--scenarios", range_str, "--quantiles", "[0.1,0.9,0.1]", "--timesteps", timestep_range, "-m", resolution, out_file.rstrip('0123456789._')]
            else:
                argument_list = [aguila, "--scenarios", range_str, "--timesteps", timestep_range, "-m", resolution, out_file]
        else:
            argument_list = [aguila, "-n", range_str, "-m", resolution, out_file]

        Popen(argument_list, cwd=str(self.mainwindow.getCurrentScenarioMapPath()))
        return

    def getRow_Line_Aguila(self, count):
        rows = math.ceil(count**0.5)
        cols = max(1, math.ceil(count / rows))
        return (int(rows), int(cols))

    def run_analyse(self):
        self.listWidget.clear()
        dir = str(self.mainwindow.getCurrentScenarioMapPath())

        lFolders = [name for name in os.listdir(dir) if os.path.isdir(os.path.join(dir, name))]
        newList = []

        for folder in lFolders:
            try:
                int(folder)
                newList.append(os.path.join(dir, folder))
            except ValueError:
                pass
        if len(newList) > 0:
            QMessageBox.information(QWidget(),
                                    "Information",
                                    "It is necessary to clean up your map folder ...",
                                    buttons=(QMessageBox.Ok),
                                    defaultButton=QMessageBox.Ok)

        for folder in newList:
            try:
                shutil.rmtree(folder)
            except (shutil.Error, IOError) as why:
                QMessageBox.critical(QWidget(), "Error", "Clean up map folder failed ...\n" + str(why), buttons=QMessageBox.Ok)

        # remove the scenario folder. it may has lookuptables with invalid values from some
            # erroneous run, that can cause a problem.
        try:
            scen_dir = os.path.join(dir, str(self.lineEditName.text()))
            if os.path.exists(scen_dir):
                shutil.rmtree(scen_dir)
                #print('Removed previous run directory:', scen_dir)
        except Exception as msg:
            print('Could not remove previous run directory. ERROR:', msg)

        self.mainwindow.runSensitivityAnalysis()
        return

    def fill_landcover(self, a_model):
        try:
            lengends = a_model.getLegends()
            l = self.groupBoxLandCover.layout()
            #l = self.scroll.layout()

            child = l.takeAt(0)
            while child:
                l.removeWidget(child.widget())
                self.buttonGroup.removeButton(child.widget())
                child.widget().deleteLater()
                child = l.takeAt(0)

            for key, value in lengends.items():
                radioButton = QRadioButton(value)
                self.groupBoxLandCover.layout().addWidget(radioButton)
                #self.scroll.layout().addWidget(radioButton)
                self.buttonGroup.addButton(radioButton)
                self.buttonGroup.setId(radioButton, int(key))

            #self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            #self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            #self.scroll.setWidgetResizable(True)
            #self.verticalLayout_2.addStretch()

        except Exception as msg:
            print(r'SensitivityTab/fill_landCover error:', msg)
        return

    def fill_list(self, a_model):

        objectList = a_model.getObjectList()
        true_list = []
        if objectList:
            for i in objectList[0].getParaList():
                if i.getVariationIsTrue():
#                     self.para_dict.append(i)
                    true_list.append(i)
                    self.para_dict[str(i.getHeader()).replace("\n", " ")] = i

        for i, k in enumerate(true_list):
            l = []
            l.append(str("{0}".format(i + 1))) # index
            l.append(str(k.getHeader()).replace("\n", " ")) # name
#             l.append(k.getToolTip()) # explaantion
#             l.append(k.getEditorSuffix())
            l.append(k.getVariationLutName())
#             l.append(k.getIdentifier())
            topLevel = QTreeWidgetItem(l)
            topLevel.setToolTip(0, k.getToolTip())
            topLevel.setToolTip(1, k.getToolTip())
            topLevel.setToolTip(2, k.getToolTip())
            self.treeWidget.addTopLevelItem(topLevel)
        if len(true_list):
                self.treeWidget.setCurrentItem(topLevel)
        return

    def selectLandcoverID(self, id):
        button = self.buttonGroup.button(id)
        if button:
            button.setChecked(True)
        return

    def getSelectedLandCoverID(self):
        if self.buttonGroup.checkedId() < 0:
            return self.buttonGroup.checkedId()

        if self.mainwindow.lookUpFlag():
            return self.buttonGroup.checkedId() + 1
        else:
            return self.buttonGroup.checkedId()

    def getSelectedLookUpTable(self):
        para = self.para_dict[qt_to_str(self.treeWidget.currentItem().data(self._var_col_idx, Qt.DisplayRole))]
        return para.getVariationLutName()

    def getParameterName(self):
        para = self.para_dict[qt_to_str(self.treeWidget.currentItem().data(self._var_col_idx, Qt.DisplayRole))]
        return str(para.getIdentifier())

    def createDestinationFolder(self, folderName):
        p = self.mainwindow.getCurrentScenarioMapPath()
        tp = os.path.join(p, folderName, "LookUpTables")
        if not os.path.exists(tp):
            os.makedirs(os.path.normpath(tp))
        return tp

    def getDestinationFolder(self):
        t = str(self.lineEditName.text()).strip()
        if t:
            return (True, self.createDestinationFolder(t))
        else:
            self.lineEditName.setStyleSheet('QLineEdit { background-color: #f6989d }')
            QMessageBox.information(QWidget(), "Name required", "Please insert a name for the subfolder and the analyse run", QMessageBox.Ok)
            return (False, "")

    def getVariationCount(self):
        count = len(self.finalList)
        if count > 50:
            ss = "You are going to run a huge amount ({0}) of variations\nare you sure ?".format(count)
            reply = QMessageBox.information(QWidget(),
                                            "Are you sure?",
                                            ss,
                                            buttons=(QMessageBox.Ok| QMessageBox.No),
                                            defaultButton=QMessageBox.No)
            if reply == QMessageBox.No:
                return -1
        return count

    def getSensitivityParameter(self):
        flag = True
        if self.getSelectedLandCoverID() < 0:
            self.groupBoxLandCover.setStyleSheet("QGroupBox {   background-color: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #f6989d, stop: 1 #FFFFFF);} QGroupBox::title {color: red}")
            QMessageBox.warning(QWidget(), "Select a land cover", "You must select a land cover first !!", QMessageBox.Ok)
            flag = False

        if not self.getDestinationFolder()[0]:
            flag = False

        count = self.getVariationCount()
        destinationFolder = self.getDestinationFolder()[1]
        name = str(self.lineEditName.text())
        lut = str(self.getSelectedLookUpTable())
        line = int(self.getSelectedLandCoverID())
        finalList = self.finalList
        paraIdentifier = unicode(self.getParameterName())
#        import pdb
#        pdb.set_trace()
        if not flag or count < 0:
            return {"lut": "unknown"}
        else:
            return {'variation_nr': "{0}".format(count),
                    "destination_folder": destinationFolder,
                    "analyse_name": name,
                    "lut": lut,
                    "ncpus": str(self.n_cpus.text()),
                    "column": -1, # changed later in createLookUpTable ftn
                    "line": line,
                    "list_range": finalList,
                    "parameter_identifier": paraIdentifier}




class ChecklistDialog(QtWidgets.QDialog):

    def __init__(self,
        name,
        stringlist=None,
        checked=False,
        icon=None,
        parent=None,
        ):
        super(ChecklistDialog, self).__init__(parent)

        self.name = name
        self.icon = icon
        self.model = QtGui.QStandardItemModel()
        self.listView = QtWidgets.QListView()

        for string in stringlist:
            item = QtGui.QStandardItem(string)
            item.setCheckable(True)
            check = \
                (QtCore.Qt.Checked if checked else QtCore.Qt.Unchecked)
            item.setCheckState(check)
            self.model.appendRow(item)

        self.listView.setModel(self.model)

        self.okButton = QtWidgets.QPushButton('OK')
        self.cancelButton = QtWidgets.QPushButton('Cancel')
        self.selectButton = QtWidgets.QPushButton('Select All')
        self.unselectButton = QtWidgets.QPushButton('Unselect All')

        hbox = QtWidgets.QHBoxLayout()
        hbox.addStretch(1)
        hbox.addWidget(self.okButton)
        hbox.addWidget(self.cancelButton)
        hbox.addWidget(self.selectButton)
        hbox.addWidget(self.unselectButton)

        vbox = QtWidgets.QVBoxLayout(self)
        vbox.addWidget(self.listView)
        vbox.addStretch(1)
        vbox.addLayout(hbox)

        self.setWindowTitle(self.name)
        if self.icon:
            self.setWindowIcon(self.icon)

        self.okButton.clicked.connect(self.onAccepted)
        self.cancelButton.clicked.connect(self.reject)
        self.selectButton.clicked.connect(self.select)
        self.unselectButton.clicked.connect(self.unselect)

    def onAccepted(self):
        self.choices = [self.model.item(i).text() for i in
                        range(self.model.rowCount())
                        if self.model.item(i).checkState()
                        == QtCore.Qt.Checked]
        self.accept()

    def select(self):
        for i in range(self.model.rowCount()):
            item = self.model.item(i)
            item.setCheckState(QtCore.Qt.Checked)

    def unselect(self):
        for i in range(self.model.rowCount()):
            item = self.model.item(i)
            item.setCheckState(QtCore.Qt.Unchecked)
