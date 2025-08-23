# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import sys
import os
import math
import re
import shutil
from subprocess import Popen

import numpy as np
from pandas import read_csv, DataFrame
from PyQt5.QtCore import Qt as qt_c
from PyQt5 import QtCore
from PyQt5.Qt import Qt
from PyQt5.QtWidgets import QWidget, QTreeWidgetItem, QLabel, QLineEdit,\
                        QPushButton, QMessageBox, QFileDialog, \
                        QAbstractItemView, QListView, QComboBox
from PyQt5.QtGui import QIntValidator

import src.globals as GLOBAL_VAR
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str
from . import McTab_genui as ui_McTab

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

np.set_printoptions(threshold=10000)


def interpolate_lin(x, x_arr, y_arr):
    '''
    Get y given x
        Assuming x_arr is monotonically increasing
    '''
    if x <= x_arr[0]:
        return y_arr[0]
    elif x >= x_arr[-1]:
        return y_arr[-1]
    else:
        x_idx_guess = int(((x  - x_arr[0]) / (x_arr[-1] - x_arr[0])) * x_arr.shape[0])
        x_idx_ge_eq = x_idx_guess + 1
        x_idx_le_eq = x_idx_guess

        while not (x_arr[x_idx_le_eq] <= x <= x_arr[x_idx_ge_eq]):
            if x < x_arr[x_idx_le_eq]:
                x_idx_ge_eq -= 1
                x_idx_le_eq -= 1
            else:
                x_idx_ge_eq += 1
                x_idx_le_eq += 1

        y = ((x - x_arr[x_idx_le_eq]) / (x_arr[x_idx_ge_eq] - x_arr[x_idx_le_eq]))
        y *= ((y_arr[x_idx_ge_eq] - y_arr[x_idx_le_eq]))
        y += y_arr[x_idx_le_eq]
        return y


