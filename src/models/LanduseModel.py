# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from PyQt5.Qt import Qt
from PyQt5.QtCore import (QAbstractTableModel, QIODevice, QTextStream, QFile, QModelIndex, QSize, QRegExp, QDate, pyqtSignal)
from PyQt5.QtGui import QColor, QRegExpValidator
from PyQt5.QtWidgets import (QItemDelegate, QTextEdit, QSpinBox, QLineEdit,
                         QDoubleSpinBox, QComboBox,
                         QMessageBox, QWidget, QDateEdit, QCalendarWidget)
from src.core.utils import qt_to_str, qt_to_int, qt_to_float, qt_to_bool, ModelValue

# Include the const variables from Landuse to select the
# variable with LC.CONST_NAME
# LC means Landuse Const
from src.data.LanduseData import LanduseData
from src.core.DebugOutput import DebugAndLog
import src.globals.landuse as LC
from src.styles.MyColors import MyColors
from src.configuration.SaveSettings import Settings

CODEC = "UTF-8"

class LanduseModel(QAbstractTableModel):

    calculateBioMass = pyqtSignal(QModelIndex, name='calculateBioMass')

    def __init__(self, mapTab, fertiliserTab, manureTab, mainWindow):
        super(LanduseModel, self).__init__()
        self.parent = mainWindow
        self.mapTab = mapTab
        self.fertiliserTab = fertiliserTab
        self.manureTab = manureTab
        # TODO self.parent.actionShow_default.changed.connect(self.reset)
        self.landuseObjects = []
        self.rootBrown = QColor(214, 99, 33, 170)
        self.leafGreen = QColor(148, 214, 57, 170)
        self.hearvestRed = QColor(255, 204, 51, 170)
        self.dropDownEstimationList = ["Destructive", "Allometric", "Plateau", "Gompertz"]
        self.dirty = False
        
    def setDirty(self):
        self.dirty = True

    def setAssimilatesTab(self, assimilateTab):
        self.assimilateTab = assimilateTab

    def getAssimilatesTab(self):
        return self.assimilateTab

    def loadFile(self, listSavedValues, row):
        ''' this is called if a default file should be loaded '''
        landuseParameters = self.landuseObjects[row].getParaList()
        savedValues = listSavedValues[0]
        for item in landuseParameters:
            try:
                item.setValue(savedValues[str(item.getIdentifier())])
            except KeyError: pass

        self.setDirty()
        self.dataChanged.emit(self.index(row, 0), self.index(row, len(landuseParameters)))

    def save(self):
        successfullSaved = False
        try:
            DebugAndLog().writeLog("Function: LanduseModel.save()")
            objectName = "landuseObject"
            tabName = "landuse"

            listElementStrings = []
            # this function removes all entries in the xml-file
            # belonging to this tab
            Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())

            for landuse in self.landuseObjects:

                # sanity check for mismatch in LC indexes
                paraList = landuse.getParaList()
                idx = 0
                while idx < LC.WHOLE_COUNT:
                    if paraList[idx].getIndex() != idx:
                        QMessageBox.critical(None, "Sanity Check", "LanduseData index mismatch at offset " + str(idx))
                        break
                    idx = idx + 1

                # saveString contains only the landuseObject- XMLElements

                saveString = ''
                saveString += "<" + objectName + " "
                a_list = landuse.getParaList()

                for i in a_list:
                    type = i.type()
                    identifier = i.getIdentifier()
                    if type == "s":
                        saveString += " " + identifier + "=\"" + qt_to_str(i.getValue()) + "\""
                    elif type == "b":
                        saveString += " " + identifier + "=\"" + qt_to_str(qt_to_int(i.getValue())) + "\""
                    elif type == "i":
                        saveString += " " + identifier + "=\"" + qt_to_str(qt_to_float(i.getValue())) + "\""
                    else:
                        print("Error in LanduseModel save: wrong type definition for parameter: " + str(identifier))
                saveString += " />\n"  # close objects
                listElementStrings.append(saveString)
            successfullSaved = Settings.saveTabData(tabName, self.parent.getScenarioSettingsFile(), listElementStrings)
            if successfullSaved :
                self.dirty = False
                DebugAndLog().writeLog("Function: LanduseModel.save() successfullSaved")
            else:
                DebugAndLog().writeLog("Function: LanduseModel.save() ERROR this is serious !!!!!!!!!!!!!!!!!!!!!")

        except() as why:
            DebugAndLog().writeLog(f"\n\n\tSerious problem occurred in landuseModel during save\n\n\n{str(why)}")
            QMessageBox.critical(None, "ERROR", "Save LanduseData failed")

        return successfullSaved


    def saveFile(self, fileName, row):
        fh = None
        try:
            fh = QFile(fileName)
            if not fh.open(QIODevice.WriteOnly):
                raise IOError(fh.errorString())
            stream = QTextStream(fh)
            stream.setCodec(CODEC)
            stream << ("<?xml version=\"1.0\" encoding=\"%s\"?>\n"
                       "<!DOCTYPE LANDUSE_DEFAULT>\n"
                       "<LANDUSE_DEFAULT VERSION=\"1.0\">\n" % CODEC)

            landuse = self.landuseObjects[row]
            stream << "<landuseObject"
            a_list = landuse.getParaList()
            for i in a_list:
                type = i.type()
                identifier = i.getIdentifier()
                if identifier == "id" or identifier == "name":
                    continue
                if type == "s":
                    stream << " " << identifier << "=\"" << qt_to_str(i.getValue()) << "\""
                if type == "b":
                    stream << " " << identifier << "=\"" << qt_to_str(qt_to_int(i.getValue())) << "\""
                if type == "i":
                    stream << " " << identifier << "=\"" << qt_to_str(qt_to_float(i.getValue())) << "\""
            stream << " />\n"  # close objects
            stream << "</LANDUSE_DEFAULT>"
        except(IOError, OSError, ValueError) as e:
            print("Failed to load: %s" % (e))
        finally:
            if fh is not None:
                fh.close()

    def rowCount(self, index=QModelIndex()):
        return len(self.landuseObjects)

    def columnCount(self, index=QModelIndex()):
        return LC.WHOLE_COUNT

    def getLanduseObject(self):
        return self.landuseObjects

    def getObjectList(self):
        return self.landuseObjects

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.landuseObjects)):
            return ModelValue()
        landuse = self.landuseObjects[index.row()]
        dictLanduseData = landuse.getAllModelAttributes()
        column = index.column()

        if role == Qt.CheckStateRole:
            if column in LC.MANAGEMENT_FLAG_RANGE or \
                column == LC.BURN_COLLECT or column in LC.CHECK_BOX_PARAMETER:
                return ModelValue(dictLanduseData[column][2])
            else: return ModelValue()
        elif role == Qt.DisplayRole:
            if column == LC.FLAGINTERCROP:
                return ModelValue('')
            if not hasattr(self,'mask_calculatebiomass_signal') or self.mask_calculatebiomass_signal == False:
                self.calculateBioMass.emit(index)
                self.mask_calculatebiomass_signal = True
            if column == LC.DEFAULT_DROPDOWN:
                dropDownIndex = qt_to_int(dictLanduseData[column][2])
                if dropDownIndex < 0:
                    return ModelValue("Select ...")
                else:
                    return ModelValue()
            elif column == LC.LANDUSE_ID:
                return ModelValue(dictLanduseData[column][2])
            elif column == LC.BURN_COLLECT or column in LC.CHECK_BOX_PARAMETER:
                return ModelValue()
            elif column >= LC.RUNSPEC_STRESS_START and column <= LC.RUNSPEC_STRESS_STOP:
                return ModelValue(dictLanduseData[column][2])
            elif column >= LC.MANU_START and column <= LC.FERTILISER_STOP:
                if column in LC.FERTIL_DROP_DOWN_INDEX or\
                    column in LC.MANUR_DROP_DOWN_INDEX:
                    dropDownIndex = qt_to_int(dictLanduseData[column][2])
                    if dropDownIndex < 0:
                        return ModelValue("Select ...")
                    else:
                        try:
                            if column in LC.MANUR_DROP_DOWN_INDEX:
                                return ModelValue(self.manureTab.getManuList()[dropDownIndex])
                            else:
                                return ModelValue(self.fertiliserTab.getFertilList()[dropDownIndex])
                        except IndexError:
                            pass
                elif column in LC.DATE_TYPS:
                    v = qt_to_str(dictLanduseData[column][2])
                    v = v.replace("1999-", "")
                    return ModelValue(v)
                else:
                    return ModelValue(qt_to_float(dictLanduseData[column][2]))
            elif column in LC.DATE_TYPS:
                v = qt_to_str(dictLanduseData[column][2])
                v = v.replace("1999-", "")
                return ModelValue(v)
            elif column >= LC.ESTIMATION_START and column <= LC.ESTIMATION_STOP:
                if column == LC.ESTIMATION_DROPDOWN:
                    dropDownIndex = qt_to_int(dictLanduseData[column][2])
                    if dropDownIndex < 0:
                        return ModelValue("Select ...")
                    else:
                        return ModelValue(self.dropDownEstimationList[dropDownIndex])
                else:
                    return ModelValue(dictLanduseData[column][2])
            elif column == LC.NAME or column >= LC.PARAMETERS_FIRST_START or column in LC.MANAGEMENT_PARA_RANGE:
                if column == LC.PARA_SECONDCROPID:
                    defaultValue = self.landuseObjects[0].getAllModelAttributes()[column][7]
                    if defaultValue == dictLanduseData[column][2]:
                        # Wert nicht setzen da sonst eine Reihenfolgeaenderung eine falsche ID haette
                        dictLanduseData[column][2] = ModelValue(index.row() + 1)

                        return ModelValue(ModelValue(index.row() + 1))
                return ModelValue(dictLanduseData[column][2])
            else:
                return ModelValue()
        elif role == Qt.BackgroundRole:
            if column >= LC.ESTIMATION_START and column <= LC.ESTIMATION_STOP:
                if column == LC.ESTIMATION_DROPDOWN:
                    return ModelValue()
                elif column == LC.ESTIMATION_A:
                    return ModelValue(QColor(Qt.gray))
                elif column == LC.ESTIMATION_B:
                    return ModelValue(QColor(Qt.gray))
                else:
                    dropDownIndex = qt_to_str( self.index(index.row(), LC.ESTIMATION_DROPDOWN).data(Qt.DisplayRole) )
                    if  dropDownIndex == self.dropDownEstimationList[0]:
                        if column == LC.ESTIMATION_W:
                            return ModelValue(QColor(128, 255, 128))
                        else: return ModelValue(QColor(250, 230, 250))
                    elif  dropDownIndex == self.dropDownEstimationList[1]:
                        if column >= LC.ESTIMATION_DBH and column <= LC.ESTIMATION_SHOOTRATIO:
                            return ModelValue(QColor(128, 255, 128))
                        else: return ModelValue(QColor(250, 230, 250))
                    elif  dropDownIndex == self.dropDownEstimationList[2]:
                        if column >= LC.ESTIMATION_EXPON_K and column <= LC.ESTIMATION_STAND_AGE:
                            return ModelValue(QColor(128, 255, 128))
                        else: return ModelValue(QColor(250, 230, 250))
                    elif  dropDownIndex == self.dropDownEstimationList[3]:
                        if column >= LC.ESTIMATION_MAXBIO and column <= LC.ESTIMATION_D:
                            return ModelValue(QColor(128, 255, 128))
                        else: return ModelValue(QColor(250, 230, 250))
                    else: return ModelValue(QColor(250, 230, 250))
            elif column in (LC.BURN_COLLECTDAY, LC.BURN_RATIOCOLLECTED):
                burn_value = qt_to_str( index.model().index(index.row(), LC.BURN_COLLECT).data(Qt.CheckStateRole) )
                if qt_to_str(burn_value) == "2":
                    return ModelValue()
                else:
                    return ModelValue(QColor(Qt.gray))
            elif column == LC.PARA_PLANTINGDENS:
                return ModelValue(QColor(Qt.gray))

