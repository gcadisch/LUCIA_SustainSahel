from __future__ import unicode_literals

from PyQt5.Qt import Qt
from PyQt5.QtWidgets import (
    QWidget,
    QTableWidget,
    QMessageBox,
    QFileDialog,
    QHeaderView,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QGroupBox,
    QTabWidget,
    QTableView,
)  # , QPushButton, QSpacerItem, QSizePolicy
from PyQt5.QtCore import QDir, QFile, QAbstractTableModel, QModelIndex
# from src.tabs.MainObjectTab2 import MainObjectTab2
from src.models.SoilModel import SoilModel, SoilDelegate
# from src.data import SoilData
from src.data.HorizonData import HorizonData
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_str, qt_to_int, ModelValue
import src.globals.horizon as SC
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT_SOIL
import numpy
from pcraster import readmap, pcr2numpy
import sys
from pathlib import Path

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


def clearLayout(layout):
    if layout is None:
        return
    while layout.count():
        child = layout.takeAt(0)
        if child.widget() is not None:
            child.widget().deleteLater()
        elif child.layout() is not None:
            clearLayout(child.layout())


### Test
# class SoilTabModel(MainObjectTab):
#     def __init__(self, mapTab, scenarioName, parent=None):
#         super(SoilTabModel, self).__init__(parent)

#         self.pushButtonDelete.setToolTip("delete a soil from this list and from map\n")
#         self.pushButtonNew.setToolTip("add a soil to the list and map\n")

#         # self.initialLoad()
#         # self.soilDelegate.soilDataChanged.connect(self.soilNameChanged)
#         # self.soilModel.calculatePedroTransferValues.connect(self.calculatePedroTransferValues)

#     def loadDefault(self):
#         fname = None
#         self.dirty = True
#         tableView = self.tableViewObjectList
#         index = tableView.currentIndex()
#         if not index.isValid():
#             QMessageBox.information(self, "Information", "Please select one soil")
#             return
#         row = index.row()

#         #        if self.parent.getScenarioPath().endswith("settings.xml"):
#         #            path = self.parent.getScenarioPath().replace("settings.xml", "")

#         fname = QFileDialog.getOpenFileName(
#             self,
#             "Load default or preconfigured soil",
#             self.lastDefaultDirLoad,
#             "Select  file (*.soil)",
#         )
#         fname = fname[0]
#         if len(fname) > 0:
#             reply = QMessageBox.question(
#                 self,
#                 "Confirm",
#                 "This will override all values in this soil !\nAre you sure ?",
#                 QMessageBox.Yes,
#                 QMessageBox.No,
#             )
#             if reply == QMessageBox.Yes:
#                 self.lastDefaultDirLoad = QDir().absoluteFilePath(fname)
#                 file = QFile(fname)
#                 self.soilModel.loadFile(Settings.readTabData("soilObject", file), row)

#     ############################
#     def saveDefault(self):
#         tableView = self.tableViewObjectList
#         fname = None
#         index = tableView.currentIndex()
#         if not index.isValid():
#             QMessageBox.information(self, "Information", "Please select Soil")
#             return
#         row = index.row()
#         name = qt_to_str(self.soilModel.data(self.soilModel.index(row, 0)))
#         fname = QFileDialog.getSaveFileName(
#             self,
#             "Soil - Save as Default",
#             self.lastDefaultDirSave,
#             "Soil: %s  (*.soil)" % name,
#         )
#         fname = fname[0]
#         if len(fname) > 0:
#             self.lastDefaultDirSave = QDir().absoluteFilePath(fname)
#             if not fname.endswith(".soil"):
#                 fname += ".soil"
#         if len(fname) > 0:
#             self.soilModel.saveFile(fname, row)
#         else:
#             return


