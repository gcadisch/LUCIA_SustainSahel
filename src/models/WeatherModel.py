# -*- coding: utf-8 -*-
'''
Created on 29.04.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtCore import (QAbstractTableModel, QModelIndex, QSize, pyqtSignal)
from PyQt5.QtWidgets import QItemDelegate, QDoubleSpinBox, QLineEdit
from PyQt5.QtGui import QPixmap, QColor
from PyQt5.Qt import Qt
from src.core.utils import qt_to_float, ModelValue

WEATHERTABLE_HEADER = (u"Air\ntemp\n[°C]", "ET0\n[mm]","Rain\n[mm]" ,u"Soil\ntemp\n[°C]", u"Solar\nrad\n[W.m\u207B\u00B2]")
WEATHERTABLE_TOOLTIP = ("Air temperature", "Reference evapotranspiration ","Rainfall",  "Soil temperature", "Global radiation (not PAR!)")
AIR_TMP, ETO, RAIN, SOIL_TMP, SOLAR_RAD = list(range(5))

class WeatherModel(QAbstractTableModel):
    '''
    classdocs
    '''


    def __init__(self, weatherTab, seaLevel, dataSet):
        super(WeatherModel, self).__init__()
        '''
        Constructor
        '''
        self.seaLevel = seaLevel
        self.dataSet = dataSet
        self.weatherTab = weatherTab
        self.setDirtyFalse()
        self.columnDisabledList = [False, False, False, False, False]

        self.disableColumn(SOIL_TMP, self.weatherTab.checkBox.isChecked())


    def disableColumn(self, index, value):
        if index < len(self.columnDisabledList):
            self.columnDisabledList[index] = value


    def getDataList(self, index):
        return self.dataSet[index]

    def getDataSet(self):
        return self.dataSet

    def getSeaLevel(self):
        return self.seaLevel

    def setSeaLevel(self, newSeaLevel):
        self.seaLevel = newSeaLevel

    def rowCount(self,index=QModelIndex()):
        return len(self.dataSet[RAIN])

    def columnCount(self,index=QModelIndex()):
        return 5

    def updateRows(self, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), self.rowCount(),self.rowCount())
        self.endInsertRows()

    def insertRows(self, position, rows=1, index=QModelIndex()):
        self.beginInsertRows(QModelIndex(), position, position + rows - 1)
        li = [0*i for i in range(rows)]
        for l in self.dataSet:
            l.extend(li)

        self.endInsertRows()
        self.dirty = True
        return True

    def removeRows(self, position, rows=1, index=QModelIndex()):
        indexFirst = position - rows
        indexLast = position - 1
        self.beginRemoveRows(QModelIndex(), indexFirst, indexLast)
        for l in self.dataSet:
            del l[indexFirst : indexLast + 1]
        self.endRemoveRows()
        self.dirty = True
        return True

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.dataSet[0])):
            return ModelValue()
############################################################
        column = index.column()
        row = index.row()
        if role == Qt.DisplayRole:
            return ModelValue(self.dataSet[column][row])
##############################################################
        elif role == Qt.ForegroundRole:
            if self.columnDisabledList[column]:
                return ModelValue(QColor(Qt.lightGray))

        elif role == Qt.BackgroundRole:
            c = QColor(189,198, 222, 70) #BDC6DE
            if column == RAIN:
                return ModelValue(self.checkRange(self.dataSet[column][row], column))
            elif column == ETO:
                return ModelValue(self.checkRange(self.dataSet[column][row], column))
            elif column == AIR_TMP:
                return ModelValue(self.checkRange(self.dataSet[column][row], column))
            elif column == SOLAR_RAD:
                return ModelValue(self.checkRange(self.dataSet[column][row], column))
            elif column == SOIL_TMP:
                return ModelValue(self.checkRange(self.dataSet[column][row], column))
############################################################
        else:
            return ModelValue()

    def checkRange(self, _value, column):
        value = qt_to_float(ModelValue(_value))
        if column == RAIN:
            if value > 300 or value < 0:
                return QColor(Qt.red)
        elif column == AIR_TMP:
            if value > 60  or value <  -10:
                return QColor(Qt.red)
        elif column == SOIL_TMP:
            if self.columnDisabledList[column]:
                #return self.dataSet[column][row] #TODO obviously wrong, because no var 'row' exists
                return QColor(Qt.darkGray)
            elif value > 60 or value <  -10:
                return QColor(Qt.red)
        elif column == SOLAR_RAD:
            if value > 5000 or value <  0:
                return QColor(Qt.red)
        elif column == ETO:
            if value > 20 or value <  0:
                return QColor(Qt.red)

    def setData(self, index, value, role=Qt.EditRole):
        if index.isValid() and 0 <= index.row() < len(self.dataSet[0]):
#############################################################
            column = index.column()
            row = index.row()
            if role == Qt.EditRole:
                self.dataSet[column][row] = value
            self.dirty = True
#            self.emi_(SIGNAL("dataChanged(QModelIndex, QModelIndex)"), index, index)
            self.dataChanged.emit(QModelIndex(), QModelIndex())
            return True
        else:
            return False

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemIsEnabled
        if index.isValid():
            if self.columnDisabledList[index.column()]:
                return Qt.ItemIsEnabled
            else:
                return Qt.ItemIsEnabled |  Qt.ItemIsEditable | Qt.ItemIsSelectable
        else:
            return Qt.ItemFlags(QAbstractTableModel.flags(self, index)| Qt.ItemIsEditable | Qt.ItemIsEnabled)
#########################################
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.TextAlignmentRole:
            if orientation == Qt.Horizontal:
                return ModelValue(int(Qt.AlignHCenter))
            return ModelValue(int(Qt.AlignHCenter))
        if role != Qt.DisplayRole:
            if role == Qt.ToolTipRole:
                if orientation == Qt.Horizontal:
                    return ModelValue(WEATHERTABLE_TOOLTIP[section])
                else:
                    return ModelValue("")
            else: return ModelValue()
        if orientation == Qt.Horizontal:
            return ModelValue(WEATHERTABLE_HEADER[section])

        return ModelValue(int(section + 1))

    def isDirty(self):
        return self.dirty

    def setDirtyFalse(self):
        self.dirty = False


class WeatherDelegate(QItemDelegate):

    dataChanged = pyqtSignal(QModelIndex, name="dataChanged")

    def __init__(self, parent = None):
        super(WeatherDelegate, self).__init__(parent)
        
#        self.pixmap = QPixmap("./pictures/save.png")
#    def paint(self, painter, option, index ):
#
#        if index.column() == RAIN:
#            painter.drawPixmap (20, 1, self.pixmap )
#        else:
#            return QItemDelegate.paint(self, painter, option, index)


    def createEditor(self, parent, option, index):
        column = index.column()
        if column == RAIN:
            sb = QDoubleSpinBox(parent)
            sb.setRange(0.0, 300.0)
            sb.setAlignment(Qt.AlignHCenter)
            return sb
        elif column in (AIR_TMP, SOIL_TMP):
            sb = QDoubleSpinBox(parent)
            sb.setRange(-10.0, 60.0)
            sb.setAlignment(Qt.AlignHCenter)
            return sb
        elif column == SOLAR_RAD:
            sb = QDoubleSpinBox(parent)
            sb.setRange(0.0, 5000.0)
            sb.setAlignment(Qt.AlignHCenter)
            return sb
        elif column == ETO:
            sb = QDoubleSpinBox(parent)
            sb.setRange(0.0, 20.0)
            sb.setAlignment(Qt.AlignHCenter)
            return sb
        return QItemDelegate.createEditor(self, parent, option,index)

    def commitAndCloseEditor(self):
        editor = self.sender()
        if isinstance(editor, (QLineEdit)):
            self.commitData.emit(editor)
            self.closeEditor.emit(editor)

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        column = index.column()
        if column >= 0:
            return QSize(fm.width("12345"), fm.height())
        return QItemDelegate.sizeHint(self, option, index)

    def setEditorData(self, editor, index):
        if index.column() >= 0:
            value = qt_to_float(index.model().data(index, Qt.DisplayRole))
            editor.setValue(value)
        else:
            QItemDelegate.setEditorData(self, editor, index)

    def setModelData(self, editor, model, index):
        column = index.column()
        if column >=  0:
            model.setData(index, editor.value())
            self.dataChanged.emit(index)
        else:
            QItemDelegate.setModelData(self, editor, model, index)