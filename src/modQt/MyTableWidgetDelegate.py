# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from PyQt5.Qt import Qt
from PyQt5.QtWidgets import QStyledItemDelegate, QDoubleSpinBox
from src.core.utils import qt_to_float

class MyDoubleSpinBox(QDoubleSpinBox):
    def __init__(self, parent = None):
        super(MyDoubleSpinBox, self).__init__(parent)
        self.setRange(0.0, 1.0)
        self.setDecimals(2)
        self.setSingleStep(0.01)

class MyTableWidgetSpinBoxDelegate(QStyledItemDelegate):
    def __init__(self, parameter, parent = None):
        super(MyTableWidgetSpinBoxDelegate, self).__init__(parent)
        self.parameter = parameter

    def setSpinBoxRange(self, a_range):
        self.setSpinBoxRange(a_range[0], a_range[0])

    def createEditor(self, parent, option, index):
        #print(index.row(), index.column())
        editor = MyDoubleSpinBox(parent)
        editor.setRange(self.parameter.getRange()[0], self.parameter.getRange()[1])
        editor.setDecimals(self.parameter.getDecimals())
        editor.setSingleStep(self.parameter.getSingleStepSize())
        return editor

    def setEditorData(self, editor, index):
        value = index.model().data(index, Qt.EditRole)
        if type(value) == str or value is None:
            try:
                value = float(value)
            except:
                editor.setValue(0.5)
        else:
            editor.setValue(qt_to_float(value))

    def setModelData(self, editor, model, index):
        #print(index.row(), index.column())
        value = editor.value()
        model.setData(index,value)

    def updateEditorGeometry(self, editor, option, index):
        #print(index.row(), index.column())
        editor.setGeometry(option.rect)