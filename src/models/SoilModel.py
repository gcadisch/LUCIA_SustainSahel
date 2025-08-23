from __future__ import unicode_literals

from PyQt5.QtCore import (QAbstractTableModel, QIODevice, \
                          QTextStream, QFile, \
                          QModelIndex, QSize, QRegExp, pyqtSignal)
from PyQt5.QtWidgets import (QItemDelegate,QTextEdit, QLineEdit, QDoubleSpinBox, QSpinBox)
from PyQt5.QtGui import QColor, QRegExpValidator
from PyQt5.Qt import Qt
from src.core.utils import qt_to_str, qt_to_int, qt_to_float, ModelValue
from src.data.SoilData import SoilData
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog


#Include the const variables from Landuse to select the
#variable with LC.CONST_NAME
# LC means Soil Const
import src.globals.soil as SC
import sys

CODEC = "UTF-8"

class SoilModel(QAbstractTableModel):

    calculatePedroTransferValues = pyqtSignal(int, name='calculatePedroTransferValues')
    
    def __init__(self, mainWindow, mapTab=""):
        super(SoilModel, self).__init__()

        self.parent = mainWindow
        self.mapTab = mapTab

        self.dirty = True
        self.soilObjects = []

    def save(self):
        DebugAndLog().writeLog("Funktion: SoilModel.save()")
        successfullSaved = True
        objectName = "soilObject"
        tabName = "soil"
        listElementStrings = []
        #this function removes all entries in the xml-file
        # belonging to this tab
        Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())

        for soil in self.soilObjects:
            a_list = soil.getParaList()
            # saveString contains only the soilObject- XMLElements
            saveString = ''
            saveString += "<" + objectName + " "
            for i in a_list:
                type = i.type()
                if type == "s":
                    saveString += " " + i.getIdentifier() + "=\"" + qt_to_str(i.getValue())  + "\""
                elif type == "b":
                    saveString += " " +  i.getIdentifier() + "=\"" + qt_to_str(qt_to_int(i.getValue())) + "\""
                elif type == "i":
                    saveString += " " + i.getIdentifier() + "=\"" + qt_to_str(qt_to_float(i.getValue())) + "\""
            saveString += " />\n" #close objects
            listElementStrings.append(saveString)
        successfullSaved = Settings.saveTabData(tabName, self.parent.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved

    def loadFile(self, listSavedValues, row):
        ''' this is called if a default file should be loaded '''
        ## @param fileName
        ## @return: None
        soilParameters = self.soilObjects[row].getParaList()
        savedValues = listSavedValues[0]
        for item in soilParameters:
            try:
                item.setValue(savedValues[str(item.getIdentifier())])
            except KeyError: pass
        self.dirty = True
        self.dataChanged.emit(self.index(row,0),self.index(row,len(soilParameters)))


    def saveFile(self, fileName, row):
        error = None
        fh = None
        try:
            fh = QFile(fileName)
            if not fh.open(QIODevice.WriteOnly):
                raise IOError(fh.errorString())
            stream = QTextStream(fh)
            stream.setCodec(CODEC)
            stream << ("<?xml version=\"1.0\" encoding=\"%s\"?>\n"
                       "<!DOCTYPE SOIL_DEFAULT>\n"
                       "<SOIL_DEFAULT VERSION=\"1.0\">\n" % CODEC)

            soil = self.soilObjects[row]
            stream << "<soilObject"
            a_list = soil.getParaList()
            for i in a_list:
                type = i.type()
                identifier = i.getIdentifier()
                if identifier == "id" or identifier == "name":
                    continue
                elif type == "s":
                    stream << " " << identifier << "=\"" << qt_to_str(i.getValue())  << "\""
                elif type == "b":
                    stream << " " <<  i.getIdentifier() << "=\"" << qt_to_str(qt_to_int(i.getValue())) << "\""
                elif type == "i":
                    stream << " " << i.getIdentifier() << "=\"" << qt_to_str(qt_to_float(i.getValue())) << "\""
            stream << " />\n" #close objects
            stream << "</SOIL_DEFAULT>"
        except (IOError, OSError, ValueError) as e:
            error = "Failed to load: %s" % (e)
        finally:
            if fh is not None:
                fh.close()

    def updateRows(self, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), self.rowCount(),self.rowCount())
        self.endInsertRows()

    def rowCount(self, index=QModelIndex()):
        return len(self.soilObjects)

    def columnCount(self, index=QModelIndex()):
        return SC.WHOLE_COUNT

    def getSoilObject(self):
        return self.soilObjects

    def getObjectList(self):
        return self.soilObjects

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.soilObjects)):
            return ModelValue()
        soil = self.soilObjects[index.row()]
        column = index.column()
        if role == Qt.DisplayRole:
            if column == SC.NAME:
                return ModelValue(soil.name.getValue())
            elif column == SC.ID:
                return ModelValue(soil.id.getValue())
