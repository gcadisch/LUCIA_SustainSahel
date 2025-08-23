# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import numpy
from pcraster import readmap, pcr2numpy
from PyQt5.QtCore import QFile, QDir, pyqtSignal
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QTableWidget

from src.tabs.MainObjectTab import MainObjectTab
from src.models.LanduseModel import LanduseModel, LanduseDelegate
from src.data import LanduseData
from src.core.DebugOutput import DebugAndLog
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.utils import qt_to_str, qt_to_unicode, qt_to_int
from src.configuration.SaveSettings import Settings
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

class LanduseTab(MainObjectTab):
    landuseAdded = pyqtSignal('QString', name='landuseAdded')


    def __init__(self, landcoverTab, fertiliserTab, manureTab, scenarioName, mainWindow, parent = None):
        super(LanduseTab, self).__init__(parent)

        self.lut = "landcover.lut"
        self.parent = mainWindow
        self.scenarioName = scenarioName
        self.label.setText("Land Cover:\t Scenario: " + scenarioName)
        self.lastDefaultDirLoad = self.parent.profile.defaultsDir
        self.lastDefaultDirSave = self.parent.profile.defaultsDir
        self.mapTab = landcoverTab

        self.landuseModel = LanduseModel(self.mapTab, fertiliserTab, manureTab, mainWindow)
        self.landuseDelegate = LanduseDelegate(self)
        self.pushButtonDelete.setToolTip("delete a land cover from this list and from map\n")
        self.pushButtonNew.setToolTip("add a land cover to the list and map\n")

        self.initialLoad()
        
        for tableViews in (self.tableViewObjectList, self.tableViewParaList):
            tableViews.setModel(self.landuseModel)
            tableViews.setAlternatingRowColors(True)
            tableViews.setItemDelegate(self.landuseDelegate)
            tableViews.setTabKeyNavigation(True)
#             tableViews.horizontalHeader().resizeSections(QHeaderView.Custom)

            tableViews.hideColumn(LC.LANDUSE_ID)
            tableViews.setSelectionBehavior(QTableWidget.SelectRows)

# show first half of parameters
        for i in range(LC.WHOLE_COUNT):
            if i < LC.PARAMETERS_FIRST_START or i > LC.PARAMETERS_FIRST_STOP:
                self.tableViewObjectList.hideColumn(i)



        self.tableViewObjectList.setColumnHidden(LC.NAME, False)
# show second half of parameters
        for i in range(LC.WHOLE_COUNT):
            if i < LC.PARAMETERS_SECOND_START or i > LC.PARAMETERS_SECOND_STOP:
                self.tableViewParaList.hideColumn(i)

        self.landuseDelegate.landuseDataChanged.connect(self.landuseNameChanged)

        self.setTextLabel()
        self.initExpertGroupBox()
        self.dirty = False

    def initExpertGroupBox(self):
        self.checkBoxOne.setText(u"Tick to edit litter initialisation tab")
        self.checkBoxOne.setToolTip("This will enable the page:\n"\
                                    "Litter quality")
        self.checkBoxTwo.setText(u"Tick to edit plant quality parameters tab")
        self.checkBoxTwo.setToolTip("This will enable the page:\n"\
                                    "Plant quality")
    def setTextLabel(self):
        self.groupBox.setTitle("Land cover")
        self.label_2.setText("Each row corresponds to one landcover in the maps\n"\
                             "Parameterised land covers can be saved as defaults and predefined defaults can be loaded.\n"\
                             "New land covers can be added, but are not automatically allocated in the land cover map.\n"\
                             "If land covers are deleted, they must be deleted from all land cover maps, too.\n")


    def getLandUseList(self):
        LandUseList = self.landuseModel.getObjectList()
        return LandUseList

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]

        model = self.tableViewObjectList.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.PARAMETERS_FIRST_START, LC.PARAMETERS_SECOND_STOP + 1)))
        a_list.append(LC.LANDUSE_ID)
        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1

        fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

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
                    new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))

                #calculate the length of each value for a formatted putput
                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)

                value_list.append(new_row_list)

        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))

            if len(sensi_list) > 0:
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1
                        break
                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False

        return lookUpTablesCreated

    def resizeColumns(self):
        for tableViews in (self.tableViewObjectList, self.tableViewParaList):
            tableViews.resizeColumnsToContents()

    def isDirty(self):
        if self.landuseModel.dirty or self.dirty:
            return True

    def landuseNameChanged(self,index):
        self.mapTab.updateMap(self.landuseModel.getLegends(), "landuse")


    def getLanduseModel(self):
        return self.landuseModel

    def getLanduseDelegate(self):
        return self.landuseDelegate


    def initialLoad(self):
        noToAllFlag = False
        yesToAllFlag = False
        def compare(a, b):
            aInt = qt_to_int(a)
            bInt = qt_to_int(b)
            if aInt > bInt:
                return 1
            else:
                return -1