####
class TableModel(QAbstractTableModel):
    def __init__(self):
        super(TableModel, self).__init__()
        
        ###
        self.dirty = True
        ###
        self.horizons = []
        self.static_horizon = HorizonData(1, "", {})

    def add_horizon(self, horizon):
        self.horizons.append(horizon)

    def data(self, index, role):
        if not index.isValid() or not (0 <= index.row() < len(self.horizons)):
            return ""
        horizon = self.horizons[index.row()]
        column = index.column()
        if role == Qt.DisplayRole:
            if column == SC.NAME:
                return horizon.name.getValue()
            elif column == SC.ID:
                return horizon.id.getValue()
            else:
                return horizon.getAllModelAttributes()[column][2]
    
    ###
    def setData(self, index, value, role=Qt.EditRole):
        if index.isValid() and 0 <= index.row() < len(self.horizons):
            soil = self.horizons[index.row()]
            column = index.column()
            if role == Qt.EditRole:

                if column == SC.NAME:
                    soil.name.setValue(ModelValue(value))
                elif column == SC.ID:
                    soil.id.setValue(ModelValue(value))
                else:
                    soil.getAllModelAttributes()[column][2] = ModelValue(value)
                self.dirty = True

                # if column in range(SC.PARA_START, SC.PEDOTRANSFER_STOP + 1 ):
                #     self.calculatePedroTransferValues.emit(index.row())

            self.dataChanged.emit(QModelIndex(), QModelIndex())
            return True
        return False
        ###
        
    def rowCount(self, index):
        # The length of the outer list.
        return len(self.horizons)

    def columnCount(self, index):
        attrs = self.static_horizon.getAllModelAttributes()
        return len(attrs)

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemIsEnabled

        column = index.column()
        # all pedotransfer columns & ID are NOT editable
        if column == SC.ID or column > (SC.OTHER_COUNT + SC.PARAMETER_COUNT - 1):
            return Qt.ItemIsEnabled
            #return Qt.ItemIsUserCheckable |  Qt.ItemIsEnabled | Qt.ItemIsSelectable
        else:
            return Qt.ItemFlags(QAbstractTableModel.flags(self, index) | Qt.ItemIsEditable | Qt.ItemIsEnabled)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.TextAlignmentRole:
            if orientation == Qt.Horizontal:
                return Qt.AlignLeft | Qt.AlignVCenter
            return Qt.AlignRight | Qt.AlignVCenter
        if orientation == Qt.Vertical:
            if role != Qt.DisplayRole:
                return ""
            else:
                return self.horizons[section].getName()
        if orientation == Qt.Horizontal:
            dictAllAttributes = self.static_horizon.getAllModelAttributes()[section]
            if role != Qt.DisplayRole:
                if role == Qt.ToolTipRole:
                    return ""
            else:
                dimension = dictAllAttributes[6][4]
                header = dictAllAttributes[4]
                return header + "\n" + dimension


