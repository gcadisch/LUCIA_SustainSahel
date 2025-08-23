'''
Created on 17.04.2012

@author: Jonatan
'''
from __future__ import unicode_literals
import os
from src.pypcrastermap import PcrasterMap

from PyQt5.QtCore import QFile, QDir, QIODevice, QFileInfo, QProcess, pyqtSignal
from PyQt5.QtWidgets import QWidget, QFileDialog, QMessageBox
from src.modQt import MyButtonComboBox
from src.configuration.SaveSettings import Settings
from src.core.utils import list_remove_duplicates, qt_to_str, open_explorer


import src.globals as GLOBAL_VAR
from src.core.DebugOutput import DebugAndLog


from . import ui_LandcoverTab
class LandcoverTab(QWidget, ui_LandcoverTab.Ui_LandcoverTab):
    '''
    classdocs
    '''

    pingPongCount = -1
    landuseMapChanged = pyqtSignal()

    def __init__(self, dirMap, mainWindow, parent=None):
        '''
            Constructor
        '''
        super(LandcoverTab, self).__init__()
        self.setupUi(self)
        self.dirMap = dirMap
        self.parent = mainWindow
        self.runModelList = []
        self.mainWindow = mainWindow
        self.lastKnownLandcoverMap = ""
        self.fileLanduseMap = QFile()
        self.fileSoilMap = QFile()
        self.mapList = ()
        self._comboButtonList = []
        self.dirty = False
        self.objectList = None
        self.dictSavedMaps = None


        self.restore()
        mapList = []
        self.initComboBoxAndButtons(mapList)

        self._pushButtonCopySingleMap.released.connect(self.copySingleMap)
        self.pushButtonReload.released.connect(self.reloadButton)

        if self.dirMap.exists():
            text = "Current map path: \"" + self.dirMap.path() + "\" "
            self.labelScenarioPath.setText(text)

        self.fillComboBox()
        self.connectComboBox()

        self.pushButton.clicked.connect(self.openExplorer)
        self.pushButtonNew.clicked.connect(self.newMapList)
        self.pushButtonDelete.clicked.connect(self.deleteMap)

    def isDirty(self):
        return self.dirty

    def getLegendsFromMap(self, mapIdentifier):
        print('mapIdentifier:', mapIdentifier)
        ''' start getting selected landuse and soil map from comboBox (MyComboButtonBox)
            returning a dict. with id:name'''
        mapList = self.initMapFiles(mapIdentifier)
        print('mapList:', mapList)
        return self.extractMapLegend_CAPI(mapList)

    def resetLandCoverMapSelection(self):
        return self.lastKnownLandcoverMap

    def sortedDictValues1(self, adict):
        items = adict.items()
        items.sort()
        return [value for key, value in items]

    def extractMapLegend_CAPI(self, mapList):
        currentWorkingDir = QDir().currentPath()
        dictLegend = {}
        anzahl_dict = {}
        map = 0

        for mapName in mapList:
            qPath = "{0}/{1}".format(self.dirMap.path(), mapName)
            if QFileInfo(qPath).exists() and not mapName == "":
                map = PcrasterMap()
                map.open(qPath)

                legend_entries = map.get_legend_entries()
                anzahl = len(legend_entries)

                anzahl_dict[mapName] = anzahl - 1
                for entry in legend_entries:
                    if entry['id'] > 0:
                        if not entry['name'] in dictLegend:
                            dictLegend[int(entry['id'])] = entry['name']

                n_landuses = len(dictLegend)
                map_names = ''
                for mapName in anzahl_dict.keys():
                    if anzahl_dict[mapName] != n_landuses:
                        map_names += str(mapName) + ' (n = %d), ' % int(anzahl_dict[mapName])
                if len(map_names) > 0:
                    QMessageBox.information(self, "Information",
                        'The following landuse maps do not have the '
                        'required number (n = %d) of land use '
                        'classes:\n %s' % (n_landuses, map_names[:-2]),
                                QMessageBox.Ok)
            #print("Loading")
            #print(dictLegend)
            # Sorting
            dictLegend_sorted = {}
            for i in sorted(dictLegend):
                dictLegend_sorted[i] = dictLegend[i]
            return dictLegend_sorted

    def writeLegendsToMap_CAPI(self, dictLegend, mapName):
        for singleMapName in mapName:
            if not singleMapName == "Select...":
                dictLegend["0"] = ""

                qPath = "{0}/{1}".format(self.dirMap.path(), singleMapName)

                map = PcrasterMap()
                map.open(str(qPath))

                legend_entries = []
                for id in sorted(dictLegend):
                    legend_entries.append({'id': int(id), 'name': str(dictLegend[id])})

                #print("Setting legend entries")
                #print(qPath)
                #print(legend_entries)
                map.set_legend_entries(legend_entries)


    def updateMap(self, dictLegend, mapIdentifier, rem=False):
        mapFileName = QFile()
        if self.dirMap.exists():
            mapFileName = self.initMapFiles(mapIdentifier)
            self.writeLegendsToMap_CAPI(dictLegend, mapFileName)
        else:
            self.errorMessage("Please select dir containing the map !")