# hier ein Beispiel wie man Zellen farbig macht zu beachen ist das im TableView noch ein model.reset() aufgerufen werden muss damit die Farbe gezeichnet wird
#             elif column in LC.MANAGEMENT_PARA_RANGE:
#                 if column == LC.PARA_CUTTREEDAY:
#                     if qt_to_bool(self.index(index.row(), LC.FLAGANNUAL).data(Qt.CheckStateRole)):
#                         print("green in model")
#                         return ModelValue(QBrush (QColor(Qt.green)))
#                     else:
#                         slashingDayValue = qt_to_str( landuse.getAllModelAttributes()[LC.PARA_CUTTREEDAY][2] )
#                         if QDate().fromString(slashingDayValue, Qt.ISODate).isValid():
#                             j = QDate().fromString(slashingDayValue, Qt.ISODate).toJulianDay() - QDate(1999,1,1).toJulianDay() + 1
#                             if j  < 2:
#                                 return ModelValue(QBrush (QColor(Qt.blue)))
#                             else:
#                                 return ModelValue(QBrush (QColor(Qt.white)))
#                         else:
#                             return ModelValue(QBrush (QColor(Qt.white)))
#                 else:
#                     return ModelValue(QBrush (QColor(Qt.white)))

            elif column == LC.PARA_THOUSANDSEED:
                if qt_to_bool(self.index(index.row(), LC.FLAGEXISTINGVEGETATION).data(Qt.CheckStateRole)):
                    return ModelValue(QColor(250, 230, 250))
                else:
                    return ModelValue()
            elif column >= LC.SUCCESSION_START and column <= LC.SUCCESSION_STOP:
                    return ModelValue(QColor(250, 230, 250))
            elif column >= LC.ASSIMILATES_START and column <= LC.ASSIMILATES_STOP:
                if column >= LC.ASSIMILATESLEAFD1 and column <= LC.ASSIMILATESLEAFP2:
                    return ModelValue(MyColors().leafGreen)
                elif column >= LC.ASSIMILATESROOTD1 and column <= LC.ASSIMILATESROOTP2:
                    return ModelValue(MyColors().rootBrown)
                elif column >= LC.ASSIMILATESHARVESTD1 and column <= LC.ASSIMILATESHARVESTP2:
                    return ModelValue(MyColors().harvestRed)
                else: return ModelValue(MyColors().assimilatesRest)
            elif column >= LC.FERTILISER_START and column <= LC.FERTILISER_STOP:
                if column >= LC.FERTILDAYONE and column <= LC.FERTILDAYONE_K:
                    return ModelValue(MyColors().natrium)
                elif column >= LC.FERTILDAYTWO and column <= LC.FERTILDAYTWO_K:
                    return ModelValue(MyColors().phosphor)
                elif column >= LC.FERTILDAYTHREE and column <= LC.FERTILDAYTHREE_K:
                    return ModelValue(MyColors().kalium)
            elif column >= LC.MANU_START and column <= LC.MANU_STOP:
                if column >= LC.MANUDAYONE and column <= LC.MANUDAYONE_AMOUNT:
                    return ModelValue(MyColors().natrium)
                if column >= LC.MANUDAYTWO and column <= LC.MANUDAYTWO_AMOUNT:
                    return ModelValue(MyColors().phosphor)
                if column >= LC.MANUDAYTHREE and column <= LC.MANUDAYTHREE_AMOUNT:
                    return ModelValue(MyColors().kalium)
            elif column >= LC.NPK_START and column <= LC.NPK_STOP:
                if column >= LC.NPK_START and column <= LC.NPK_START + 15:
                    return ModelValue(MyColors().natrium.darker(100))
                elif column > LC.NPK_START + 15 and column <= LC.NPK_START + 31:
                    return ModelValue(MyColors().natrium.darker(110))
                elif column > LC.NPK_START + 31 and column <= LC.NPK_START + 48:
                    return ModelValue(MyColors().natrium.darker(120))
        elif role == Qt.ForegroundRole :
            #defaultValue = QStrin.("%1").ar.(self.landuseObjects[0].getParaList()[column].getDefaultValue())
            #currentValue = qt_to_str( index.data(Qt.DisplayRole) )
            defaultValue = qt_to_str(self.landuseObjects[0].getParaList()[column].getDefaultValue())
            currentValue = qt_to_str(index.data(Qt.DisplayRole))
            if column == LC.PARA_SECONDCROPID:
                defaultValue = qt_to_str(index.row() + 1)
            if self.parent.actionShow_default.isChecked() and defaultValue == currentValue :
                return ModelValue(QColor(255, 0, 255, 255))
            else:
                return ModelValue()
        else:
            return ModelValue()

    def setIfChanged(self, dictLanduseData, column, value):
        value = ModelValue(value)
        if dictLanduseData[column][2] != value:
            dictLanduseData[column][2] = value
            self.dataChanged.emit(QModelIndex(), QModelIndex())
        return True

    def setData(self, index, value, role=Qt.EditRole):
        if index.isValid() and 0 <= index.row() < len(self.landuseObjects):
            landuse = self.landuseObjects[index.row()]
            dictLanduseData = landuse.getAllModelAttributes()
            column = index.column()
            if role == Qt.CheckStateRole:
                if column in LC.MANAGEMENT_FLAG_RANGE or column in LC.CHECK_BOX_PARAMETER:
                    return self.setIfChanged(dictLanduseData, column, value)
                elif column == LC.BURN_COLLECT:
                    return self.setIfChanged(dictLanduseData, column, value)
            elif role == Qt.EditRole:
                if column == LC.NAME:
                    landuse.name.setValue(ModelValue(value))
                    self.dataChanged.emit(QModelIndex(), QModelIndex())
                    return True
                elif column == LC.ESTIMATION_A or column == LC.ESTIMATION_B:
                    return self.setIfChanged(dictLanduseData, column, value)
                elif column >= LC.PARAMETERS_FIRST_START or column in LC.MANAGEMENT_PARA_RANGE:
                    return self.setIfChanged(dictLanduseData, column, value)
                elif column in LC.RUNSPEC_PARA_RANGE:
                    return self.setIfChanged(dictLanduseData, column, value)
            return True
        return False

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemIsEnabled
        column = index.column()
        if column == LC.LANDUSE_ID:
            return Qt.ItemIsEnabled
        elif column in (LC.BURN_COLLECTDAY, LC.BURN_RATIOCOLLECTED):
            burn_value = qt_to_str( index.model().index(index.row(), LC.BURN_COLLECT).data(Qt.CheckStateRole) )
            if qt_to_str(burn_value) == "2":
                return Qt.ItemIsEnabled | Qt.ItemIsEditable
            else:
                return Qt.ItemIsEnabled
        elif column == LC.BURN_COLLECT:
            return Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable
        elif column in LC.MANAGEMENT_FLAG_RANGE or column in LC.CHECK_BOX_PARAMETER:
            return Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable

        elif column in LC.MANAGEMENT_PARA_RANGE:
            if column == LC.PARA_CUTTREEDAY:
                if qt_to_bool(self.index(index.row(), LC.FLAGANNUAL).data(Qt.CheckStateRole)):
                    return Qt.ItemIsEnabled
                else:
                    return Qt.ItemIsEnabled | Qt.ItemIsEditable
            else:
                return  Qt.ItemIsEnabled | Qt.ItemIsEditable
        elif column == LC.ESTIMATION_DROPDOWN or column in LC.FERTIL_DROP_DOWN_INDEX or\
            column in LC.MANUR_DROP_DOWN_INDEX:
            return Qt.ItemIsEnabled | Qt.ItemIsEditable
        elif column in LC.FERTIL_NOT_EDITABLE_INDEX:
            return Qt.ItemIsEnabled
        elif column == LC.PARA_PLANTINGDENS:
            return Qt.ItemIsEnabled
        elif column in LC.FERTIL_DATE_TYPE_INDEX or column in LC.FERTIL_INTEGER_INDEX:
            return Qt.ItemIsEnabled | Qt.ItemIsEditable
        elif column >= LC.ESTIMATION_START and column <= LC.ESTIMATION_STOP:
            if column == LC.ESTIMATION_A:
                return Qt.ItemIsEnabled
            elif column == LC.ESTIMATION_B:
                return Qt.ItemIsEnabled
            else:
                dropDownIndex = qt_to_str( self.index(index.row(), LC.ESTIMATION_DROPDOWN).data(Qt.DisplayRole) )
                if  dropDownIndex == self.dropDownEstimationList[0]:
                    if column == LC.ESTIMATION_W:
                        return Qt.ItemIsEnabled | Qt.ItemIsEditable
                    else: return Qt.ItemIsEnabled
                elif  dropDownIndex == self.dropDownEstimationList[1]:
                    if column >= LC.ESTIMATION_DBH and column <= LC.ESTIMATION_SHOOTRATIO:
                        return Qt.ItemIsEnabled | Qt.ItemIsEditable
                    else: return Qt.ItemIsEnabled
                elif  dropDownIndex == self.dropDownEstimationList[2]:
                    if column >= LC.ESTIMATION_EXPON_K and column <= LC.ESTIMATION_STAND_AGE:
                        return Qt.ItemIsEnabled | Qt.ItemIsEditable
                    else: return Qt.ItemIsEnabled
                elif  dropDownIndex == self.dropDownEstimationList[3]:
                    if column >= LC.ESTIMATION_MAXBIO and column <= LC.ESTIMATION_D:
                        return Qt.ItemIsEnabled | Qt.ItemIsEditable
                    else: return Qt.ItemIsEnabled
                else: return Qt.ItemIsEnabled
        elif column == LC.PARA_THOUSANDSEED:
            if qt_to_bool(self.index(index.row(), LC.FLAGEXISTINGVEGETATION).data(Qt.CheckStateRole)):
                return Qt.ItemIsEnabled
            else:
                return Qt.ItemIsEditable | Qt.ItemIsEnabled
        elif column >= LC.SUCCESSION_START and column <= LC.SUCCESSION_STOP:
            return Qt.ItemIsEditable | Qt.ItemIsEnabled

        elif column >= LC.RUNSPEC_STRESS_START and column <= LC.RUNSPEC_STRESS_STOP:
            return Qt.ItemIsEditable | Qt.ItemIsEnabled

        else:
            return Qt.ItemFlags(QAbstractTableModel.flags(self, index) | Qt.ItemIsEditable | Qt.ItemIsEnabled)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.TextAlignmentRole:
            if orientation == Qt.Horizontal:
                return ModelValue(int(Qt.AlignHCenter))
            return ModelValue(int(Qt.AlignHCenter))
        if len(self.landuseObjects) > 0:
            if orientation == Qt.Vertical:
                if role == Qt.DisplayRole:
                    if role == Qt.DisplayRole:
                        return ModelValue(self.landuseObjects[section].getName())
                elif role == Qt.ToolTipRole:
                    return ModelValue(u"Map ID: " + str(self.landuseObjects[section].getId()))
                else:
                    return ModelValue()
            if orientation == Qt.Horizontal:
                if role != Qt.DisplayRole:
                    if role == Qt.ToolTipRole:
                        currentModelAttribute = self.landuseObjects[0].getParaList()[section]
                        toolTip = currentModelAttribute.getToolTip()
                        min = currentModelAttribute.getEditorRange()[0]
                        max = currentModelAttribute.getEditorRange()[1]
                        if section == LC.PARA_SECONDCROPID:
                            min = 1
                            max = len(self.landuseObjects)
                        elif section == LC.INTERCROPPEDSPEC:
                            max = len(self.landuseObjects)
                        if currentModelAttribute.getEditorStepSize() == 1:
                            digits = currentModelAttribute.getEditorDigits()
                            _range = "Range: (" + str(round(min, digits)) + "," + str(round(max, digits)) + ")"
                        else:
                            _range = "Range: (" + str(min) + "," + str(max) + ")"
                        dimension = "Dimension: " + currentModelAttribute.getEditorSuffix()
                        default = "Default: " + str(currentModelAttribute.getDefaultValue())

                        return ModelValue(toolTip + "\n" + dimension + "\n" + _range + "\n" + default)
                    else: return ModelValue()
                else:
                    dimension = self.landuseObjects[0].getAllModelAttributes()[section][6][4]
                    header = self.landuseObjects[0].getAllModelAttributes()[section][4]
                    return ModelValue(header + "\n" + dimension)
        return ModelValue(int(section + 1))

    def updateRows(self, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), self.rowCount(), self.rowCount())
        self.endInsertRows()

    def insertRows(self, position, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), position, position + rows - 1)
        id = 0
        for landuse in self.landuseObjects:
            if landuse.getId() > id:
                id = landuse.getId()
        for row in range(rows):
            emptyParaDict = {}
            self.landuseObjects.insert(position + row, LanduseData(id + 1, "New Land cover", emptyParaDict))
        self.endInsertRows()
        self.setDirty()
        return True

    def removeRows(self, position, rows=1, index=QModelIndex()):
        if (position + 1) == self.rowCount():
            self.beginRemoveRows(QModelIndex(), position, position + rows - 1)
            del self.landuseObjects[position]
            self.mapTab.updateMap(self.getLegends(), "landuse", True)
            self.endRemoveRows()
            self.setDirty()
            return True
        else:
            return False

    def getLegends(self):
        d = {}
        row_count = self.rowCount()
