from src.tabs.LutTableBase import LutTableBase, LuGenParameter
from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate


from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem
from PyQt5.QtWidgets import QDoubleSpinBox
from src.core.utils import qt_to_str, ModelValue

VERTICAL_HEADER_TOOLTIP = ["Years as entered in LUC generator main tab"]
HORIZONTAL_HEADER_TOOLTIP = ["Dimension: [dec %]\nRange: 0 - 5\nExpansion rate of the resp land use (can be > 1)"]

import src.choice.explanation_text as EXPLANATION_TEXT

class LutGenExpansion(LutTableBase):
    
    class_tab_parameter = LuGenParameter(theRange=(0.0, 5.0),
                               singleStepSize=0.01, 
                               decimals=2, 
                               toolTip=HORIZONTAL_HEADER_TOOLTIP, isDouble=True) 
    
    def __init__(self,mainWindow, lutName, parent = None):
        super(LutGenExpansion, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "lutgenexpansiontab"
        self.addExplanationText("Yearly expansion rates per land cover", EXPLANATION_TEXT.INPUT_EXPANSION)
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
        print("In Base Class {}".format(self.objectName()))
        name = '{}'.format(qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)))
        name = ''.join(name.split())
        return name
        
    def getVerticalHeaderItem(self, row):
        return '{}{}'.format(self.objectName(), row)
			
    @pyqtSlot(int)
    def update_year_with_header(self, years):
        print(years)
        header_list = [str("Year {}".format(s + 1)) for s in range(years)]
        print(header_list)
        self.setMyRowCount(years, header_list)
        
    @pyqtSlot(QModelIndex, QModelIndex)
    def addHorizontalHeader(self, index_one, index_two):
#         print("{} {}  {} {}".format(index_one.column(), index_one.row(), qt_to_str(index_one.data()), self.objectName()))
        if index_one.column() == 0: # make sure we getting only Soils or Landuses from column 1 of the model
            self.dirty = True
            if (index_one.row() + 1) > self.tableWidget.columnCount(): # plus one because of index starting from 0
                self.setMyColumnCount(index_one.row() + 1)
                self.tableWidget.setHorizontalHeaderItem(index_one.row(), QTableWidgetItem())
            
            item = self.tableWidget.horizontalHeaderItem(index_one.row()) 
            item.setData(Qt.DisplayRole, ModelValue(qt_to_str(index_one.data())))

    @pyqtSlot(QModelIndex, int, int)    
    def removeColumn(self, parentIndex, start, end):
#         print("C: [{}#{}]  [{}-{}]".format(parentIndex.row(), parentIndex.column(), start, end))
        print("")
        new_count = self.tableWidget.columnCount() - 1
        if new_count < 0:
            new_count = 0
        self.tableWidget.setColumnCount(new_count)
                
    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        self.initParameters()
        for c in range(columns):
            delegate = MyTableWidgetSpinBoxDelegate( self.class_tab_parameter, self)
            self.tableWidget.setItemDelegateForColumn(c, delegate)
            for r in range(rows):
                pass   