class SoilNewTab(QWidget):
    def __init__(self, mapTab, scenarioName, mainWindow, parent=None):
        super(SoilNewTab, self).__init__(parent)
        self.lut = "soil_test1.lut"
        self.parent = mainWindow
        self.mapTab = mapTab
        self.dirty = False
        self.lastDefaultDirLoad = self.parent.profile.defaultsDir
        self.lastDefaultDirSave = self.parent.profile.defaultsDir
        self.scenarioName = scenarioName
        self.soilModel = SoilModel(mainWindow, mapTab)
        self.initialLoad()


        # self.pushButtonNew = QPushButton(SoilNewTab)
        # self.pushButtonNew.setObjectName("pushButtonNew")
        # self.horizontalLayout.addWidget(self.pushButtonNew)
        # self.pushButtonDelete = QPushButton(MainObjectTab)
        # self.pushButtonDelete.setObjectName("pushButtonDelete")
        # self.horizontalLayout.addWidget(self.pushButtonDelete)
        # spacerItem1 = QSpacerItem(248, 20, QSizePolicy.Expanding, QSizePolicy.Minimum)
        # self.horizontalLayout.addItem(spacerItem1)
        # self.pushButtonLoadDefault = QPushButton(MainObjectTab)
        # self.pushButtonLoadDefault.setObjectName("pushButtonLoadDefault")
        # self.horizontalLayout.addWidget(self.pushButtonLoadDefault)
        # self.pushButtonSaveDefault = QPushButton(MainObjectTab)
        # self.pushButtonSaveDefault.setObjectName("pushButtonSaveDefault")
    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
    
        # for r in range(self.soilModel.rowCount()):
        #     self.calculatePedroTransferValues(r)
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]
    
        model = self.tableViewObjectList.model()
        # model = self.soilModel
        rowRange = range(model.rowCount())
    
        a_list = []
        a_list.extend(list(range(SC.PARA_START, SC.PEDOTRANSFER_STOP + 1)))
    
        columnRange = range(len(a_list))
    
        header_list = []
        header_with_name = []
        value_list = []
        format_count = 5
    
        fileName = (
            Path(str(self.parent.getScenarioPath()))
            / GLOBAL_VAR.SCENARIO_MAP_FOLDER
            / self.lut
        )
    
        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()
    
            # generate a list with all parameter Names
            # this is for debug output inside the lut
            if self.parent.lookUpFlag():
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(unicode(dictModelAttr[a_list[column]][1]))
                value_list.append(header_with_name)
    
                for i in header_with_name:
                    if len(i) > format_count:
                        format_count = len(i)
    
            # write column number
            header_list.append(unicode("-9"))
            for cIndex, column in enumerate(columnRange):
                header_list.append(unicode(cIndex + 1))
    
            value_list.append(header_list)
            for i in header_list:
                if len(i) > format_count:
                    format_count = len(i)
    
            # write values
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))
    
                for column in columnRange:
                    new_row_list.append(
                        unicode(
                            qt_to_str(
                                objectList[row].getAllModelAttributes()[a_list[column]][
                                    2
                                ]
                            )
                        )
                    )
    
                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)
    
        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str("%{0}s".format(format_count))
    
            if len(sensi_list) > 0:
    
                for cIndex, column in enumerate(columnRange):
                    if (
                        unicode(dictModelAttr[a_list[column]][1])
                        == sensitivity_dict["parameter_identifier"]
                    ):
                        sensitivity_dict["column"] = cIndex + 1
                        break
    
                lookUpTablesCreated = generateAndManipulate_LUT_SOIL(
                    self.soilModel.soilObjects[0].getPedoIndex(),
                    fileName,
                    num_array,
                    sensi_list,
                    format_count,
                    sensitivity_dict,
                    fmt_str,
                )
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)
    
        except (
            TypeError,
            ValueError,
            AttributeError,
            IndexError,
            NotImplementedError,
            IOError,
            KeyError,
        ) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False
    
        return lookUpTablesCreated


    def getSoilModel(self):
        return self.soilModel


    def initialLoad(self):

        yesToAllFlag = False
        noToAllFlag = False

        def compare(a, b):
            aInt = qt_to_int(a)
            bInt = qt_to_int(b)
            if aInt > bInt:
                return 1
            else:
                return -1

        try:
            old_legend = self.soilModel.getLegends()
            self.soilModel.soilObjects = []

            if QFile.exists(self.soilModel.parent.getScenarioSettingsFile()):
                DebugAndLog().writeLog(
                    "Load: ",
                    __name__,
                    self.soilModel.parent.getScenarioSettingsFile().fileName(),
                )
                # print("initial load soil: ", self.soilModel.parent.getScenarioSettingsFile().fileName())
                dictLegendsFromMap = self.mapTab.getLegendsFromMap("soil")
                if dictLegendsFromMap is None:
                    return
                sortLegendId = dictLegendsFromMap.keys()
                if len(sortLegendId) == 0 and len(old_legend) > 0:
                    # map file has no legend, but soil tab does, so
                    # update map file
                    self.mapTab.updateMap(old_legend, "soil")
                    dictLegendsFromMap = self.soilModel.getLegends()
                    if "0" in dictLegendsFromMap:
                        dictLegendsFromMap.pop("0")
                    sortLegendId = dictLegendsFromMap.keys()
                    if len(sortLegendId) == 0:
                        raise Exception(
                            "sortLegendId is zero in SoilTab!\n"
                            "Probably because the Map does not exist."
                        )

                listSavedSoilObjects = Settings.readTabData(
                    "soilObject", self.parent.getScenarioSettingsFile()
                )

                for objectID in sortLegendId:
                    dictParameters = {}
                    # select the legend from map recognized by id
                    objectName = dictLegendsFromMap[objectID]
                    # objectID = id
                    # search for saved dict in listSavedLanduseObject
                    # recognized by id
                    for savedObj in listSavedSoilObjects:
                        # print(savedObj["name"],  objectName)
                        if savedObj["id"] == str(objectID):
                            if (
                                (objectName != savedObj["name"])
                                and (not yesToAllFlag)
                                and (not noToAllFlag)
                            ):
                                self.setDirty()
                                reply = QMessageBox.information(
                                    self,
                                    "Information",
                                    "The saved soil name in the map "
                                    "and in settings are different. \n"
                                    '"Yes" or "Yes to all" will keep the '
                                    "map legend name(s)\n"
                                    '"No" or "No to all" will use the name(s) from settings.\n'
                                    "\nScenario name:\t %s"
                                    "\nName from map: \t %s"
                                    "\nName from settings:\t %s"
                                    % (self.scenarioName, savedObj["name"], objectName),
                                    QMessageBox.Yes
                                    | QMessageBox.YesAll
                                    | QMessageBox.No
                                    | QMessageBox.NoAll,
                                )
                                if reply == QMessageBox.Yes:
                                    savedObj["name"] = objectName
                                elif reply == QMessageBox.YesAll:
                                    savedObj["name"] = objectName
                                    yesToAllFlag = True
                                elif reply == QMessageBox.No:
                                    pass
                                elif reply == QMessageBox.NoAll:
                                    noToAllFlag = True

                            if yesToAllFlag:
                                savedObj["name"] = objectName
                            dictParameters = savedObj
                            break

                    # soil = SoilData.SoilData(objectID, objectName, dictParameters)
                    soil = HorizonData(objectID, objectName, dictParameters)
                    self.soilModel.soilObjects.append(soil)
                # self.soilModel.reset()
                self.soilModel.layoutChanged.emit()
                self.soilModel.dirty = False

                if len(old_legend) != 0:
                    currentWorkingDir = QDir().currentPath()
                    try:
                        QDir().setCurrent(self.mapTab.dirMap.path())
                        soil_pcr = readmap(str(self.mapTab.getMapName("SoilUnit")))
                        soil_np = pcr2numpy(soil_pcr, -9999)
                        uniqueValues = (numpy.unique(soil_np)).tolist()[1:]
                        n_soils_sett = len(self.soilModel.getLegends())
                        n_soils_map = len(uniqueValues)

                        if n_soils_sett < n_soils_map:
                            QMessageBox.information(
                                self,
                                "Information",
                                "Number of soils in the soil tab (n = %d) "
                                "and soil map in maps tab (n = %d) "
                                "is unequal!" % (n_soils_sett, n_soils_map),
                                QMessageBox.Ok,
                            )
                    except Exception as msg:
                        print(
                            "Error while getting unique values in initalLoad of SoilTab:",
                            msg,
                        )
                    finally:
                        QDir().setCurrent(currentWorkingDir)
            else:
                QMessageBox.warning(
                    self,
                    "Soil - Error",
                    "Failed to load: %s"
                    % self.parent.getScenarioSettingsFile().fileName(),
                )
                DebugAndLog().writeLog(
                    "Failed to load scenario settings: ",
                    __name__,
                    self.soilModel.parent.getScenarioSettingsFile().fileName(),
                )
            # if self.soilModel.rowCount() > 0:
            #     self.pushButtonDelete.setEnabled(True)
        #         self.resizeColumns()

        # for r in range(self.soilModel.rowCount()):
        #     self.calculatePedroTransferValues(r)
        except Exception as msg:
            print("Error in initialLoad of SoilTab:", msg)
        finally:
            self.saveMe()

        self.initUI()
        return

    def initUI(self):

        clearLayout(self.layout())

        vbox_main = QVBoxLayout()

        groupbox = QGroupBox()
        groupbox.setTitle("Soil")
        vbox_group = QVBoxLayout()
        label = QLabel(self)
        label.setText(
            "Each row corresponds to one soil class in the soil map.\n"
            "Please enter all required parameter values for each soil class.\n"
            "The lower part is calculated automatically according to Saxton and Rawls (SSSAJ 2006).\n"
            "Parameterised soil classes can be saved as defaults and predefined defaults can be loaded.\n"
            "New soil classes can be added, but are not automatically placed in the soil map.\n"
            "If a soil class is deleted, it must be removed from the soil map.\n"
            "Tick the expert box on the right to activate the SOM tab."
        )
        vbox_group.addWidget(label)
        groupbox.setLayout(vbox_group)

        vbox_main.addWidget(groupbox)

        self.tab_widget = QTabWidget()
        self.tabs = []
        for soil in self.soilModel.soilObjects:

            tab = QWidget()
            tab_vbox_main = QVBoxLayout()
            table = QTableView()

            # data = [#list(soil._dictParameter.keys())
            # #     # [4, 9, 2],
            # #     # [1, 0, 0],
            # #     # [3, 5, 0],
            # #     # [3, 3, 2],
            # #     # [7, 8, 9],
            # ]

            table_model = TableModel()
            table_model.add_horizon(HorizonData(1,"H1",{}))#1, "", {}))
            table_model.add_horizon(HorizonData(2, "H2", {}))

            table.setModel(table_model)

            tab_vbox_main.addWidget(table)
            tab.setLayout(tab_vbox_main)

            self.tabs.append(tab)
            self.tab_widget.addTab(tab, soil.getName())

        vbox_main.addWidget(self.tab_widget)

        self.setLayout(vbox_main)

    ###
    # soil_model = SoilTabModel(self.mapTab, self.scenarioName)
    ###
    def saveMe(self):
        # variables for debugging
        # return self.save()
        return True