#        print('row count in landusemodel:', row_count)
        for row in range(row_count):
            id = qt_to_str(self.index(row, LC.LANDUSE_ID).data(Qt.DisplayRole))
            name = qt_to_str(self.index(row, LC.NAME).data(Qt.DisplayRole))
            d[id] = name
        return d

    def getSortedLegendsAsList(self):
        a_dict = self.getLegends()
        a_list = []

        for i in range(len(a_dict)):
            try:
                item = a_dict[f"{i + 1}"]
                a_list.append(item)
            except(IndexError) as why:
                DebugAndLog().writeLog(f"getSortedLegendsAsList  Landuse Model {why} {a_dict}")

        return a_list
        print("a_list is: " + str(a_list))

class LanduseDelegate(QItemDelegate):

    editorCreated = pyqtSignal(QModelIndex, name="editorCreated")
    resize = pyqtSignal(name = "resize")
    landuseDataChanged = pyqtSignal(QModelIndex, name='landuseDataChanged')
    estimationIndexChanged = pyqtSignal(QModelIndex, int, name='estimationIndexChanged')
    estimationValueChanged = pyqtSignal(QModelIndex, name='estimationValueChanged')

    def __init__(self, parent=None):
        super(LanduseDelegate, self).__init__(parent)
        self.validator = QRegExpValidator(QRegExp("([A-Za-z0-9 _-])+"), self)

    def commitAndCloseEditor(self):
        editor = self.sender()
        if isinstance(editor, (QTextEdit, QLineEdit)):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor)

    def createEditor(self, parent, option, index):
        column = index.column()
        landuse = index.model().getLanduseObject()[index.row()]
        self.editorCreated.emit(index)
        if column == LC.NAME:
            editor = QLineEdit(parent)
            editor.setValidator(self.validator)
            editor.returnPressed.connect(self.commitAndCloseEditor)
            return editor
        elif column == LC.ESTIMATION_DROPDOWN:
            combobox = QComboBox(parent)
            combobox.addItems(index.model().dropDownEstimationList)
            combobox.setEditable(False)
            return combobox
        elif column == LC.DEFAULT_DROPDOWN:
            testItems = "Select ...", "TestDummy_1", "TestDummy_2", "TestDummy_3"
            combobox = QComboBox(parent)
            combobox.addItems(testItems)
            combobox.setEditable(False)
            return combobox
        elif column in LC.DATE_TYPS:
            dateEdit = QDateEdit(parent)
            dateEdit.setCalendarPopup(True)
            dateEdit.setDateRange(QDate(1999, 1, 1), QDate(1999, 12, 31))
            calendarWidget = QCalendarWidget()
            calendarWidget.setHorizontalHeaderFormat(QCalendarWidget.NoHorizontalHeader)
            calendarWidget.setSelectionMode(QCalendarWidget.SingleSelection)
            calendarWidget.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
            calendarWidget.setGridVisible(True)
            dateEdit.setCalendarWidget(calendarWidget)
            return dateEdit
        elif column >= LC.PARA_PLANTINGDAYONE \
                        or column in LC.MANAGEMENT_PARA_RANGE \
                        or column in LC.RUNSPEC_PARA_RANGE:
            editorPara = landuse.getAllModelAttributes()[column][6]
            if editorPara[0] == 0:
                sb = QSpinBox(parent)
                step = qt_to_int(editorPara[3])
                sb.setSingleStep(step)
            else:
                sb = QDoubleSpinBox(parent)
                step = qt_to_float(editorPara[3])
                sb.setSingleStep(step)
                sb.setDecimals(editorPara[2])
            if column == LC.PARA_SECONDCROPID:
                max = len(index.model().getLanduseObject())
                sb.setRange(1, max)
            elif column == LC.INTERCROPPEDSPEC:
                max = len(index.model().getLanduseObject())
                sb.setRange(1, max)
            else:
                sb.setRange(editorPara[1][0], editorPara[1][1])
            sb.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            assimilatiesDict = index.model().getAssimilatesTab().getDependencyDict()
            if column in assimilatiesDict.keys():
                greater_less = assimilatiesDict[column][0]
                compared_column = assimilatiesDict[column][1]
                if isinstance(sb, QSpinBox):
                    value = qt_to_int(landuse.getAllModelAttributes()[compared_column][2])
                    if greater_less == "gt":
                        sb.setMinimum(value + step)
                    else:
                        sb.setMaximum(value - step)
                else:
                    value = qt_to_float(landuse.getAllModelAttributes()[compared_column][2])
                    if greater_less == "gt":
                        sb.setMinimum(value + step)
                    else:
                        sb.setMaximum(value - step)
            return sb
        return QItemDelegate.createEditor(self, parent, option, index)

    def sizeHint(self, option, index):
        if index.isValid():
            size = None
            fm = option.fontMetrics
            column = index.column()
            landuse = index.model().getLanduseObject()[index.row()]
            editorPara = landuse.getAllModelAttributes()[column][6]
            higstNumber = editorPara[1][1]
            size1 = QSize(fm.width(qt_to_str(higstNumber)) + 45, fm.height())
            value = qt_to_str(index.model().data(index, Qt.DisplayRole))
            size2 = QSize(fm.width(value) + 45, fm.height())
            if size1.width() > size2.width():
                size = size1
            else:
                size = size2
            return size
        else:
            return QItemDelegate.sizeHint(self, option, index)

    def setEditorData(self, editor, index):
        column = index.column()
        text = qt_to_str(index.model().data(index, Qt.DisplayRole))
        if column == LC.NAME:
            editor.setText(text)
        elif column == LC.ESTIMATION_DROPDOWN:
            i = editor.findText(text)
            if i == -1:
                i = 0
            editor.setCurrentIndex(i)

        elif column in LC.DATE_TYPS:
            if not qt_to_str(text).startswith("1999"):
                text = f"1999-{text}"
            date = QDate().fromString(text, Qt.ISODate)
            if date.isValid():
                editor.calendarWidget().setSelectedDate(date)
            else:
                editor.setDate(QDate(1999, 1, 1))

        elif column >= LC.PARA_PLANTINGDAYONE \
                        or column in LC.RUNSPEC_PARA_RANGE:
            value = qt_to_float(text)
            editor.setValue(value)
        else:
            QItemDelegate.setEditorData(self, editor, index)

    def setModelData(self, editor, model, index):
        model.setDirty()
        column = index.column()
        landuse = index.model().getLanduseObject()[index.row()]
        #dictLanduseData = landuse.getAllModelAttributes()

        if column == LC.NAME:
            model.setData(index, ModelValue(editor.text()))
            self.landuseDataChanged.emit(index)

        elif column == LC.PARA_SECONDCROPID:
            p2_date = qt_to_str( index.model().index(index.row(), LC.PARA_PLANTINGDAYTWO).data(Qt.DisplayRole) )

            if ((p2_date == '0') and
                (qt_to_int(editor.value()) != (index.row() + 1))):
                show_error('Please set planting date for the second crop first!',
                           QMessageBox.Critical)
            else:
                model.setData(index, ModelValue(editor.value()))

        elif column == LC.CANOPYCROWNRADIUSMAX:
            try:
                flagged = qt_to_bool(index.model().index(index.row(), LC.FLAGEXISTINGVEGETATION))#.data(Qt.CheckStateRole))

                model.setData(index, ModelValue(editor.value()))
                if flagged:
                    canopy_crown_radius_max_attribut = landuse.getParaList()[LC.CANOPYCROWNRADIUSMAX]
                    canopy_crown_radius_curr_attribut = landuse.getParaList()[LC.CROWNRADIUSCURRENT]
                    _min = float(canopy_crown_radius_curr_attribut.getValue())#.toFloat()[0]
                    curr_max_val = float(canopy_crown_radius_max_attribut.getValue())#.toFloat()[0]
                    if curr_max_val < _min:
                        show_error('Maximum crown radius set below current crown radius!', QMessageBox.Critical)
            except Exception as msg:
                my_msg = 'Something went wrong while trying to set the crown_radius_current min and max vals:'
                print(my_msg, msg)
        elif column == LC.CROWNRADIUSCURRENT:
            try:
                flagged = qt_to_bool(index.model().index(index.row(), LC.FLAGEXISTINGVEGETATION))#.data(Qt.CheckStateRole))

                model.setData(index, ModelValue(editor.value()))                
                if flagged:
                    canopy_crown_radius_max_attribut = landuse.getParaList()[LC.CANOPYCROWNRADIUSMAX]
                    canopy_crown_radius_curr_attribut = landuse.getParaList()[LC.CROWNRADIUSCURRENT]
                    curr_max_val = float(canopy_crown_radius_max_attribut.getValue())#.toFloat()[0]
                    curr_val = float(canopy_crown_radius_curr_attribut.getValue())#.toFloat()[0]
                    if curr_val > curr_max_val:
                        show_error('Crown radius set above maximum crown radius!', QMessageBox.Critical)
            except Exception as msg:
                my_msg = 'Something went wrong while trying to set the crown_radius_current min and max vals:', msg
                print(my_msg)
        elif column == LC.ESTIMATION_DROPDOWN:
            text = editor.currentIndex()
            model.setData(index, ModelValue(text))
            self.estimationIndexChanged.emit(index, editor.currentIndex())
        elif column == LC.DEFAULT_DROPDOWN:
            text = editor.currentIndex()
            model.setData(index, ModelValue(text))
        elif column >= LC.ESTIMATION_START and column <= LC.ESTIMATION_STOP:
            model.setData(index, ModelValue(editor.value()))
            self.estimationValueChanged.emit(index)
        elif column in LC.RUNSPEC_PARA_RANGE:
            model.setData(index, ModelValue(editor.value()))
        elif column in LC.DATE_TYPS:
            model.setData(index, ModelValue(editor.date().toString("MM-dd")))
        elif column > LC.LANDUSE_ID:
            model.setData(index, ModelValue(editor.value()))
