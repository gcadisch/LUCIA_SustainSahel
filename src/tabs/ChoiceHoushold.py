from src.tabs.LutTableBase import LutTableBase,LuGenParameter

from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate
from src.configuration.SaveSettings import Settings

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem, QGridLayout
from PyQt5.QtWidgets import QSpinBox, QLabel

VERTICAL_HEADER_TOOLTIP = ["Household number calculated from initial population and HH size"]
HORIZONTAL_HEADER_TOOLTIP = ["ChoiceHoushold horizontal header tooltip"]

import src.choice.explanation_text as EXPLANATION_TEXT

class ChoiceHoushold(LutTableBase):
    def __init__(self,mainWindow, lutName, parent = None):
        super(ChoiceHoushold, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "choicehoushold"
        self.addExplanationText("Household-specific data", EXPLANATION_TEXT.CHOICE_HOUSEHOLD)

        self.spinBoxHouseHold.setRange(1, 300)
        self.spinBoxHouseHold.show()
        self.labelHouseHold.show()
#         self.spinBoxHouseHold.valueChanged.connect(self.setMyRowCount)      
        self.spinBoxHouseHold.editingFinished.connect(self.updateRows) 
          
        self.parameterList = self.initParameters()
        
        
        
    def updateRows(self):
        currentCount = self.spinBoxHouseHold.value()
        l = [str(i + 1) for i in range(currentCount) ]
        self.setMyRowCount(currentCount, l, True)
#         while (True):
#             if currentCount - 50  > 0:
#                 self.setMyRowCount(self.spinBoxHouseHold.value() + 50, None, False)
#             else:
#                 self.setMyRowCount(self.spinBoxHouseHold.value() + currentCount, None, False)
#                 break
#             
#             currentCount = (currentCount - 50)

    def initParameters(self):
        # Please change the sequence here !!!!
        [HOUSEHOLDID, AVAILABLECASH,MORTGAGE,
         FIXEDPRODCOSTS] = list(range(0,4))
        
        # Don't change the sequence here !!!!
        HouseHoldId = LuGenParameter(paraName = "HouseHoldId", columnIndex = HOUSEHOLDID , header="Household\nID", theRange=(1, 1000.0),singleStepSize=1, decimals=0, toolTip="Household index number", isDouble=False) 
        AvailableCash = LuGenParameter(paraName = "AvailableCash",columnIndex = AVAILABLECASH, header="Available cash\n[currency/HH]", theRange=(0.0, 5000000.0),singleStepSize=1, decimals=0, toolTip="Initial cash available for farming", isDouble=False) 
        Mortage = LuGenParameter(paraName = "Mortage",columnIndex = MORTGAGE, header="Mortgage\n[currency/HH]", theRange=(0.0, 50000000.0),singleStepSize=1, decimals=0, toolTip="Assets available that can be used to obtain credits", isDouble=False) 
        FixedProdCosts = LuGenParameter(paraName = "FixedProdCosts",columnIndex = FIXEDPRODCOSTS, header="Fixed prod. costs\n[currency/HH/yr]", theRange=(0.0, 500000.0),singleStepSize=1, decimals=0, toolTip="Area independent yearly costs for farming activities", isDouble=False) 
                          
        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
        return sorted_list

    def initColumns(self, _H_headerList):
        horizontal_headerList = [None]*len(self.parameterList)
        
        for parameter in self.parameterList:
            horizontal_headerList[parameter.getColumnIndex()] =  parameter.getHeader()
        
        self.setMyColumnCount(len(horizontal_headerList), horizontal_headerList)
        
    
    def initRows(self, _V_headerList):
        self.updateRows()
    
    
    def getHorizontalHeaderItem(self, column):
        return '{}'.format(self.parameterList[column].getParaName())
        
    def getVerticalHeaderItem(self, row):
        return '{}{}'.format(self.objectName(), row)
    
    def restore(self):
        a_dict = None
        value = 1
        a_list = Settings.readTabData(self.tabName, self.mainWindow.getScenarioSettingsFile())
        if len(a_list) > 0:
            a_dict = a_list[0]
            
        if a_dict and "spinBoxHouseHold" in a_dict:
            try:
                value = int(a_dict["spinBoxHouseHold"])
            except ValueError:
                value = 1
        self.spinBoxHouseHold.setValue(value)
        self.updateRows()
        super(ChoiceHoushold, self).restore()
        self.configureTableCell()
        self.dirty = False
    
    def saveSpecificTabValues(self):
        s = "<{0} {1}=\"{2}\" />".format(self.tabName, "spinBoxHouseHold", self.spinBoxHouseHold.value() )
        return s
    
    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP 
#         elif orientation == "horizontal":
#             return HORIZONTAL_HEADER_TOOLTIP
        # so wuerden die ToolTips der Parameter genommen
        elif orientation == "horizontal":
            a_list = ["{}\nRange:{}".format(parameter.getToolTip(),parameter.getRange()) for parameter in self.parameterList] 
            return a_list
   
    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        for r in range(rows):
            for c in range(columns):
                if c == 0:
                    item = self.tableWidget.item(r, c)
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setData(Qt.DisplayRole, "{}".format(r+1))
                else:
                     delegate = MyTableWidgetSpinBoxDelegate( self.parameterList[c], self)
                     self.tableWidget.setItemDelegateForColumn(c, delegate)     
         