# class SoilNewTab(MainObjectTab):
#     def __init__(self, mapTab, scenarioName, mainWindow, parent=None):
#         super(SoilNewTab, self).__init__(parent)
#         self.lut = "soil.lut"
#         self.parent = mainWindow
#         self.mapTab = mapTab
#         self.dirty = False
#         self.lastDefaultDirLoad = self.parent.profile.defaultsDir
#         self.lastDefaultDirSave = self.parent.profile.defaultsDir
#         self.label.setText(scenarioName)
#         self.scenarioName = scenarioName
#         self.soilModel = SoilModel(mainWindow, mapTab)
#         self.soilDelegate = SoilDelegate(self)
#         self.initExpertGroupBox()
#         self.pushButtonDelete.setToolTip("delete a soil from this list and from map\n")
#         self.pushButtonNew.setToolTip("add a soil to the list and map\n")

#         self.initialLoad()
#         self.soilDelegate.soilDataChanged.connect(self.soilNameChanged)
#         self.soilModel.calculatePedroTransferValues.connect(self.calculatePedroTransferValues)


#         for tableView in (self.tableViewObjectList, self.tableViewParaList):
#             tableView.setModel(self.soilModel)
#             tableView.setAlternatingRowColors(True)
#             tableView.setItemDelegate(self.soilDelegate)
#             tableView.horizontalHeader().resizeSections(QHeaderView.Custom)
#             tableView.hideColumn(SC.ID)
#             tableView.setSelectionBehavior(QTableWidget.SelectRows)

