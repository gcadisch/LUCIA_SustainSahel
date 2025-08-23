'''
Created on 04.01.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtCore import QPoint, QEvent, pyqtSignal
from PyQt5.QtWidgets import QPushButton, QSizePolicy, QLabel, QComboBox, QHBoxLayout, QWidget, QMenu, QAction
from PyQt5.QtGui import QCursor

class PermanentMenu(QMenu):
    def hideEvent(self, event):
        self.show()

class MyButtonComboBox(QWidget):
    '''
    classdocs
    '''

    mapPathShow = pyqtSignal('QString', name='mapPathShow')
    mapPathEdit = pyqtSignal('QString', name='mapPathEdit')

    def __init__(self, listItems, dictSavedItem,parent = None):
        super(MyButtonComboBox, self).__init__(parent)
        self._pushButton = QPushButton(self)
        self.listMapName = listItems
        self.dictSavedMaps = dictSavedItem
        sizePolicy = QSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self._pushButton.sizePolicy().hasHeightForWidth())
        self._pushButton.setSizePolicy(sizePolicy)
        self._comboBox = QComboBox(self)
        self._comboBox.setObjectName(self.listMapName[2])
        self._comboBox.setInsertPolicy(QComboBox.InsertAfterCurrent)
        self._comboBox.setSizeAdjustPolicy(QComboBox.AdjustToContentsOnFirstShow)
        self._comboBox.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self._comboBox.setMinimumSize (180, 20 )
        self._label = QLabel(self.listMapName[0])
        self._pushButtonEditMap = QPushButton()
        self._hLayout = QHBoxLayout(self)
        self._hLayout.addWidget(self._label)
        self._hLayout.addWidget(self._comboBox)
        self._hLayout.addWidget(self._pushButton)
        self._pushButton.setText("Show Map")
        self._hLayout.addWidget(self._pushButtonEditMap)
        self._pushButtonEditMap.setText("Edit map")
        self.setLayout(self._hLayout)

        self.setComboBoxStatus()
        self._pushButton.released.connect(self.showCurrentMap)
        self._pushButtonEditMap.released.connect(self.editCurrentMap)

        self.setTabOrder(self._comboBox, self._pushButton)
        self.setTabOrder(self._pushButton, self._pushButtonEditMap)
        self.show_menu = False
        self.action = None

        '''
        Constructor
        '''
    
    
    def setMyStyle(self, on):
        if on:
            self._comboBox.setStyleSheet('QWidget { background-color: #c4df9b }')
            self.backButton.setStyleSheet('QWidget { background-color: #c4df9b }')
            self._pushButton.setStyleSheet('QWidget { background-color: #c4df9b }')
            self._pushButtonEditMap.setStyleSheet('QWidget { background-color: #c4df9b }')
#             self._label.setStyleSheet('QWidget { background-color: #c4df9b }')
        else:
            self._comboBox.setStyleSheet(QComboBox().styleSheet())
            self.backButton.setStyleSheet(QPushButton().styleSheet())
            self._pushButton.setStyleSheet(QPushButton().styleSheet())
            self._pushButtonEditMap.setStyleSheet(QPushButton().styleSheet())
#             self._label.setStyleSheet(QLabel().styleSheet())
            
        
    def showCustomContextMenue(self, action, tabName):
        self.action = action
#         self.menu.addAction(action)
        self.backButton = QPushButton("Select your Roads map and go back to {}".format(tabName))
        self.backButton.setIcon(action.icon())
        self.backButton.released.connect(self.back)
        self._hLayout.addWidget(self.backButton)
        self.setMyStyle(True)
    
    def back(self):
        self.backButton.hide()
        self._hLayout.removeWidget(self.backButton)
        self.action.trigger()
        self.setMyStyle(False)
        
           
    def autoFillComboBox(self):
        if len(self.dictSavedMaps) > 0:
            try:
                mapFile = self.dictSavedMaps[str(self.objectName())]
                if self._comboBox.findText(mapFile) > 0:
                    self._comboBox.setCurrentIndex(self._comboBox.findText(mapFile))

            except (KeyError) as e:
                print("KeyError" , str(e), "autoFillComboBox in MapTab")



    def getComboBox(self):
        return self._comboBox

    def getMap(self):
        return self._comboBox.currentText()

    def setItemList(self, a_list):
        self._comboBox.addItems(a_list)
        self.setComboBoxStatus()
        self.autoFillComboBox()

    def showCurrentMap(self):
        self.mapPathShow.emit(self._comboBox.currentText())

    def editCurrentMap(self):
        self.mapPathEdit.emit(self._comboBox.currentText())

    def setComboBoxStatus(self):
        if self._comboBox.count() > 1:
            self._comboBox.setEnabled(True)
            self._pushButton.setEnabled(True)
        else:
            self._pushButton.setDisabled(False)
            self._comboBox.setDisabled(False)

    def deleteComboBoxes(self):
        print('huh')