#        elif (column >= LC.ASSIMILATESROOTD1) and (column <= LC.ASSIMILATESSLAD2):
#            print('1')
#            if LC.ASSIMILATESROOTD1:
#                print('2')
#                if landuse.getParaList()[LC.ASSIMILATESROOTD1] >= landuse.getParaList()[LC.ASSIMILATESROOTD2]:
#                    print('3')
#                    str_1 = qt_to_str( dictLanduseData[LC.ASSIMILATESROOTD1][2] )
#                    str_2 = qt_to_str( dictLanduseData[LC.ASSIMILATESROOTD2][2] )
#                    err_str = 'Cannot set %s >= %s!' % (str_1, str_2)
#                    show_error(err_str, QMessageBox.Critical)
#                    print('4')
#                else:
#                    print('5')
#                    QItemDelegate.setModelData(self, editor, model, index)
#                    print('6')
#            elif LC.ASSIMILATESROOTD2:
#                pass
#            elif LC.ASSIMILATESLEAFD1:
#                pass
#            elif LC.ASSIMILATESLEAFD2:
#                pass
#            elif LC.ASSIMILATESHARVESTD1:
#                pass
#            elif LC.ASSIMILATESHARVESTD2:
#                pass
#            elif LC.ASSIMILATESAMDD1:
#                pass
#            elif LC.ASSIMILATESAMDD2:
#                pass
#            elif LC.ASSIMILATESSLAD1:
#                pass
#            elif LC.ASSIMILATESSLAD2:
#                pass
#        elif (column >= LC.NPKNITROGENLEAF_D1) and (column <= LC.NPKPOTASSIUMFRUIT_D2):
#            if LC.NPKNITROGENLEAF_D1:
#                pass
#            elif LC.NPKNITROGENLEAF_D2:
#                pass
#            elif LC.NPKNITROGENROOT_D1:
#                pass
#            elif LC.NPKNITROGENROOT_D2:
#                pass
#            elif LC.NPKNITROGENSTEM_D1:
#                pass
#            elif LC.NPKNITROGENSTEM_D2:
#                pass
#            elif LC.NPKNITROGENFRUIT_D1:
#                pass
#            elif LC.NPKNITROGENFRUIT_D2:
#                pass
#            elif LC.NPKPHOSPHORUSLEAF_D1:
#                pass
#            elif LC.NPKPHOSPHORUSLEAF_D2:
#                pass
#
#            elif LC.NPKPHOSPHORUSROOT_D1:
#                pass
#            elif LC.NPKPHOSPHORUSROOT_D2:
#                pass
#            elif LC.NPKPHOSPHORUSSTEM_D1:
#                pass
#            elif LC.NPKPHOSPHORUSSTEM_D2:
#                pass
#            elif LC.NPKPHOSPHORUSFRUIT_D1:
#                pass
#            elif LC.NPKPHOSPHORUSFRUIT_D2:
#                pass
#            elif LC.NPKPOTASSIUMLEAF_D1:
#                pass
#            elif LC.NPKPOTASSIUMLEAF_D2:
#                pass
#            elif LC.NPKPOTASSIUMROOT_D1:
#                pass
#            elif LC.NPKPOTASSIUMROOT_D2:
#                pass
#
#            elif LC.NPKPOTASSIUMSTEM_D1:
#                pass
#            elif LC.NPKPOTASSIUMSTEM_D2:
#                pass
#            elif LC.NPKPOTASSIUMFRUIT_D1:
#                pass
#            elif LC.NPKPOTASSIUMFRUIT_D2:
#                pass
        else:
            QItemDelegate.setModelData(self, editor, model, index)

        self.resize.emit()
        return


def show_error(msg, icon, details=''):
    '''
    Show an error message box
    '''
    widget = QWidget()
    err_box = QMessageBox(widget)
    err_box.setIcon(icon)
    err_box.setText(msg)
    err_box.setWindowTitle('Error')
    err_box.setDetailedText('The details are as follow:\n' + details)
    err_box.setStandardButtons(QMessageBox.Ok)
    err_box.exec_()
    return
