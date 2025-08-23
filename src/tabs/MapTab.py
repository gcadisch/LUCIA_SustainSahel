'''
Created on 21.12.2009

@author: jequit
'''
from __future__ import unicode_literals
import os
from PyQt5.QtCore import QFile, QDir, QIODevice, QFileInfo, QProcess, pyqtSignal
from PyQt5.QtWidgets import QWidget, QFileDialog, QMessageBox, QComboBox
from pcraster import slope, report
from src.core.utils import list_remove_duplicates, qt_to_str, open_explorer

from src.pypcrastermap import PcrasterMap
from src.core.DebugOutput import DebugAndLog
from src.modQt import MyButtonComboBox
from src.configuration.SaveSettings import Settings
import src.globals as GLOBAL_VAR
from . import ui_MapTab


class MapTab(QWidget, ui_MapTab.Ui_MapTab):
    '''
    classdocs
    '''
    soilMapChanged = pyqtSignal()

    def __init__(self, dirMap, mainWindow,  parent = None):
        '''
            Constructor
        '''
        super(MapTab, self).__init__()
        self.setupUi(self)
        self.dirMap = dirMap
        self.fileHandle = ""
        self.mainWindow = mainWindow
        self.fileLanduseMap = QFile()
        self.fileSoilMap = QFile()
        self.mapList = ()
        self._comboButtonList = []
        self.dirty = False
        self.objectList = None
        self.dictSavedMaps = None

        self.mainWindow.profile
        self.restore()
        self.initComboBoxAndButtons()

        self._pushButtonCopySingleMap.released.connect(self.copySingleMap)
        self.pushButtonReload.released.connect(self.reloadButton)

        if self.dirMap.exists():
            text = "Current map path: \"" + self.dirMap.path() + "\" "
            self.labelScenarioPath.setText(text)

        self.fillComboBox()
        try:
            for comboBox in self._comboButtonList:
                comboBox.mapPathShow.connect(self.showMap)
                comboBox.mapPathEdit.connect(self.editMap)
                comboBox._comboBox.currentIndexChanged.connect(self.reloadMap)
        except (AttributeError) as why:
            print(str(why))

        self.pushButton.clicked.connect(self.openExplorer)

    def isDirty(self):
        return self.dirty

    def getLegendsFromMap(self, mapIdentifier):
        ''' start getting selected landuse and soil map from comboBox (MyComboBuutonBox)
            returning a dict. with id:name'''
        mapName = self.initMapFiles(mapIdentifier)
        if mapName == 'Select...':
            return None
        return self.extractMapLegend_CAPI(mapName)

    # def sortedDictValues1(self,adict):
    #     items = adict.items()
    #     items.sort()
    #     return [value for key, value in items]
    def sortedDictValues1(self,adict):
        items = {k:v for k,v in sorted(adict.items(),key = lambda item: item[1])}
        return list(items.values())

    def extractMapLegend_CAPI(self, mapName):
        dictLegend = {}
        qPath = "{0}/{1}".format(self.dirMap.path(), mapName)
        if QFileInfo(qPath).exists() and not mapName == "":
            map = PcrasterMap()
            map.open(str(qPath))

            legend_entries = map.get_legend_entries()
            anzahl = len(legend_entries)
            
            dictLegend = {}
            for entry in legend_entries:
                if entry['id'] > 0:
                    if not entry['name'] in dictLegend:
                        dictLegend[entry['id']] = entry['name']
        
        #print("Loading (MapTab)")
        #print(dictLegend)
        return dictLegend

    def writeLegendsToMap_CAPI(self, dictLegend, mapName):
        returnVal = False
        test = 0
        dictLegend["0"] = "legend"
        qPath = "{0}/{1}".format(self.dirMap.path(), mapName)
        if QFileInfo(qPath).exists():
            map = PcrasterMap()
            map.open(str(qPath))

            legend_entries = []
            for id in sorted(dictLegend):
                legend_entries.append({'id': int(id), 'name': str(dictLegend[id])})

            #print("Setting legend entries (MapTab)")
            #print(qPath)
            #print(legend_entries)
            map.set_legend_entries(legend_entries)
            returnVal = True
        return returnVal

    def updateMap(self, dictLegend , mapIdentifier, rem=False):
        try:
            mapFileName = QFile()
            if self.dirMap.exists():
                mapFileName = self.initMapFiles(mapIdentifier)
                self.writeLegendsToMap_CAPI(dictLegend, mapFileName)
            else:
                self.errorMessage("Please select dir containing the map!")
        except Exception as msg:
            print('Error in updateMap of MapTab:', msg)