##############################
            else:
                return ModelValue(soil.getAllModelAttributes()[column][2])
##############################################################
        elif role == Qt.BackgroundRole:
            if column >= SC.PEDOTRANSFER_START and column <= SC.PEDOTRANSFER_STOP:
                return ModelValue(QColor(250, 230, 250))
##############################################################
#            return ModelValue(QColor(250, 230, 250))
        else:
            return ModelValue()

    def setData(self, index, value, role=Qt.EditRole):
        if index.isValid() and 0 <= index.row() < len(self.soilObjects):
            soil = self.soilObjects[index.row()]
            column = index.column()
            if role == Qt.EditRole:

                if column == SC.NAME:
                    soil.name.setValue(ModelValue(value))
                elif column == SC.ID:
                    soil.id.setValue(ModelValue(value))
                else:
                    soil.getAllModelAttributes()[column][2] = ModelValue(value)
                self.dirty = True

                if column in range(SC.PARA_START, SC.PEDOTRANSFER_STOP + 1 ):
                    self.calculatePedroTransferValues.emit(index.row())

            self.dataChanged.emit(QModelIndex(), QModelIndex())
            return True
        return False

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
                return ModelValue(int(Qt.AlignLeft | Qt.AlignVCenter))
            return ModelValue(int(Qt.AlignRight | Qt.AlignVCenter))
        if len(self.soilObjects) > 0:
            if orientation == Qt.Vertical:
                if role != Qt.DisplayRole:
                    return ModelValue()
                else:
                    return ModelValue(self.soilObjects[section].getName())
            if orientation == Qt.Horizontal:
                dictAllAttributes = self.soilObjects[0].getAllModelAttributes()[section]
                if role != Qt.DisplayRole:
                    if role == Qt.ToolTipRole:
                        toolTip = dictAllAttributes[5]
                        min = dictAllAttributes[6][1][0]
                        max = dictAllAttributes[6][1][1]
                        if dictAllAttributes[6][0] == 1:
                            digits = dictAllAttributes[6][2]
                            range = "Range: (" + str(round(min, digits)) + "," + str(round(max, digits)) + ")"
                        else:
                            range = "Range: (" + str(min) + "," + str(max) + ")"
                        dimension = "dimension: " + dictAllAttributes[6][4]
                        return ModelValue(toolTip + "\n" + dimension + "\n" + range)
                    else: return ModelValue()
                else:
                    dimension = dictAllAttributes[6][4]
                    header = dictAllAttributes[4]
                    return ModelValue(header + "\n" + dimension)
        return ModelValue(int(section + 1))

    def insertRows(self, position, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), position, position + rows - 1)
        id = 0
        for soil in self.soilObjects:
            if soil.getId() > id:
                id = soil.getId()

        for row in range(rows):
            emptyParaDict = {}
            self.soilObjects.insert(position + row, SoilData(id + 1, "New Soil", emptyParaDict))
        self.endInsertRows()
        self.dirty = True
        return True

    def removeRows(self, position, rows=1, index=QModelIndex()):
        if (position + 1) == self.rowCount():
            self.beginRemoveRows(QModelIndex(), position, position + rows - 1)