class McTab(QWidget, ui_McTab.Ui_McTab):
    def __init__(self, mainWindow, _model, _soilmodel, parent=None):
        super(McTab, self).__init__(parent)
        self.setupUi(self)
        self.mainwindow = mainWindow
        self.model = _model
        self.soilmodel = _soilmodel
        self.para_dict = {}
        self._var_col_idx = 1 # column index of variable names in tree widget

        self.cdf_paths_dict = {}
        self.land_covs_dict = {}

        self.textEdit.hide()

        self.fill_list(self.soilmodel)
        self.fill_list(self.model)

        header_vars = ['', 'Variable', 'Variation LUT', 'Monte Carlo', 'Land Cover', 'File Location']
        self.treeWidget.setColumnCount(len(header_vars))
        self.treeWidget.setHeaderLabels(header_vars)

        self.n_mc_sims = QLineEdit()
        self.n_mc_sims.setText("1")
        self.n_mc_sims.setMaximumSize(150, 30)
        self.n_mc_sims.setMinimumSize(150, 30)
        self.n_mc_sims.setValidator(QIntValidator())

        self.n_sims_label = QLabel("Number of Monte Carlo Simulations:")
        self.n_sims_label.setStyleSheet('QLabel { color: %s; font: bold 16px; }' % "#000000")

        self.n_cpus = QLineEdit()
        self.n_cpus.setText("1")
        self.n_cpus.setMaximumSize(150, 30)
        self.n_cpus.setMinimumSize(150, 30)
        self.n_cpus.setValidator(QIntValidator())

        self.n_cpus_label = QLabel("Number of CPUs to use:")
        self.n_cpus_label.setStyleSheet('QLabel { color: %s; font: bold 16px; }' % "#000000")

        self.lineEditName = QLineEdit()
        self.lineEditName.setMaxLength(20)
        self.lineEditName.clear()
        self.lineEditName.home(True)
        self.lineEditName.setPlaceholderText("Enter a name for the analysis")
        self.lineEditName.setMaximumSize(150, 30)
        self.lineEditName.setMinimumSize(150, 30)
        self.lineEditName.cursorPositionChanged.connect(self.setCursorLineEdit)
        self.lineEditName.textChanged.connect(self.lineEditNameReset)
        self.lineEditName.textChanged.connect(self.setDirty)

        self.labelAnalyse = QLabel("Analysis Name:")
        self.labelAnalyse.setStyleSheet('QLabel { color: %s; font: bold 16px; }' % "#000000")

        self.verticalLayoutGroupBox = self.groupBoxPara.layout()
        self.verticalLayoutGroupBox.insertWidget(0, self.n_cpus)
        self.verticalLayoutGroupBox.insertWidget(0, self.n_cpus_label)
        self.verticalLayoutGroupBox.insertWidget(0, QLabel("---------------------------\n"))
        self.verticalLayoutGroupBox.insertWidget(0, self.n_mc_sims)
        self.verticalLayoutGroupBox.insertWidget(0, self.n_sims_label)
        self.verticalLayoutGroupBox.insertWidget(0, QLabel("---------------------------\n"))
        self.verticalLayoutGroupBox.insertWidget(0, self.lineEditName)
        self.verticalLayoutGroupBox.insertWidget(0, self.labelAnalyse)

        self.pushButtonShow.released.connect(self.show_result)
        self.pushButtonRun.clicked.connect(self.run_analyse)

        self.listWidget.itemDoubleClicked.connect(self.startAguila)

        self.dirty = False

        for j in range(len(header_vars)):
            self.treeWidget.resizeColumnToContents(j)
        self.treeWidget.itemDoubleClicked.connect(self.a_item_selected)
        self.lineEditName.setStyleSheet('QLineEdit { background-color: #f6989d }')

        self.treeWidget.setSortingEnabled(True)
        self.treeWidget.sortByColumn(1, QtCore.Qt.AscendingOrder)

        return

    def checkIfRunCanStart(self):
        try:
            self.pushButtonRun.setStyleSheet(QPushButton().styleSheet())
            self.pushButtonRun.setEnabled(False)
            t = str(self.lineEditName.text()).strip()
            if t:
                self.pushButtonRun.setEnabled(True)
                self.pushButtonRun.setStyleSheet('QPushButton { background-color: green }')
        except Exception as msg:
            print('Error in checkIfRunCanStart:', msg)
        return

    def lineEditNameReset(self, text):
        try:
            self.checkIfRunCanStart()
            if len(text) == 0:
                self.lineEditName.setStyleSheet('QLineEdit { background-color: #f6989d }')
            else:
                self.lineEditName.setStyleSheet(QLineEdit().styleSheet())
        except Exception as msg:
            print('Error in lineEditNameReset:', msg)
        return

    def check_mc(self):
        self.fin_cdf_paths_dict = {}
        self.fin_items_idxs_dict = {}
        self.fin_land_covs_IDs_dict = {}
        self.fin_cdf_dfs_dict = {}
        self.fin_look_up_tabl_names = {}
        self.fin_par_idens = {}

        root = self.treeWidget.invisibleRootItem()
        child_count = root.childCount()
        for i in range(child_count):
            item = root.child(i)
            state_true = item.checkState(3)
            if state_true:
                para = self.para_dict[qt_to_str(item.data(self._var_col_idx, Qt.DisplayRole))]
                head = qt_to_str(para.getHeader()).replace("\n", " ")
                cdf_loc = str(self.cdf_paths_dict[head].text())
                if len(cdf_loc) > 0:
                    try:
                        cdf_df = read_csv(cdf_loc, sep=';', index_col=0)
                        try:
                            self.fin_cdf_paths_dict[head] = cdf_loc
                            self.fin_items_idxs_dict[head] = i
                            self.fin_land_covs_IDs_dict[head] = int(self.land_covs_dict[head].currentIndex())
                            self.fin_cdf_dfs_dict[head] = cdf_df
                            self.fin_look_up_tabl_names[head] = para.getVariationLutName()
                            self.fin_par_idens[head] = para.getIdentifier()
                        except Exception as msg:
                            print('Land cover read error for MC:', msg)
                    except IOError:
                        QMessageBox.information(self, "Information",
                        'Please select a file that holds the distribution of the selected parameter for Monte Carlo for the parameter: %s!' % head,
                        QMessageBox.Ok)
                    except Exception as msg:
                        print('An error other than IOError occurred while trying to read CDFs and preparing MC data:', msg)
                else:
                    print('Item:  \'%s\' is checked for MC but no file is selected. Please double click on it and select the file!' % item.text(1))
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
        self.check_mc()
        try:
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

            name = "n_mc_sims"
            value = str(self.n_mc_sims.text())
            saveString += name + "=\"" + value + "\" "

            for i, var in enumerate(self.fin_cdf_paths_dict.keys()):
                name = "SelectedItemIndex_%0.5d" % i
                value = str(self.fin_items_idxs_dict[var])
                saveString += name + "=\"" + value + "\" "

                name = "SelectedSoilLandCoverIndex_%0.5d" % i
                value = str(self.fin_land_covs_IDs_dict[var])
                saveString += name + "=\"" + value + "\" "

                name = "SelectedParameterName_%0.5d" % i
                value = str(var)
                saveString += name + "=\"" + value + "\" "

                name = "SelectedParameterIden_%0.5d" % i
                value = str(self.fin_par_idens[var])
                saveString += name + "=\"" + value + "\" "

                name = "SelectedParameterTablName_%0.5d" % i
                value = str(self.fin_look_up_tabl_names[var])
                saveString += name + "=\"" + value + "\" "

                name = "cdf_loc_%0.5d" % i
                value = str(self.fin_cdf_paths_dict[var])
                saveString += name + "=\"" + value + "\" "

                cdf_df = self.fin_cdf_dfs_dict[var]
                name = "CDFValues_%0.5d" % i
                value = ""
                for j in cdf_df.index:
                    value += str('%0.8f;' % j)
                saveString += name + "=\"" + value + "\" "

                name = "VarValues_%0.5d" % i
                value = ""
                for j in cdf_df.index:
                    value += str('%0.8f;' % j)
                saveString += name + "=\"" + value + "\" "


                saveString += " " #close objects

            saveString += " />" #close objects

            listElementStrings.append(saveString)
        except Exception as msg:
            print(msg)

        successfullSaved = Settings.saveTabData(self.tabName, self.mainwindow.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def restore(self):
        self.check_mc()

        self.tabName = self.objectName()
        try:
            a_dict = Settings.readTabData(self.tabName, self.mainwindow.getScenarioSettingsFile())
            if type(a_dict) is list and len(a_dict) > 0:
                a_dict = a_dict[0]
            n_items = len(a_dict)

            if n_items > 0:
                if "VariationName" in a_dict:
                    self.lineEditName.setText(a_dict["VariationName"])

                if "ncpus" in a_dict:
                    self.n_cpus.setText(a_dict["ncpus"])

                if "n_mc_sims" in a_dict:
                    self.n_mc_sims.setText(a_dict["n_mc_sims"])

                n_params = (n_items - 3) // 8
                if (n_items - 3) % 8 > 0:
                    print('n_params not completely divisible by 8!')
                    return

                root = self.treeWidget.invisibleRootItem()

                for j in range(n_params):
                    try:
                        sii_key = "SelectedItemIndex_%0.5d" % j
                        sslci_key = "SelectedSoilLandCoverIndex_%0.5d" % j
                        spn_key = "SelectedParameterName_%0.5d" % j
                        cl_key = "cdf_loc_%0.5d" % j
                        cdfv_key = "CDFValues_%0.5d" % j
                        vv_key = "VarValues_%0.5d" % j
                        sptn_key = "SelectedParameterTablName_%0.5d" % j
                        spi_key = "SelectedParameterIden_%0.5d" % j

                        item = root.child(int(a_dict[sii_key]))
                        item.setCheckState(3, qt_c.Checked)

                        head = a_dict[spn_key]
                        self.cdf_paths_dict[head].setText(str(a_dict[cl_key]))
                        self.land_covs_dict[head].setCurrentIndex(int(a_dict[sslci_key]))

                        probs = map(float, a_dict[cdfv_key].split(';')[:-1])
                        vals = map(float, a_dict[vv_key].split(';')[:-1])
                        cdf_df = DataFrame(index=probs, data=vals, columns=[head])
                        self.fin_cdf_paths_dict[head] = str(a_dict[cl_key])
                        self.fin_items_idxs_dict[head] = int(a_dict[sii_key])
                        self.fin_land_covs_IDs_dict[head] = int(a_dict[sslci_key])
                        self.fin_cdf_dfs_dict[head] = cdf_df
                        self.fin_look_up_tabl_names[head] = str(a_dict[sptn_key])
                        self.fin_par_idens[head] = str(a_dict[spi_key])

                    except Exception as msg1:
                        print('Error while restoring MC tab data:', msg1)

        except (KeyError) as e:
            DebugAndLog.writeLog("restore {0} error: {1}".format(self.tabName, str(e)))
        except Exception as msg:
            print('Error reading MC tab data:', msg)
        return

    def setCursorLineEdit(self, old, new):
        if len(self.lineEditName.text()) == 0:
            self.lineEditName.home(True)
        return

    def a_item_selected(self):
        item = self.treeWidget.currentItem()
        if item:
            para = self.para_dict[qt_to_str(item.data(self._var_col_idx, Qt.DisplayRole))]
            self.get_dir(qt_to_str(para.getHeader()).replace("\n", " "))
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
                    tmp_p = int(tmp.split('_')[1])
                    if tmp_p > p:
                        p = tmp_p
            else:
                p = non_dec.sub("", tmp_list[-1])
            try:
                return_int = int(p)
            except ValueError:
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
        w = QFileDialog(self)
        #w.setOption(QFileDialog.DontUseNativeDialog,True)
        w.setDirectory(path)
        w.setFileMode(QFileDialog.DirectoryOnly)
        listView = w.findChild(QListView, 'listView')
        if listView:
            listView.setSelectionMode(QAbstractItemView.ExtendedSelection)
        w.exec_()

        self.selectedFolderList = []
        self.folderContent = []
        tmp_list = w.selectedFiles()
        flag = True
        if len(tmp_list) > 0:
            # ob inhalt drinnen ist...
            # Dann leereOrdner rausschmeissen ...
            for folder in tmp_list:
                if len(os.listdir(folder)) > 0:
                    self.selectedFolderList.append(folder)
                    if flag: # save only the first content of the folder
                        self.folderContent = os.listdir(folder)
                        flag = False

#            dir = os.path.dirname(str(self.selectedFolderList[0]))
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
        if count == 1:
            return (1, 1)
        else:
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
                                    "MC Information",
                                    "It is necessary to clean up your map folder ...",
                                    buttons=(QMessageBox.Ok),
                                    defaultButton=QMessageBox.Ok)

        for folder in newList:
            try:
                shutil.rmtree(folder)
            except (shutil.Error, WindowsError, IOError):
                QMessageBox.critical(QWidget(), "Error", "Clean up map folder failed ...", buttons=QMessageBox.OK)

        self.check_mc()

        # remove the scenario folder, it may has lookuptables with invalid values from some
            # erroneous simulation, that can cause a problem.
        try:
            scen_dir = os.path.join(dir, str(self.lineEditName.text()))
            if os.path.exists(scen_dir):
                shutil.rmtree(scen_dir)
                #print('Removed previous simulation directory:', scen_dir)
        except Exception as msg:
            print('Could not remove previous simulation directory. ERROR:', msg)

        try:
            self.mainwindow.runMC()
        except Exception as msg:
            print('Exception in run_analyse ftn of mcTab:', msg)
        return

    def get_dir(self, i):
        dlg = QFileDialog()
        dlg.setFileMode(QFileDialog.FileMode())
        if dlg.exec_():
            cdf_path = dlg.selectedFiles()[0]
            self.cdf_paths_dict[i].setText(cdf_path)
            #self.labelCurrentPara.setText(i)
        return

    def fill_list(self, a_model):
        objectList = a_model.getObjectList()
        true_list = []
        if len(objectList) > 0:
            for i in objectList[0].getParaList():
                if i.getVariationIsTrue():
                    true_list.append(i)
                    self.para_dict[str(i.getHeader()).replace("\n", " ")] = i

        for i, k in enumerate(true_list):
            l = []
            l.append(str("{0}".format(i + 1))) # index
            l.append(str(k.getHeader()).replace("\n", " ")) # name
            l.append(k.getVariationLutName())

            topLevel = QTreeWidgetItem(l)
            topLevel.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsTristate | QtCore.Qt.ItemIsUserCheckable)# | QtCore.Qt.ItemIsEditable)
            topLevel.setCheckState(3, QtCore.Qt.Unchecked)
            topLevel.setText(3, '')
            topLevel.setToolTip(0, k.getToolTip())
            topLevel.setToolTip(1, k.getToolTip())
            topLevel.setToolTip(2, k.getToolTip())
            topLevel.setToolTip(3, 'Do Monte Carlo')
            self.treeWidget.addTopLevelItem(topLevel)

            cdf_path_edit = QLabel("Double click to browse to the cdf file...")
            self.cdf_paths_dict[str(k.getHeader()).replace("\n", " ")] = cdf_path_edit
            self.treeWidget.setItemWidget(topLevel, 5, cdf_path_edit)

            cover_type_box = QComboBox()

            if k.getVariationType() == "soil":
                lengends = self.soilmodel.getLegends()
                for key, value in lengends.items():
                    cover_type_box.addItem(value)

            elif k.getVariationType() == "landcover":
                lengends = self.model.getLegends()
                for key, value in lengends.items():
                    cover_type_box.addItem(value)

            elif k.getVariationType() == "som":
                print("SOM Parameter noch implementieren")

            self.land_covs_dict[str(k.getHeader()).replace("\n", " ")] = cover_type_box

            self.treeWidget.setItemWidget(topLevel, 4, cover_type_box)