######################################################################
    def initMapFiles(self, mapIdentifier):
        if mapIdentifier == "soil":
            index = 0
        elif mapIdentifier == "dem":
            index = 2
        else:
            raise ValueError('Wrong map identifier in MapTab:', mapIdentifier)
        for comboBox in self._comboButtonList:
            if comboBox.objectName() == self.mapList[index][1]:
                path = comboBox.getMap()
                break
        return path
#######################################################################
    #TODO: add a slopes viewing
    def initComboBoxAndButtons(self):
        # 0 LabelName, 1 objectName, ComboBoxIdentifier (like in PCRAsterfile)
        self.mapList = (
                            #("Land cover map:", "landuseMap", "LandCover"),
                            ("Soil map:", "soilMap", "SoilUnit"),
                            ("Area map:","areaMap","AreaMap"),
                            ("Dem map:","demMap","DEM"),
                            ("Ldd map:","lddMap","LDD"),
                            ("Lakes map:", "lakesMap", "Lakes"),
                            ("Testpoints:", "testPointMap", "TestPoints"),
                            ("Slope map:", "demSlopeMap", "DEMSlope"),
                            ("Road map:", "roadMap", "Road"),
                            ("Population map:", "popMap", "PopMap")
                        )

        for a_list in self.mapList:
            cBox = MyButtonComboBox.MyButtonComboBox(a_list, self.dictSavedMaps)
            cBox.setObjectName(a_list[1])
            self._comboButtonList.append(cBox)
            if a_list[1] == "demSlopeMap":
                cBox._pushButtonEditMap.setEnabled(False)
            self.gridLayout.addWidget(cBox)

    def addBackButton(self, action, tabName):
        cb = self.getMyComboBoxWidget("Road")
        cb.showCustomContextMenue(action, tabName)

    def getMapName(self, identifier):
#        import pdb
#        pdb.set_trace()
        for cb in self._comboButtonList:
            if cb._comboBox.objectName() == identifier:
                s1 = str(self.dirMap.path())
                s2 = str(cb.getMap())
                s3 = os.path.join(s1,s2)
                if os.path.exists(s3):
                    return cb.getMap()
                else:
                    return ""

    def copySingleMap(self):
        listMaps = None
        listMaps = QFileDialog.getOpenFileNames(self,
                                                "Select one or more maps",
                                                self.dirMap.path(),
                                                "Maps(*.map)")
        listMaps = listMaps[0]
        if listMaps:
#             print(__name__, "copySingleMap: ok")
            self.dirty = True
            for map in listMaps:

                destFile = self.dirMap.path() + "/" + QFileInfo(map).completeBaseName() + "." + QFileInfo(map).completeSuffix()
                if destFile == map:
                    break
                if not QFile().copy(map, destFile):
                    reply = QMessageBox.question(self, "overwrite ?", "Map: %s\nalready exists\ndo you want to overwrite ?" % (QFileInfo(map).completeBaseName() + "." + QFileInfo(map).completeSuffix()),
                                                 QMessageBox.Ok, QMessageBox.Cancel)
                    if reply == QMessageBox.Ok:
#                         print(__name__, "copySingleMap: Ok")
                        if QFile.remove(destFile):
                            if not QFile().copy(map, destFile):
                                QMessageBox.information(self, "Error", "Copy file faild")
                                DebugAndLog.writeLog( __name__, "copySingleMap: Copy file faild")
                                return
                        else:
                            QMessageBox.information(self, "Error", "Overwrite file faild")
                            DebugAndLog.writeLog( __name__, "copySingleMap: Overwrite file faild")
                            return
                    if reply == QMessageBox.Cancel:
#                         print(__name__, "copySingleMap: cancel")
                        continue

            self.fillComboBox()
            self.soilMapChanged.emit()
            self.reloadMap()
        else:
            DebugAndLog.writeLog( __name__, "copySingleMap: not ok")

    def reloadButton(self):
        self.setDirtyFlag()
        self.fillComboBox()
        self.reloadMap()


    def getMapComboBoxLayout(self):
        return self.gridLayout

    def getMyComboBoxWidget(self, identifier):
        for cb in self._comboButtonList:
            if cb._comboBox.objectName() == identifier:
                return cb

        return None

    def getComboBox(self, identifier):
        for cb in self._comboButtonList:
            if cb._comboBox.objectName() == identifier:
                s1 = str(self.dirMap.path())
                s2 = str(cb.getMap())
                if s2 == 'Select...':
                    return QComboBox()
                s3 = os.path.join(s1,s2)
                if os.path.exists(s3):
                    return cb.getComboBox()
                else:
                    print("MapTab (getComboBox): Map '%s' does not exist" % s2)
                    return QComboBox()
        return QComboBox()

    def fillComboBox(self):
        # diese Funktionen ist enytrem langsam
        ''' fill the comboboxes with all maps found in map directory '''

        if self.dirMap.exists():
            dir = self.dirMap
            a_list = []
            filter = [ "*.map", "*.MAP" ]

            dir.setNameFilters(filter)
            a_list = dir.entryList(QDir.Files)
            a_list = [str(item) for item in a_list] # convert to normal python list

            if not "Select..." in a_list:
                a_list.insert(0, "Select...")

            a_list = list_remove_duplicates(a_list)
            
            for comboBox in self._comboButtonList:
                comboBox._comboBox.blockSignals(True)
                currentText = qt_to_str(comboBox._comboBox.currentText())
                comboBox._comboBox.clear()
                comboBox.setItemList(a_list)
                if currentText != '':
                    comboBox._comboBox.setCurrentIndex(comboBox._comboBox.findText(currentText))

                comboBox._comboBox.blockSignals(False)
            self.slopesMap()
        return

    def showMap(self, file):
        '''
        call the pcraster-tool "aguila.exe"
        '''
        currentWorkingDir = QDir().currentPath()
        mapFileName = self.dirMap.path() + "/" + file
        errorFile = QFile(self.mainWindow.getScenarioPath() + "/aguila.error")
        aguilaProcess = QProcess()
        aguilaProcess.setWorkingDirectory(self.dirMap.path())
        aguilaProcess.setStandardErrorFile(errorFile.fileName(), QIODevice.Append)
        aguilaProcess.startDetached(self.mainWindow.profile.listFiles[GLOBAL_VAR.AGUILA], [ "-2",  mapFileName ])
        if not aguilaProcess.waitForStarted():
            return False
        aguilaProcess.read()
        if aguilaProcess.exitCode() == 1:
            QMessageBox.critical(self, "aguila failed ...",
                                 "Sorry aguila.exe failed")
        QDir().setCurrent(currentWorkingDir)

    def openExplorer(self):
        open_explorer(self.dirMap.path())

    def editMap(self, file):
        '''
        call the pcraster-tool "mapedit.exe"
        '''
        if str(file) == "testpoints.map":
            self.dirty = True
        currentWorkingDir = QDir().currentPath()
        mapFileName = self.dirMap.path() + "/" + file
        errorFile = QFile(self.mainWindow.getScenarioPath() + "/mapedit.error")

        mapEditExe = self.mainWindow.profile.listFiles[GLOBAL_VAR.MAPEDIT]

        if not os.path.exists(mapEditExe):
            QMessageBox.critical(self, "Map Editor Failed",
                                 "Sorry, the map editor configured '{}' does not exist or is not an executable program. Please configure the settings in Tools -> Options".format(mapEditExe))

        mapEditProcess = QProcess()
        mapEditProcess.setWorkingDirectory(self.dirMap.path())
        mapEditProcess.setStandardErrorFile(errorFile.fileName(), QIODevice.Append)
        mapEditProcess.startDetached(mapEditExe, [ mapFileName ])
        if not mapEditProcess.waitForStarted():
            return False
        mapEditProcess.read()
        if mapEditProcess.exitCode() == 1:
            QMessageBox.critical(self, "Map Editor Failed",
                                 "Sorry, the map editor configured '{}' returned an error code.".format(mapEditExe))
        QDir().setCurrent(currentWorkingDir)


    def saveMe(self):
        '''
        will save all tab-specific data
        '''
        return self.save()

    def slopesMap(self):
        dem_name = str(self.initMapFiles("dem"))
        dem_dir = str(self.dirMap.absolutePath())
        full_dem_path  = os.path.join(dem_dir, dem_name)

        # should be the same in choicesuit tab
        full_slopes_path = os.path.abspath(os.path.join(dem_dir, 'dem_slope.map'))

        if os.path.exists(full_dem_path):