#             self.soilObjects = self.soilObjects[:position] + self.soilObjects[position + rows:]
            del self.soilObjects[position]
            self.mapTab.updateMap(self.getLegends(), "soil", True)
            self.endRemoveRows()
            self.dirty = True
            return True
        else:
            return False

    def getLegends(self):
        d = {}
        for row in range(self.rowCount()):
            id = qt_to_str(self.index(row, SC.ID).data(Qt.DisplayRole))
            name = qt_to_str(self.index(row, SC.NAME).data(Qt.DisplayRole))
            d[id] = name
        return d

    def getSortedLegendsAsList(self):
        a_dict = self.getLegends()
        a_list = []

        for i in range(len(a_dict)):
            try:
                item = a_dict[str(i+1)]
                a_list.append(item)
            except(IndexError) as why:
                DebugAndLog().writeLog("getSortedLegendsAsList  Soil Model {0} {1}".format(str(why), str(a_dict)))

        return  a_list

class SoilDelegate(QItemDelegate):
    editorCreated = pyqtSignal(QModelIndex, name="editorCreated")
    soilDataChanged = pyqtSignal(QModelIndex, name="soilDataChanged")
    resize = pyqtSignal(name = "resize")
    
    def __init__(self, parent=None):
        super(SoilDelegate, self).__init__(parent)
        self.validator = QRegExpValidator(QRegExp("([A-Za-z0-9 _-])+"), self)

    def createEditor(self, parent, option, index):
        column = index.column()
        soil = index.model().getSoilObject()[index.row()]
        self.editorCreated.emit(index)
        if column == SC.NAME:
            editor = QLineEdit(parent)
            editor.returnPressed.connect(self.commitAndCloseEditor)
            return editor
        elif column > SC.ID:
            editorPara = soil.getAllModelAttributes()[column][6]
            if editorPara[0] == 0:
                sb = QSpinBox(parent)
                sb.setSingleStep(qt_to_int(editorPara[3]))
            else:
                sb = QDoubleSpinBox(parent)
                sb.setSingleStep(qt_to_float(editorPara[3]))
                sb.setDecimals(editorPara[2])
            sb.setRange(editorPara[1][0], editorPara[1][1])
#            import pdb
#            pdb.set_trace()
            sb.setCorrectionMode(1)
#            sb.setSuffix(editorPara[4])
            sb.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            return sb
        return QItemDelegate.createEditor(self, parent, option, index)

    def commitAndCloseEditor(self):
        editor = self.sender()
        if isinstance(editor, (QTextEdit, QLineEdit)):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor)

    def setEditorData(self, editor, index):
        column = index.column()
        text = qt_to_str(index.model().data(index, Qt.DisplayRole))
        if column == SC.NAME:
            editor.setText(text)
            editor.setValidator(self.validator)
        elif column > SC.ID:
            value = qt_to_float(text)
            editor.setValue(value)
        else:
            QItemDelegate.setEditorData(self, editor, index)

    def sizeHint(self, option, index):
        if index.isValid():
            fm = option.fontMetrics
            column = index.column()
            landuse = index.model().getSoilObject()[index.row()]
            editorPara = landuse.getAllModelAttributes()[column][6]
            higstNumber = editorPara[1][1]
            size1 = QSize(fm.width(qt_to_str(higstNumber))+ 45, fm.height())
            value = qt_to_str(index.model().data(index, Qt.DisplayRole))
            size2 = QSize(fm.width(value)+ 45, fm.height())
            if size1.width() > size2.width():
                return size1
            else:
                return size2
        else:
            return QItemDelegate.sizeHint(self, option, index)

    def setModelData(self, editor, model, index):
        column = index.column()
        if column == SC.NAME:
            model.setData(index, ModelValue(editor.text()))
            self.soilDataChanged.emit(index)
        if column > SC.ID:
            model.setData(index, ModelValue(editor.value()))
            self.soilDataChanged.emit(index)
        else:
            QItemDelegate.setModelData(self, editor, model, index)
        self.resize.emit()
