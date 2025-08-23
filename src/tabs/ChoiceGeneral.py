from src.tabs.LutTableBase import LutTableBase,LuGenParameter

from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem


VERTICAL_HEADER_TOOLTIP = ["ChoiceGeneral vertical header tooltip"]
HORIZONTAL_HEADER_TOOLTIP = ["ChoiceGeneral horizontal header tooltip"]
import src.choice.explanation_text as EXPLANATION_TEXT

class ChoiceGeneral(LutTableBase):
    def __init__(self,mainWindow, lutName, parent = None):
        super(ChoiceGeneral, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "choicegeneral"
        self.addExplanationText("General inputs and population related data", EXPLANATION_TEXT.CHOICE_GENERAL)
        
        self.parameterList = self.initParameters()
        
    def initParameters(self):
        # Please change the sequence here !!!!
        [YEAR, INTERESTRATE, LABOURCOST,
         CREDITLINEPERASSET,POPULATIONGROWTH, MIGRATION,
         INHABITANTS,NUMBEROFEATERS,FOODREQUIREMENT,
         NUMBEROFWORKERS,LIVINGCOSTS,WORKDAYS,
         OFFFARMDAYS,MAXCHOICEPLOTS,NAVIGABLESTREAMORDER] = list(range(0,15))
        
        
        # Don't change the sequence here (but in the previous block) !!!!
        Year = LuGenParameter(paraName = "Year", columnIndex = YEAR , header="Year", theRange=(1.0, 20.0),singleStepSize=1, decimals=0, toolTip="Year of simulation", isDouble=False)
        InterestRate = LuGenParameter(paraName = "InterestRate", columnIndex = INTERESTRATE, header="Interest\nrate [dec %]", theRange=(0.0, 0.5),singleStepSize=0.01, decimals=2, toolTip="Interest rate applied for farmers' debts", isDouble=False)
        LabourCost = LuGenParameter(paraName = "LabourCost", columnIndex = LABOURCOST, header="Labour cost\n[currency/manday]", theRange=(0.0, 50000.0),singleStepSize=0.1, decimals=1, toolTip="Labour cost per day in local currency", isDouble=False)
        CreditLinePerAsset = LuGenParameter(paraName = "CreditLinePerAsset", columnIndex = CREDITLINEPERASSET, header="Credit line \nper asset []", theRange=(0.0, 50),singleStepSize=0.1, decimals=1, toolTip="Maximum credit conceded per unit available farm capital", isDouble=False)
        PopulationGrowth = LuGenParameter(paraName = "PopulationGrowth", columnIndex = POPULATIONGROWTH, header="Population\ngrowth [dec %]", theRange=(0.0, 0.2),singleStepSize=0.01, decimals=2, toolTip="Yearly population growth in decimal percent", isDouble=False)
        Migration = LuGenParameter(paraName = "Migration", columnIndex = MIGRATION, header="Migration\n[dec %]", theRange=(-0.2, 0.2),singleStepSize=0.01, decimals=2, toolTip="Yearly migration in decimal percent of the population (emigration has negative values)", isDouble=False)
        Inhabitants = LuGenParameter(paraName = "Inhabitants", columnIndex = INHABITANTS, header="Inhabitants\n[persons/HH]", theRange=(1, 12.0),singleStepSize=1, decimals=0, toolTip="Average number of persons per household, irrespective of age, sex etc", isDouble=False)
        NumberOfEaters = LuGenParameter(paraName = "NumberOfEaters", columnIndex = NUMBEROFEATERS, header="Number of eaters\n[MAE/HH]", theRange=(1, 12.0),singleStepSize=1, decimals=0, toolTip="Average male adult equivalent eaters per household", isDouble=False)
        FoodRequirement = LuGenParameter(paraName = "FoodRequirement", columnIndex = FOODREQUIREMENT, header="Food requirement\n[Mg/MAE/yr]", theRange=(0.1, 4.0),singleStepSize=0.1, decimals=1, toolTip="Average requirements of the staple crop per male adult equivalent and year", isDouble=False)
        NumberOfWorkers = LuGenParameter(paraName = "NumberOfWorkers", columnIndex = NUMBEROFWORKERS, header="Number of workers\n[MAE/HH]", theRange=(1, 12.0),singleStepSize=1, decimals=0, toolTip="Average male adult equivalent workers per household", isDouble=False)
        LivingCosts = LuGenParameter(paraName = "LivingCosts", columnIndex = LIVINGCOSTS, header="Living costs\n[currency/MAE/yr]", theRange=(0.0, 100000.0),singleStepSize=0.1, decimals=1, toolTip="Average living costs per male adult equivalent in local currency", isDouble=False)
        WorkDays = LuGenParameter(paraName = "WorkDays", columnIndex = WORKDAYS, header="Work days\n[d/yr]", theRange=(100, 320),singleStepSize=1, decimals=0, toolTip="Potential work days per worker and year, incl. on- and off-farm work", isDouble=False)
        OffFarmDays = LuGenParameter(paraName = "OffFarmDays", columnIndex = OFFFARMDAYS, header="Off farm days\n[d/yr/HH]", theRange=(0.0, 320.0),singleStepSize=1, decimals=0, toolTip="Time spent off the farm for work - note that this is per household, not worker", isDouble=False)
        MaxChoicePlots = LuGenParameter(paraName = "MaxChoicePlots", columnIndex = MAXCHOICEPLOTS, header="Max choice plots\nper farm [pixel/HH/yr]", theRange=(1.0, 20.0),singleStepSize=1, decimals=0, toolTip="Number of choice pixels a farm can manage at one time", isDouble=False)
        NavigableStreamOrder = LuGenParameter(paraName = "NavigableStreamOrder", columnIndex = NAVIGABLESTREAMORDER, header="Navigable\nstream order []", theRange=(0.0, 10.0),singleStepSize=1, decimals=0, toolTip="Lowest order of streams that can be navigated", isDouble=False)                      
        
        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
        return sorted_list

#> <
    def updateRows(self, new_count):
        choice_year_count = (new_count // 365)
        if new_count % 365 != 0:
            choice_year_count +=1        
        if self.tableWidget.rowCount() != choice_year_count:
            the_general_list = [str("Year {}".format(s + 1)) for s in range(choice_year_count)]
            self.initRows(the_general_list)

        
    def initColumns(self, _H_headerList):
        horizontal_headerList = [None]*len(self.parameterList)
        
        for parameter in self.parameterList:
            horizontal_headerList[parameter.getColumnIndex()] =  parameter.getHeader()
        
        self.setMyColumnCount(len(horizontal_headerList), horizontal_headerList)
        

    def getHorizontalHeaderItem(self, column):
        return '{}'.format(self.parameterList[column].getParaName())

    def getVerticalHeaderItem(self, row):
        return '{}{}'.format(self.objectName(), row)
    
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
         