#            print(full_dem_path)
#            print(full_slopes_path)
#            if not os.path.exists(full_slopes_path):
#                print('Creating slopes map...')
            try:
                dem_slope = slope(full_dem_path)
                report(dem_slope, str(full_slopes_path))
                if hasattr(self.mainWindow, 'ChoiceSuit'):
                    self.mainWindow.ChoiceSuit.initParameters()
                    self.mainWindow.ChoiceSuit.configureTableCell()
                    self.mainWindow.ChoiceSuit.saveCurrentState()
                else:
#                    print('ChoiceSuit does not exist!')
                    pass
            except Exception as msg:
                print(f'Error while creating slope map in MapTab {msg.__class__} Check if the DEM is correct.')
#                raise Exception
#            else:
#                print('Slopes map exists already')
#                pass

        else:
            print("DEM file 'dem_slope.map' not found in: " + dem_dir)
        return

    def reloadMap(self):
        '''
        will be called when combobox has changed.
        The objectName() is set in initComboBoxAndButtons()
        '''
        try:
            if self.sender().objectName() == self.mapList[0][2]:
                self.soilMapChanged.emit()
            elif self.sender().objectName() == self.mapList[2][2]:
                self.slopesMap()
                self.fillComboBox()

            self.setDirtyFlag()
        except Exception as msg:
            print('Exception in reloadMap of MapTab:', msg)
        return

    def setDirtyFlag(self):
        self.dirty = True

    def restore(self):
        objectName = "mapObject"
        self.dictSavedMaps = Settings.readTabData(objectName, self.mainWindow.getScenarioSettingsFile())
        if len(self.dictSavedMaps) > 0:
#            print('restore - dictSavedMaps:', self.dictSavedMaps)
            self.dictSavedMaps = self.dictSavedMaps[0]

    def save(self):
        DebugAndLog().writeLog("Map is saved ....", "file:   ", self.mainWindow.getScenarioSettingsFile().fileName())
        successfullSaved = None
        objectName = "mapObject"
        tabName = "maps"
        listElementStrings = []
        #this function removes all entries in the xml-file
        # belonging to this tab
        Settings.clearTabData(tabName, self.mainWindow.getScenarioSettingsFile())
        #return True

        # saveString contains only the landuseObject- XMLElements
        saveString = ''
        saveString += "<" + objectName + " "
        for comboBox in self._comboButtonList:
            saveString += comboBox.objectName() + "=\"" + qt_to_str(comboBox._comboBox.currentText()) + "\" "

        saveString += " />\n" #close objects
        listElementStrings.append(saveString)
        #print('save - listElementStrings:', listElementStrings)
        successfullSaved = Settings.saveTabData(tabName, self.mainWindow.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def errorMessage(self, message):
        QMessageBox.warning(self, "Map Error",
                            message,
                            QMessageBox.Ok)