#        import pdb
#        pdb.set_trace()
        old_legend = self.landuseModel.getLegends()
#        self.landuseModel.landuseObjects = []
        try:
            if QFile.exists(self.parent.getScenarioSettingsFile()):
                # get legend out of map
                DebugAndLog().writeLog("Load: ", __name__, self.parent.getScenarioSettingsFile().fileName())
                #print("initial load landuse: ", self.parent.getScenarioSettingsFile().fileName())
                dictLegendsFromMap = self.mapTab.getLegendsFromMap("landuse")
                if dictLegendsFromMap is None:
                    return
                sortLegendId = dictLegendsFromMap.keys()
                if len(sortLegendId) == 0 and len(old_legend) > 0:
                    self.mapTab.updateMap(old_legend, "landuse")
                    dictLegendsFromMap = self.landuseModel.getLegends()
                    if '0' in dictLegendsFromMap:
                        dictLegendsFromMap.pop('0')
                    sortLegendId = dictLegendsFromMap.keys()
                    if len(sortLegendId) == 0:
                        raise Exception('sortLegendId is zero in landuseTab!')

                temp_landuse_objs = []

                # get saved values out of settings.xml
                # this list contains dictionaries of each saved object
                # the identifier is the key and the value is the value in the dict
#                import pdb
#                pdb.set_trace()
                listSavedLanduseObjects = Settings.readTabData("landuseObject",
                                                               self.parent.getScenarioSettingsFile())

                for objectID in sortLegendId:
                    dictParameters = {}
                    #select the legend from map recognized by id
                    objectName = dictLegendsFromMap[objectID]
    #                objectID = id
                    # search for saved dict in listSavedLanduseObject
                    # recognized by id
                    for savedObj in listSavedLanduseObjects:
                        if savedObj["id"] == str(objectID):
                            if (objectName != savedObj["name"]) and (not yesToAllFlag) and (not noToAllFlag):
                                self.setDirty()
                                reply = QMessageBox.information(self, "Information",
                                                        "The saved land cover name in the map "
                                                        "and in settings are different. \n"
                                                        "\"Yes\" or \"Yes to all\" will keep the "
                                                        "map legend name(s)\n"
                                                        "\"No\" or \"No to all\" will use the name(s) from settings.\n"
                                                        "\nScenario name:\t %s"
                                                        "\nName from map: \t %s"
                                                        "\nName from settings:\t %s" % (self.scenarioName, objectName, savedObj["name"]),
                                                        QMessageBox.Yes | QMessageBox.YesAll |QMessageBox.No | QMessageBox.NoAll)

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
                            # if object is found break this loop
                            # and continue with next objectID
                            break
                    landuse = LanduseData.LanduseData(objectID, objectName, dictParameters)

                    temp_landuse_objs.append(landuse)

                #self.landuseModel.reset()
                self.landuseModel.layoutChanged.emit()
                self.landuseModel.dirty = False

                if len(temp_landuse_objs) > 0:
                    # if something is found in the save scenario then
                    # save it

                    # also one can look for items that are not in the list and
                    # then add them
                    self.landuseModel.landuseObjects = []
                    for landuse in temp_landuse_objs:
                        self.landuseModel.landuseObjects.append(landuse)

                if len(old_legend) > 0:
                    currentWorkingDir = QDir().currentPath()
                    try:
                        self.mapTab.updateMap(old_legend, "landuse")
                        QDir().setCurrent(self.mapTab.dirMap.path())
                        map_names = ''
                        n_lands_sett = len(self.landuseModel.getLegends())
                        for mapName in self.mapTab.initMapFiles('landuse'):
                            if mapName == "Select...":
                                continue
                            land_pcr = readmap(str(mapName))
                            land_np = pcr2numpy(land_pcr, -9999)
                            uniqueValues = (numpy.unique(land_np)).tolist()[1:]
                            n_lands_map = len(uniqueValues)
                            if n_lands_map > n_lands_sett:
                                map_names += str(mapName) + ' (n = %d), ' % int(n_lands_map)
                        if len(map_names) > 0:
                            QMessageBox.information(self, "Information",
                                                    'The following landuse maps do not have the '
                                                    'required number (n = %d) of land use '
                                                    'classes:\n%s.' % (n_lands_sett, map_names[:-2]) + \
                                                    '\n\nPlease increase the number of landuses in '
                                                    'the Landuse tab if they are less than those '
                                                    'in the Landcover tab or increase the number of '
                                                    'landcovers in the Landcover tab.',
                                                    QMessageBox.Ok)
                        QDir().setCurrent(currentWorkingDir)
                    except Exception as msg:
                        print('Error while getting unique values:', msg)
                    finally:
                        #self.saveMe()
                        QDir().setCurrent(currentWorkingDir)
            else:
                QMessageBox.warning(self, "Landuses - Error",
                            "Failed to load: %s" % self.parent.getScenarioSettingsFile().fileName())
            if self.landuseModel.rowCount() > 0:
                self.pushButtonDelete.setEnabled(True)
        except Exception as msg:
            print('Error in initialLoad of LanduseTab:', msg)
        finally:
            self.saveMe()
        return

    def saveMe(self):
        DebugAndLog().writeLog("SaveMe", __name__)
        return self.save()

    def delete(self, index=None):
        tableView = self.tableViewObjectList
        if self.tableViewParaList.hasFocus():
            tableView = self.tableView2
        if not index:
            index = tableView.currentIndex()
        row = index.row()

        if not index.isValid() or not row == (self.landuseModel.rowCount() - 1):
            QMessageBox.information(self, "Information", "You can only delete the land cover with the highest ID")
            return
        else:
            name = qt_to_str(self.landuseModel.data(self.landuseModel.index(row, 0)))
            legendId = qt_to_str(self.landuseModel.data(self.landuseModel.index(row, 1)))
            if QMessageBox.question(self, "Landuse - Remove",
                "Remove {0} with ID: {1}".format(name, legendId),
                QMessageBox.Yes|QMessageBox.No) == QMessageBox.No:
                return
            else:
                self.setDirty()
                self.landuseModel.removeRows(row)

    def loadDefault(self, index):
        fname = None
        tableView = self.tableViewObjectList
        if self.tableViewParaList.hasFocus():
            tableView = self.tableView2
        if not index:
            index = tableView.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one land cover")
            return

        if self.parent.getScenarioPath().endswith("settings.xml"):
            self.parent.getScenarioPath().replace("settings.xml", "")

        fname = QFileDialog.getOpenFileName(self, "Load default or preconfigured land cover",
                                            self.lastDefaultDirLoad, "Select  file (*.land)")
        fname = fname[0]
        if len(fname) > 0:

            reply = QMessageBox.question(self, "Confirm", "This will override all values in this land cover !\nAre you sure ?",
                             QMessageBox.Yes, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.lastDefaultDirLoad = QDir().absoluteFilePath(fname)
                file = QFile(fname)
                self.landuseModel.loadFile(Settings.readTabData("landuseObject", file), index.row())
        return

    def saveDefault(self, index=None):
        tableView = self.tableViewObjectList
        if self.tableViewParaList.hasFocus():
            tableView = self.tableView2
        fname = None
        if not index:
            index = tableView.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Information", "Please select one Land Cover")
            return
        row = index.row()
        name = qt_to_str(self.landuseModel.data(self.landuseModel.index(row, 0)))
        fname = QFileDialog.getSaveFileName(self, "Land Cover - Save as Default", self.lastDefaultDirSave, "Land cover: %s  (*.land)" % name)
        fname = fname[0]
        if len(fname) > 0:
            self.lastDefaultDirSave = QDir().absoluteFilePath(fname)
            if not fname.endswith(".land"):
                fname += ".land"
        if len(fname) > 0:
            self.landuseModel.saveFile(fname, row)
        return

    def new(self):
        row = self.landuseModel.rowCount()
        self.landuseModel.insertRows(row)

        index = self.landuseModel.index(row, 0)
        tableView = self.tableViewObjectList
        if self.tableViewParaList.hasFocus():
            tableView = self.tableViewParaList
        tableView.setFocus()
        tableView.setCurrentIndex(index)
        tableView.edit(index)

        self.landuseAdded.emit("TEST_NAME")

    def save(self):
        self.mapTab.updateMap(self.landuseModel.getLegends(), "landuse")
        successfullSaved = self.landuseModel.save()
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def setDirty(self):
        self.dirty = True