#         lowerBound = SC.OTHER_COUNT + SC.PARAMETER_COUNT

#         for i in range(lowerBound, SC.WHOLE_COUNT):
#             self.tableViewObjectList.hideColumn(i)

#         for k in range(0, lowerBound):
#             # show the Name but not ID (index 1)
#             if k < 1:
#                 continue
#             self.tableViewParaList.hideColumn(k)


#         self.setTextLabel()

#     def initExpertGroupBox(self):
#         self.checkBoxTwo.hide()
#         self.checkBoxOne.setText("Specify SOM details (optional)")


#     def calculatePedroTransferValues(self, row):
#         self.soilModel.soilObjects[row].calculatePedroTransferValues(list(range(SC.PARA_START, SC.PEDOTRANSFER_STOP + 1)))

#     def setTextLabel(self):
#         self.groupBox.setTitle("Soil")
#         self.label_2.setText("Each row corresponds to one soil class in the soil map.\n"\
#                              "Please enter all required parameter values for each soil class.\n"\
#                              "The lower part is calculated automatically according to Saxton and Rawls (SSSAJ 2006).\n"\
#                              "Parameterised soil classes can be saved as defaults and predefined defaults can be loaded.\n"\
#                              "New soil classes can be added, but are not automatically placed in the soil map.\n"
#                              "If a soil class is deleted, it must be removed from the soil map.\n"
#                              "Tick the expert box on the right to activate the SOM tab.")

#     def createLookUpTable(self, sensitivity_dict):
#         lookUpTablesCreated = True
#         DebugAndLog().writeLog(__name__, "createLookUpTable")

#         for r in range(self.soilModel.rowCount()):
#             self.calculatePedroTransferValues(r)
#         sensi_list = []
#         if self.lut == sensitivity_dict["lut"]:
#             sensi_list = sensitivity_dict["list_range"]

#         model = self.tableViewObjectList.model()
#         rowRange = range(model.rowCount())