######################################################################
    def initMapFiles(self, mapIdentifier):
        a_list = []
#        if mapIdentifier == "landuse":
#            index_n = 0
#        elif mapIdentifier == "soil":
#            index_n = 1

        for comboBox in self._comboButtonList:
            for index in range(len(self.mapList)):
                if comboBox.objectName() == self.mapList[index][1]:
                    a_list.append(comboBox.getMap())
                    break
        return a_list
#######################################################################
    def initComboBoxAndButtons(self, mapList):
        # 0 LabelName, 1 objectName, ComboBoxIdentifier (like in PCRAsterfile)
        if not mapList:
            #check whether entries are already made according the xml file
            objectName = "landcoverMapObject"
            listElementStrings = []
            listElementStrings = Settings.readTabData2(objectName, self.mainWindow.getScenarioSettingsFile())
            i = 0
            saveDict = {}
            if len(listElementStrings) > 0:
                saveDict = listElementStrings[0] #converts ListElements into Dictionary
            # this iterates over the SaveDict to get all the information from the MapTab maps
            saveString = ''
            saveStringList = []
            mapList = []
            for i in saveDict:
                if saveDict[i].startswith("landuse"):
                    saveString = saveDict[i].replace(".map", "")
                    saveString = saveString.replace("landuseMap", "")
                    saveStringList.append(int(saveString))
            saveStringList.sort()
            i = 0
            for i in saveStringList:
                mapList.append([u"Year: " + str(saveStringList[int(i) - 1]) , u"landuseMap" + str(saveStringList[int(i) - 1]), "LandCover"])

            if not mapList:
                self.mapList = (
                                    ("Year: 1", "landuseMap1", "LandCover"),
                                )
            else:
                self.mapList = mapList
        else: # this is the case, if a new map is added
            self.mapList = mapList

        for a_list in self.mapList:
            cBox = MyButtonComboBox.MyButtonComboBox(a_list, self.dictSavedMaps, self.parent)
            cBox.setObjectName(a_list[1])
            self._comboButtonList.append(cBox)
            self.gridLayout.addWidget(cBox)

        if mapList: #if maps were added they need to be updated
            self.fillComboBox()
            self.connectComboBox()
#            self.save()


    def getMapName(self, identifier):
        for cb in self._comboButtonList:
            if cb._comboBox.objectName() == identifier:
                s1 = str(self.dirMap.path())
                s2 = str(cb.getMap())
                if s2 == 'Select...':
                    return ""
                s3 = os.path.join(s1,s2)
                if os.path.exists(s3):
                    return cb.getMap()
                else:
                    print("LandcoverTab: Map does not exist")
                    return ""

                return cb.getMap()

    def getLanduseMapList(self):
        landCoverMapsList = []
        for comboBox in self._comboButtonList:
            landCoverMapsList.append(str(comboBox.getMap()))

        return landCoverMapsList

    def getLanduseMapString(self, valueDict):
        raise NotImplementedError
