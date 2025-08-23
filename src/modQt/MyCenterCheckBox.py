# -*- coding: utf-8 -*- 
from __future__ import unicode_literals

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem
from PyQt5.QtWidgets import QCheckBox, QWidget, QHBoxLayout

class MyCenterCheckBox(QWidget):
    def __init__(self, parent = None):
        super(MyCenterCheckBox, self).__init__(parent)

        self.checkBox = QCheckBox()
        self.checkBox.setChecked(False)
        layout = QHBoxLayout(self)
        layout.addWidget(self.checkBox)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(0,0,0,0)
        
    def checkState(self):
        return self.checkBox.checkState()
    
    def setCheckState(self, check_state):
        self.checkBox.setCheckState(check_state)