#        if len(true_list):
#            self.treeWidget.setItemWidget(topLevel, 4, cover_type_box)
        return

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
            QMessageBox.information(QWidget(), "Name required", "Please insert a name for the subfolder and the analysis run", QMessageBox.Ok)
            return (False, "")

    def getVariationCount(self):
        count = int(self.n_mc_sims.text())
        if count > 50:
            ss = "You are going to run a huge amount ({0}) of variations\nare you sure ?".format(count)
            reply = QMessageBox.information(QWidget(),
                                            "Are you sure ?",
                                            ss,
                                            buttons=(QMessageBox.Ok| QMessageBox.No),
                                            defaultButton=QMessageBox.No)
            if reply == QMessageBox.No:
                return -1
        return count

    def getMCParams(self):
        try:
            indiv_dict = {}
            count = int(self.n_mc_sims.text())
            destinationFolder = self.getDestinationFolder()[1]
            name = str(self.lineEditName.text())

            if self.mainwindow.lookUpFlag():
                adj = 2
            else:
                adj = 1

            for param in self.fin_cdf_dfs_dict.keys():
                cdf_df = self.fin_cdf_dfs_dict[param]
                x = np.random.random(count)
                interp_vals = np.zeros(x.shape)
                for i, i_x in enumerate(x):
                    interp_vals[i] = interpolate_lin(i_x, cdf_df.index.values, cdf_df.iloc[:, 0].values)

                temp_indiv_dict = {'variation_nr': "{0}".format(count),
                                   "destination_folder": destinationFolder,
                                   "analyse_name": name,
                                   "ncpus": str(self.n_cpus.text()),
                                   "lut": self.fin_look_up_tabl_names[param],
                                   "column": -1, # changed later in createLookUpTable ftn
                                   "line": int(self.fin_land_covs_IDs_dict[param])  + adj,
                                   "list_range": np.round(interp_vals, 4).tolist(),
                                   "parameter_identifier": unicode(self.fin_par_idens[param])}
                indiv_dict[param] = temp_indiv_dict
            return indiv_dict
        except Exception as msg:
            print('Error while getting MC params dict in MCTab', msg)
        return