#         a_list = []
#         a_list.extend(list(range(SC.PARA_START, SC.PEDOTRANSFER_STOP + 1)))

#         columnRange = range(len(a_list))

#         header_list = []
#         header_with_name = []
#         value_list = []
#         format_count = 5

#         fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

#         objectList = model.getObjectList()
#         if len(objectList) > 0:
#             dictModelAttr = objectList[0].getAllModelAttributes()

#             # generate a list with all parameter Names
#             # this is for debug output inside the lut
#             if self.parent.lookUpFlag():
#                 header_with_name.append(unicode("None"))
#                 for cIndex, column in enumerate(columnRange):
#                     header_with_name.append(unicode(dictModelAttr[a_list[column]][1]))
#                 value_list.append(header_with_name)

#                 for i in header_with_name:
#                     if len(i) > format_count:
#                         format_count = len(i)


#             # write column number
#             header_list.append(unicode("-9"))
#             for cIndex, column in enumerate(columnRange):
#                 header_list.append(unicode(cIndex + 1))

#             value_list.append(header_list)
#             for i in header_list:
#                     if len(i) > format_count:
#                         format_count = len(i)


#             # write values
#             for rIndex, row in enumerate(rowRange):
#                 new_row_list = []
#                 new_row_list.append(unicode(rIndex + 1))

#                 for column in columnRange:
#                     new_row_list.append(unicode( qt_to_str(objectList[row].getAllModelAttributes()[a_list[column]][2]) ))

#                 for i in new_row_list:
#                     if len(i) > format_count:
#                         format_count = len(i)
#                 value_list.append(new_row_list)


#         try:
#             num_array = numpy.array(value_list, dtype=unicode)
#             fmt_str = str('%{0}s'.format(format_count))

#             if len(sensi_list) > 0:

#                 for cIndex, column in enumerate(columnRange):
#                     if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
#                         sensitivity_dict["column"] = cIndex + 1
#                         break

#                 lookUpTablesCreated = generateAndManipulate_LUT_SOIL(self.soilModel.soilObjects[0].getPedoIndex(), fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
#             else:
#                 numpy.savetxt(fileName, num_array, fmt=fmt_str)

#         except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
#             DebugAndLog().writeLog(str(why), "createLookUpTable")
#             lookUpTablesCreated = False

#         return lookUpTablesCreated

#     def resizeColumns(self):
#         for view in self.tableViewObjectList, self.tableViewParaList:
#             view.resizeColumnsToContents()
#             view.horizontalHeader().resizeSections(QHeaderView.Custom)

#     def isDirty(self):
#         if self.soilModel.dirty:
#             self.dirty = True
#         return self.dirty


#     def getSoilModel(self):
#         return self.soilModel

#     def initialLoad(self):
#         yesToAllFlag = False
#         noToAllFlag = False
#         def compare(a, b):
#             aInt = qt_to_int(a)
#             bInt = qt_to_int(b)
#             if aInt > bInt:
#                 return 1
#             else:
#                 return -1

#         try:
#             old_legend = self.soilModel.getLegends()
#             self.soilModel.soilObjects = []

#             if QFile.exists(self.soilModel.parent.getScenarioSettingsFile()):
#                 DebugAndLog().writeLog("Load: ", __name__, self.soilModel.parent.getScenarioSettingsFile().fileName())
#                 #print("initial load soil: ", self.soilModel.parent.getScenarioSettingsFile().fileName())
#                 dictLegendsFromMap = self.mapTab.getLegendsFromMap("soil")
#                 if dictLegendsFromMap is None:
#                     return
#                 sortLegendId = dictLegendsFromMap.keys()
#                 if len(sortLegendId) == 0 and len(old_legend) > 0:
#                     # map file has no legend, but soil tab does, so
#                     # update map file
#                     self.mapTab.updateMap(old_legend, "soil")
#                     dictLegendsFromMap = self.soilModel.getLegends()
#                     if '0' in dictLegendsFromMap:
#                         dictLegendsFromMap.pop('0')
#                     sortLegendId = dictLegendsFromMap.keys()
#                     if len(sortLegendId) == 0:
#                         raise Exception('sortLegendId is zero in SoilTab!\n'
#                                         'Probably because the Map does not exist.')

#                 listSavedSoilObjects = Settings.readTabData("soilObject", self.parent.getScenarioSettingsFile())