#         #this attritbutes the correct order of landcovermaps to the luciaFile
#         newLines = ""
# #        newMapList = [] # this List contains only the landcoverMaps
#         landCoverMapsList = []
#         for comboBox in self._comboButtonList:
#             landCoverMapsList.append(comboBox.getMap())
#
# #        #build the newLine sequence
#         numberOfDaysToGo = valueDict["End="]
#
#         numberOfYearsToGo = 0;
#         try:
#             numberOfYearsToGo = int(numberOfDaysToGo) / 365
#             if  int(numberOfDaysToGo) % 365 > 0:
#                 numberOfYearsToGo += 1
#         except (ValueError) as why:
#             print("ValueError in LandcoverTab MapList{0}".format(str(why)))
#
#         numberofMaps = len(landCoverMapsList)
#         DebugAndLog.writeLog("numberOfDaysToGo from Dict\n%s" % numberOfDaysToGo)
#         DebugAndLog.writeLog("numberofMaps from Tab\n%i" % numberofMaps)
#         DebugAndLog.writeLog("numberOfYearsToGo calculated from number of days\n%i" % numberOfYearsToGo)
#         if numberofMaps > 0:
#             for inX  in range(numberOfYearsToGo):
#                 listIndex = inX % numberofMaps
#                 year = inX + 1
#                 newLines += u"if(Year eq " + str(year) + u"," + str(landCoverMapsList[listIndex]).strip("[']") + u",\n"
#
#             newLines = newLines.strip(",\n")
#             newLines += ")" * (numberOfYearsToGo + 1) + ";"
#
#
#
#         return newLines

    def createReport(self, luciaFile, valueDict):
        raise NotImplementedError
#         newLines = self.getLanduseMapString(valueDict)
#         DebugAndLog.writeLog("luciaFile name and path\n%s" % luciaFile)
#         DebugAndLog.writeLog("newLines new Lines\n%s" % luciaFile.fileName())
#         writeLinelandCoverMaps(newLines, str(luciaFile.fileName()))
# #        self._writeLinelandCoverMaps(newLines, luciaFile)
#         DebugAndLog.writeLog("asasasssa\n")
#         return True


    def _writeLinelandCoverMaps(self, newLine, _luciaFile):
        raise NotImplementedError
#        luciaFile = _luciaFile
#        print("_writeLinelandCoverMaps {0}".format(luciaFile.fileName()))
#        try:
#            if not luciaFile.open(QIODevice.ReadWrite | QIODevice.Text):
#                return
#            textStream = QTextStream(luciaFile)
#            newText = ""
#            while not luciaFile.atEnd():
#                actLine = luciaFile.readLine()
#                ## hier
#                if QStrin.(actLine).contains("if(Year eq 1,"):
#                    newText += newLine + u"\n"
#
#                elif not QStrin.(actLine).contains("if(Year eq"):
#                    newText += actLine
#
#            luciaFile.resize(0)
#            textStream << newText << "\n"
#
#        except (IOError) as e:
#            print("hello", str(e))
#
#        finally:
#            luciaFile.close()

    def copySingleMap(self):
        listMaps = None
        listMaps = QFileDialog.getOpenFileNames(self,
                                                    "Select one or more maps",
                                                    self.dirMap.path(),
                                                    "Maps(*.map)")
        listMaps = listMaps[0]
        if listMaps:
            print(__name__, "copySingleMap: ok")
            self.dirty = True
            for map in listMaps:

                destFile = self.dirMap.path() + "/" + QFileInfo(map).completeBaseName() + "." + QFileInfo(map).completeSuffix()
                if destFile == map:
                    break
                if not QFile().copy(map, destFile):
                    reply = QMessageBox.question(self, "overwrite ?", "Map: %s\nalready exists\ndo you want to overwrite ?" % (QFileInfo(map).completeBaseName() + "." + QFileInfo(map).completeSuffix()),
                                                 QMessageBox.Ok, QMessageBox.Cancel)
                    if reply == QMessageBox.Ok:
                        print(__name__, "copySingleMap: Ok")
                        if QFile.remove(destFile):
                            if not QFile().copy(map, destFile):
                                QMessageBox.information(self, "Error", "Copying file failed")
                                DebugAndLog.writeLog(__name__, "copySingleMap: Copy file failed")
                                return
                        else:
                            QMessageBox.information(self, "Error", "Overwriting file failed")
                            DebugAndLog.writeLog(__name__, "copySingleMap: Overwriting file faield")
                            return
                    if reply == QMessageBox.Cancel:
                        print(__name__, "copySingleMap: cancel")
                        continue

            self.fillComboBox()
            self.landuseMapChanged.emit()
            self.reloadMap()
        else:
            DebugAndLog.writeLog(__name__, "copySingleMap: not ok")

    def reloadButton(self):
        self.setDirtyFlag()
        self.fillComboBox()
        self.reloadMap()

    def loadMapsFromLUCGen(self):
        self.setDirtyFlag()
        if self.dirMap.exists():
            dir = self.dirMap
            a_list = []

            # <<  "lucgenY0.*"
            filter = [ "*.map", "*.MAP", "lucgenY0.*"]
            dir.setNameFilters(filter)
            a_list = dir.entryList(QDir.Files)
            a_list = [str(item) for item in a_list] # convert to normal python list

            # dont touch the dirtst Year. It should stay as it is ...
            for index, comboBox in enumerate(self._comboButtonList[1:]):
                comboBox._comboBox.blockSignals(True)
