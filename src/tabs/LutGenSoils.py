from src.tabs.LutTableBase import LutTableBase, LuGenParameter

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem
from PyQt5.QtWidgets import QDoubleSpinBox, QWidget, QHBoxLayout
from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate
from src.core.utils import qt_to_str, ModelValue

VERTICAL_HEADER_TOOLTIP = ["Soil classes imported from the soil map"]
HORIZONTAL_HEADER_TOOLTIP = ["Unit: []\nRange: 0 - 1\nJudge soil conditions for this land use\n0 = suitable, but not good; 1 = excellent"]
import src.choice.explanation_text as EXPLANATION_TEXT

        

class LutGenSoils(LutTableBase):
    
    class_tab_parameter = LuGenParameter(paraName="LUCGenSoil", theRange=(0.0, 1.0),
                               singleStepSize=0.01, 
                               decimals=2, 
                               toolTip=HORIZONTAL_HEADER_TOOLTIP, isDouble=True) 
    
    
    def __init__(self,mainWindow, lutName, parent = None):
        super(LutGenSoils, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "lutgensoiltab"
        self.addExplanationText("Soil preferences per land cover for the LUC generator", EXPLANATION_TEXT.INPUT_SPOILS)
        self.initParameters()
        
        
    def initParameters(self):
        self.parameterList = []
        for c in range(self.tableWidget.columnCount()):
            self.parameterList.append(self.class_tab_parameter)
        
    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP 
        elif orientation == "horizontal":
            return HORIZONTAL_HEADER_TOOLTIP  

    def getHorizontalHeaderItem(self, column):
        #print("In the base class {}".format(self.objectName()))
        name = '{}'.format(qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)))
        name = ''.join(name.split())
        return name

    def getVerticalHeaderItem(self, row):
        name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
        name = ''.join(name.split())
        return name

    @pyqtSlot(QModelIndex, int, int)
    def removeRow(self, parentIndex, start, end):
        new_count = self.tableWidget.rowCount() - 1
        if new_count < 0:
            new_count = 0
        self.tableWidget.setRowCount(new_count)
    
    @pyqtSlot(QModelIndex, int, int)    
    def removeColumn(self, parentIndex, start, end):
        new_count = self.tableWidget.columnCount() - 1
        if new_count < 0:
            new_count = 0
        self.tableWidget.setColumnCount(new_count)
    
    @pyqtSlot(QModelIndex, QModelIndex) # Crop V, Soil V, Expan H
    def addVerticalHeader(self, index_one, index_two):
        if index_one.column() == 0: # make sure we getting only Soils or Landuses from column 1 of the model
            self.dirty = True
            if (index_one.row() + 1) > self.tableWidget.rowCount(): # plus one because of index starting from 0
                self.setMyRowCount(index_one.row() + 1)
                self.tableWidget.setVerticalHeaderItem(index_one.row(), QTableWidgetItem())
            
            self.tableWidget.verticalHeaderItem(index_one.row()).setData(Qt.DisplayRole, ModelValue(qt_to_str(index_one.data())))
#             else:
#                 self.tableWidget.verticalHeaderItem(index_one.row()).setData(Qt.DisplayRole, ModelValue(qt_to_str(index_one.data())))
    @pyqtSlot(QModelIndex, QModelIndex)
    def addHorizontalHeader(self, index_one, index_two):
        if index_one.column() == 0: # make sure we getting only Soils or Landuses from column 1 of the model
            self.dirty = True
            if (index_one.row() + 1) > self.tableWidget.columnCount(): # plus one because of index starting from 0
                self.setMyColumnCount(index_one.row() + 1)
                self.tableWidget.setHorizontalHeaderItem(index_one.row(), QTableWidgetItem())
            
            item = self.tableWidget.horizontalHeaderItem(index_one.row()) 
            s = "Score_{}".format(qt_to_str(index_one.data()))
            item.setData(Qt.DisplayRole, ModelValue(s))
 
    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        self.initParameters()
        for c in range(columns):
            delegate = MyTableWidgetSpinBoxDelegate( self.class_tab_parameter, self)
            self.tableWidget.setItemDelegateForColumn(c, delegate)
            
            for r in range(rows):
                pass    