#                 for objectID in sortLegendId:
#                     dictParameters = {}
#                     #select the legend from map recognized by id
#                     objectName = dictLegendsFromMap[objectID]
#                     #objectID = id
#                     # search for saved dict in listSavedLanduseObject
#                     # recognized by id
#                     for savedObj in listSavedSoilObjects:
#                         #print(savedObj["name"],  objectName)
#                         if savedObj["id"] == str(objectID):
#                             if (objectName != savedObj["name"]) and (not yesToAllFlag) and (not noToAllFlag):
#                                 self.setDirty()
#                                 reply = QMessageBox.information(self, "Information",
#                                                         "The saved soil name in the map "
#                                                         "and in settings are different. \n"
#                                                         "\"Yes\" or \"Yes to all\" will keep the "
#                                                         "map legend name(s)\n"
#                                                         "\"No\" or \"No to all\" will use the name(s) from settings.\n"
#                                                         "\nScenario name:\t %s"
#                                                         "\nName from map: \t %s"
#                                                         "\nName from settings:\t %s" % (self.scenarioName, savedObj["name"], objectName),
#                                                         QMessageBox.Yes | QMessageBox.YesAll |QMessageBox.No | QMessageBox.NoAll)
#                                 if reply == QMessageBox.Yes:
#                                     savedObj["name"] = objectName
#                                 elif reply == QMessageBox.YesAll:
#                                     savedObj["name"] = objectName
#                                     yesToAllFlag = True
#                                 elif reply == QMessageBox.No:
#                                     pass
#                                 elif reply == QMessageBox.NoAll:
#                                     noToAllFlag = True

#                             if yesToAllFlag:
#                                 savedObj["name"] = objectName
#                             dictParameters = savedObj
#                             break

#                     soil = SoilData.SoilData(objectID, objectName, dictParameters)
#                     self.soilModel.soilObjects.append(soil)
#                 #self.soilModel.reset()
#                 self.soilModel.layoutChanged.emit()
#                 self.soilModel.dirty = False

#                 if (len(old_legend) != 0):
#                     currentWorkingDir = QDir().currentPath()
#                     try:
#                         QDir().setCurrent(self.mapTab.dirMap.path())
#                         soil_pcr = readmap(str(self.mapTab.getMapName("SoilUnit")))
#                         soil_np = pcr2numpy(soil_pcr, -9999)
#                         uniqueValues = (numpy.unique(soil_np)).tolist()[1:]
#                         n_soils_sett = len(self.soilModel.getLegends())
#                         n_soils_map = len(uniqueValues)

#                         if n_soils_sett < n_soils_map:
#                             QMessageBox.information(self, "Information",
#                                                     'Number of soils in the soil tab (n = %d) '
#                                                     'and soil map in maps tab (n = %d) '
#                                                     'is unequal!' % (n_soils_sett, n_soils_map),
#                                                     QMessageBox.Ok)
#                     except Exception as msg:
#                         print('Error while getting unique values in initalLoad of SoilTab:', msg)
#                     finally:
#                         QDir().setCurrent(currentWorkingDir)
#             else:
#                 QMessageBox.warning(self, "Soil - Error",
#                             "Failed to load: %s" % self.parent.getScenarioSettingsFile().fileName())
#                 DebugAndLog().writeLog("Failed to load scenario settings: ", __name__, self.soilModel.parent.getScenarioSettingsFile().fileName())
#             if self.soilModel.rowCount() > 0:
#                 self.pushButtonDelete.setEnabled(True)
#     #         self.resizeColumns()

#             for r in range(self.soilModel.rowCount()):
#                 self.calculatePedroTransferValues(r)
#         except Exception as msg:
#             print('Error in initialLoad of SoilTab:', msg)
#         finally:
#             self.saveMe()
#         return

#     def soilNameChanged(self, index):
#         if index.column() == SC.NAME:
#             self.mapTab.updateMap(self.soilModel.getLegends(), "soil")
#         if index.column() < SC.PARAMETER_COUNT or index.column() > SC.OTHER_COUNT:
#             self.soilModel.soilObjects[index.row()].calculatePedroTransferValues(None)
#             # this updates the changes in the ParaList-View
#             self.tableViewParaList.setFocus()
#             self.tableViewObjectList.setFocus()


