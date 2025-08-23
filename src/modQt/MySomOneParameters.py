'''
Created on 29.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QSpinBox, QDoubleSpinBox
from . import ui_MySomOneParameter
from src.core.utils import qt_to_int, qt_to_float, ModelValue

INT = 0
DOUBLE = 1
class MySomOneParameters(QWidget, ui_MySomOneParameter.Ui_MySomOneParameter):
    '''
    classdocs
    '''
    def __init__(self, groupId, identifier, label1, label2, toolTip="Tooltip", range=(0,0), step=ModelValue(1), deci=2, doubleOrInt=0, parent = None, valueVariant=None):
        super(MySomOneParameters, self).__init__(parent)
        self.setupUi(self)
        '''
        Constructor
        '''
        self.doubleOrInt = doubleOrInt
        self.groupId = groupId
        self.idenifier = identifier
        self.label.setText(label1)
        self.label_2.setText(label2)
        if doubleOrInt == 0:
            self.sb = QSpinBox(self)
            self.sb.setSingleStep(qt_to_int(step))
            if valueVariant:
                self.sb.setValue(qt_to_int(valueVariant))
        elif doubleOrInt == 1:
            self.sb = QDoubleSpinBox(self)
            self.sb.setSingleStep(qt_to_float(step))
            self.sb.setDecimals(deci)
            if valueVariant:
                self.sb.setValue(qt_to_float(valueVariant))
        self.sb.setObjectName("spinBox")
        self.horizontalLayout.addWidget(self.sb)
        
        
        self.sb.setRange(range[0], range[1])
        min = range[0]
        max = range[1]
        strRange =  "(" + str(round(min, deci)) + "," + str(round(max, deci))+ ")"
        self.sb.setToolTip(toolTip + "\nRange: " + str(strRange))
        self.label.setToolTip(toolTip + "\nRange: " + str(strRange))
        self.label_2.setToolTip(toolTip + "\nRange: " + str(strRange))

        self.sb.editingFinished.connect(parent.setDirty)
     
    def setValue(self, valueVariant):
        if  self.doubleOrInt == 0:
            self.sb.setValue(qt_to_int(valueVariant))
        else:
            self.sb.setValue(qt_to_float(valueVariant))
    
    def getValueAsString(self):
        return self.sb.textFromValue(self.sb.value())
    
    def getGroupId(self):
        return self.groupId
    
    def getIdentifier(self):
        return self.idenifier