#                 currentText = comboBox._comboBox.currentText()
                comboBox._comboBox.clear()
                comboBox.setItemList(a_list)
#                 if len(currentText) > 0:
                extention = "{}".format(index + 1).rjust(3, "0")
                string_file_name = "lucgenY0.{}".format(extention )

                comboBox._comboBox.setCurrentIndex(comboBox._comboBox.findText(string_file_name))



                comboBox._comboBox.blockSignals(False)
#
#             guessed_index = 0
#             match = 0
#             string_file_name = os.path.basename(str(file))
#             for index, column_name in enumerate(COLUMN_NAMES):
#                 current_match =  SequenceMatcher(None, column_name, string_file_name).ratio()
#                 if current_match >= match:
#                     match = current_match
#                     guessed_index = index

    def fillComboBox(self):
        ''' fill the comboboxes with all maps found in map directory '''
        # this function is extremely slow
        if self.dirMap.exists():
            dir = self.dirMap

            a_list = []
            filter = [ "*.map", "*.MAP", "lucgenY0.*" ]
            
            dir.setNameFilters(filter)
            tmpList = dir.entryList(QDir.Files)
            bad = False
            for l in tmpList:
                if " " in str(l):
                    bad = True
                else:
                    a_list.append(l)
            if bad:
                if LandcoverTab.pingPongCount <= 0:
                    LandcoverTab.pingPongCount = 12
                    self.mainWindow.startPingPong(15, "There are some landuse maps with blanks in the file name. \nPlease change them if you want to use them in this project!")
#                    self.toggle = False
                    self.mainWindow.statusBarMessagePingPong()

#                QTimer.singleShot(2*1000, self.resetStatusBarMessage)
#                self.mainWindow.labelWarningStatusBar.setText("asdasasasasasasasasasasasasasasasasasasasasasas")
#                QTimer.singleShot(20*1000, self.resetStatusBarMessage)
#                QMessageBox.warning(None, "Warning", "some landcover map files names conatin blanks which is bad and should be fixt.\nThose files will not shown in the drop down")

            if not "Select..." in a_list:
                a_list.insert(0, "Select...")

            # remove duplicates
            a_list = list_remove_duplicates(a_list)
            
            for comboBox in self._comboButtonList:
                comboBox._comboBox.blockSignals(True)
                currentText = qt_to_str(comboBox._comboBox.currentText())
                comboBox._comboBox.clear()
                comboBox.setItemList(a_list)
                if currentText != '':
                    comboBox._comboBox.setCurrentIndex(comboBox._comboBox.findText(currentText))

                comboBox._comboBox.blockSignals(False)

    def connectComboBox(self):

        for comboBox in self._comboButtonList:
            if hasattr(comboBox, 'events_connected') and comboBox.events_connected:
                comboBox.mapPathShow.disconnect(self.showMap)
                comboBox.mapPathEdit.disconnect(self.editMap)
                comboBox._comboBox.currentIndexChanged.disconnect(self.reloadMap)

            comboBox.mapPathShow.connect(self.showMap)
            comboBox.mapPathEdit.connect(self.editMap)
            comboBox._comboBox.currentIndexChanged.connect(self.reloadMap)
            comboBox.events_connected = True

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
        aguilaProcess.startDetached(self.mainWindow.profile.listFiles[GLOBAL_VAR.AGUILA], [ "-2", mapFileName])
        if not aguilaProcess.waitForStarted():
            return False
        aguilaProcess.read()
        if aguilaProcess.exitCode() == 1:
            QMessageBox.critical(self, "aguila failed ...",
                                 "Sorry aguila.exe failed")
        QDir().setCurrent(currentWorkingDir)

    def openExplorer(self):
        open_explorer(self.dirMap.path())
        
    def newMapList(self):
        mapList = []
        a = len(self._comboButtonList)
        #append the name of the new map
        mapList.append([u"Year: %i" % (a + 1) , u"landuseMap%i" % (a + 1), "LandCover"])
        self.mapList.append(mapList)
        self.initComboBoxAndButtons(mapList)

    def deleteMap(self):
        # delete the last row of the GridLayout...
        if len(self._comboButtonList) > 1:
            cb = self._comboButtonList.pop()
            cb._comboBox.hide()
            cb._label.hide()
            cb._pushButton.hide()
            cb._pushButtonEditMap.hide()
            self.gridLayout.removeWidget(cb)
            self.setDirtyFlag()
            #update map a_list
            del self.mapList[:]