#     def saveMe(self):
#         # variables for debugging
#         return self.save()

#     def apply(self):
#         return None

#     def delete(self):
#         tableView = self.tableViewObjectList
#         index = tableView.currentIndex()
#         row = index.row()
#         if not index.isValid() or not row == (self.soilModel.rowCount() - 1):
#             QMessageBox.information(self, "Information", "You can only delete the soil with the highest ID")
#             return
#         else:
#             name = qt_to_str(self.soilModel.data(self.soilModel.index(row, 0)))
#             legendId = qt_to_str(self.soilModel.data(self.soilModel.index(row, 1)))

#             if QMessageBox.question(self, "Soil - Remove",
#                 "Remove {0} with ID: {1}".format(name, legendId),
#                 QMessageBox.Yes|QMessageBox.No) == QMessageBox.No:
#                 return
#             else:
#                 self.dirty = True
#                 self.soilModel.removeRows(row)

#     def loadDefault(self):
#         fname = None
#         self.dirty = True
#         tableView = self.tableViewObjectList
#         index = tableView.currentIndex()
#         if not index.isValid():
#             QMessageBox.information(self, "Information", "Please select one soil")
#             return
#         row = index.row()

# #        if self.parent.getScenarioPath().endswith("settings.xml"):
# #            path = self.parent.getScenarioPath().replace("settings.xml", "")

#         fname = QFileDialog.getOpenFileName(self, "Load default or preconfigured soil",
#                                              self.lastDefaultDirLoad, "Select  file (*.soil)")
#         fname = fname[0]
#         if len(fname) > 0:
#             reply = QMessageBox.question(self, "Confirm", "This will override all values in this soil !\nAre you sure ?",
#                              QMessageBox.Yes, QMessageBox.No)
#             if reply == QMessageBox.Yes:
#                 self.lastDefaultDirLoad = QDir().absoluteFilePath(fname)
#                 file = QFile(fname)
#                 self.soilModel.loadFile(Settings.readTabData("soilObject", file), row)

# ############################
#     def saveDefault(self):
#         tableView = self.tableViewObjectList
#         fname = None
#         index = tableView.currentIndex()
#         if not index.isValid():
#             QMessageBox.information(self, "Information", "Please select Soil")
#             return
#         row = index.row()
#         name = qt_to_str(self.soilModel.data(self.soilModel.index(row, 0)))
#         fname = QFileDialog.getSaveFileName(self, "Soil - Save as Default", self.lastDefaultDirSave, "Soil: %s  (*.soil)" % name)
#         fname = fname[0]
#         if len(fname) > 0:
#             self.lastDefaultDirSave = QDir().absoluteFilePath(fname)
#             if not fname.endswith(".soil"):
#                 fname += ".soil"
#         if len(fname) > 0:
#             self.soilModel.saveFile(fname, row)
#         else:
#             return

#     def save(self):
#         _saved = False
#         try:
#             _saved = self.soilModel.save()
#             self.mapTab.updateMap(self.soilModel.getLegends(), "soil")
#             self.dirty = False
#         except Exception as msg:
#             print('Error in save of soiltab:', msg)
#         return _saved

#     def new(self):
#         self.dirty = True
#         row = self.soilModel.rowCount()
#         self.soilModel.insertRows(row)

#         index = self.soilModel.index(row, 0)
#         tableView = self.tableViewObjectList
#         tableView.setFocus()
#         tableView.setCurrentIndex(index)
#         tableView.edit(index)

#     def reject(self):
#         self.accept()

#     def accept(self):
#         if self.soilModel.dirty:
#             if QMessageBox.question(self, "Soil - Save?", "Save unsaved changes?", QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
#                 try:
#                     self.soilModel.save()
#                 except IOError as e:
#                         QMessageBox.warning(self, "Soil - Error",
#                         "Failed to save: %s" % e)
# #        QMainWindow.accept(self)

#     def showMap(self):
#         _path = ""
#         _currentDir = ""

#         if self.labelCurrentMapPath:
#             _path = QFileDialog.getOpenFileName(self,
#                                                        "Select Map",
#                                                        _currentDir,
#                                                        self._formats)
#             _path = _path[0]

#         if len(_path) > 0:
#             self.labelCurrentMapPath.setText(_path)


#     def setDirty(self):
#         self.dirty = True