#            a = len(self._comboButtonList)
            #append the name of the new map
            for index in range(len(self._comboButtonList)):
                self.mapList.append([u"Year: %i" % (index + 1) , u"landuseMap%i" % (index + 1), "LandCover"])
            print(self.mapList)

    def editMap(self, file):
        '''
        call the pcraster-tool "mapedit.exe"
        '''
        #print
        currentWorkingDir = QDir().currentPath()
        mapFileName = self.dirMap.path() + "/" + file
        errorFile = QFile(self.mainWindow.getScenarioPath() + "/mapedit.error")
        mapEditProcess = QProcess()
        mapEditProcess.setWorkingDirectory(self.dirMap.path())
        mapEditProcess.setStandardErrorFile(errorFile.fileName(), QIODevice.Append)
        mapEditProcess.startDetached(self.mainWindow.profile.listFiles[GLOBAL_VAR.MAPEDIT], [ mapFileName ])
        if not mapEditProcess.waitForStarted():
            return False
        mapEditProcess.read()
        if mapEditProcess.exitCode() == 1:
            QMessageBox.critical(self, "mapedit faild ...",
                                 "Sorry aguila.exe faild")
        QDir().setCurrent(currentWorkingDir)

    def saveMe(self):
        '''
        will save all tab-specific data
        '''
        return self.save()

    def getMapList(self):
        return self.mapList

    def reloadMap(self):
        '''
        will be called when combobox has changed.
        The objectName() is set in initComboBoxAndButtons()
        '''
        #if len(self.mapList) > 1: #the signal should only be emitted, if the first ComboBox changes
        print(self.mapList[0][2])
        if self.sender().objectName() == self.mapList[0][2]:
            self.landuseMapChanged.emit()
        self.setDirtyFlag()

    def setDirtyFlag(self):
        self.dirty = True

    def restore(self):
        objectName = "landcoverMapObject"
        self.dictSavedMaps = Settings.readTabData(objectName, self.mainWindow.getScenarioSettingsFile())
        if len(self.dictSavedMaps) > 0:
            self.dictSavedMaps = self.dictSavedMaps[0]

    def save(self):
        DebugAndLog().writeLog("Map is saved ....", "file:   ", self.mainWindow.getScenarioSettingsFile().fileName())
        successfullSaved = None
        objectName = "landcoverMapObject"
        tabName = "landcoverTabMaps"
        listElementStrings = []


        ##### CHANGE

        # this reads the tabData already entered from the MapTab
#        listElementStrings = Settings.readTabData(objectName, self.mainWindow.getScenarioSettingsFile())
#        self.convertMaptoAsc(listElementStrings)

        saveString = ''
        saveString += "<" + objectName + " "
        i = 0
        saveDict = {}
        if len(listElementStrings) > 0:
            saveDict = listElementStrings[0] #converts ListElements into Dictionary
        # this iterates over the SaveDict to get all the information from the MapTab maps
        for i in saveDict:
            o = 0
            text = ''
            for char in i:
                o += 1
                if o < 6:
                    text.append(char)
            if not text == "landu":
                saveString += "%s=\"%s\" " % (i, saveDict[i])

        #add the comboBoxes from the MapTab
        for comboBox in self._comboButtonList:
            saveString += comboBox.objectName() + "=\"" + qt_to_str(comboBox._comboBox.currentText()) + "\" "

        saveString += " />\n" #close objects

        listElementStrings = []
        listElementStrings.append(saveString)

        #this function removes all entries in the xml-file
        # belonging to this tab
        Settings.clearTabData(tabName, self.mainWindow.getScenarioSettingsFile())

        successfullSaved = Settings.saveTabData(tabName, self.mainWindow.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def errorMessage(self, message):
        QMessageBox.warning(self, "Map Error",
                            message,
                            QMessageBox.Ok)
