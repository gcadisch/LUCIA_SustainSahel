from src.tabs.LutTableBase import LutTableBase,LuGenParameter

from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem
from src.core.utils import qt_to_str

VERTICAL_HEADER_TOOLTIP = ["Class imported from land use map"]
HORIZONTAL_HEADER_TOOLTIP = ["ChoiceChoice horizontal header tooltip"]

import src.choice.explanation_text as EXPLANATION_TEXT

class ChoiceChoice(LutTableBase):
    def __init__(self,mainWindow, lutName, parent = None):
        super(ChoiceChoice, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "choicechoice"
        self.addExplanationText("Decision criteria for land use selection", EXPLANATION_TEXT.CHOICE_CHOICE)
        
#         self.verticalHeader = HORIZONTAL_HEADER_LIST
#         self.setMyColumnCount(len(self.verticalHeader), self.verticalHeader)
#         choice.lut: Parameter / self.Landcover
        self.parameterList = self.initParameters()
        
    def initParameters(self):
        # Please change the sequence here !!!!
        [CROPREVENUE, SEEDCOSTS, FERTILISERCOSTS,
         PESTICIDECOSTS, LABOURREQUIRED, POSTHARVESTLOSS,
         RISK, KNOWLEDGE, WEIGHTOFPROFIT,
         WEIGHTOFCOSTS, WEIGHTOFRISK, WEIGHTOFKNOWLEDGE,
         ARABLELAND, PRIVATELAND, RESIDENTIALAREA,
         STAPLECROP] = list(range(0,16))
         
         #insert index from above in this list to have the column not editable
        self.non_editable_columns = []
         
        # Don't change the sequence here !!!!
        CropRevenue = LuGenParameter(paraName="CropRevenue",columnIndex = CROPREVENUE, header = "Crop revenue\n[currency/Mg]", theRange=(0.0, 50000.0),singleStepSize=1, decimals=0, toolTip="Price paid at sale of agricultural product", isDouble=False)
        SeedCosts = LuGenParameter(paraName="SeedCosts",columnIndex = SEEDCOSTS, header = "Seed costs\n[currency/px/season]", theRange=(0.0, 50000.0),singleStepSize=1, decimals=0, toolTip="Costs for planting material per pixel at typical planting density", isDouble=False)
        FertiliserCosts= LuGenParameter(paraName="FertiliserCosts",columnIndex = FERTILISERCOSTS, header = "Fertiliser costs\n[currency/season]", theRange=(0.0, 50000.0),singleStepSize=1, decimals=0, toolTip="Fertiliser costs per pixel at required dose", isDouble=False)
        PesticideCosts = LuGenParameter(paraName="PesticideCosts",columnIndex = PESTICIDECOSTS, header = "Pesticide costs\n[currency/season]", theRange=(0.0, 50000.0),singleStepSize=1, decimals=0, toolTip="Pesticide costs per pixel", isDouble=False)
        LabourRequired = LuGenParameter(paraName="LabourRequired",columnIndex = LABOURREQUIRED, header = "Labour required\n[mandays/px/season]", theRange=(0.0, 5000.0),singleStepSize=1, decimals=0, toolTip="Labour required for all cropping activities of a land use per pixel", isDouble=False)
        PostHarvestLoss = LuGenParameter(paraName="PostHarvestLoss",columnIndex = POSTHARVESTLOSS, header = "Post harvest loss\n[dec %]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Storage and transport losses as proportion of the main staple crop (only for subsistence plots)", isDouble=False)
        Risk = LuGenParameter(paraName="Risk",columnIndex = RISK, header = "Risk\n[]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Risk associated to a land use (e.g. crop failure, illegal crops, reserve encroachment). 0 = no risk", isDouble=False)
        Knowledge = LuGenParameter(paraName="Knowledge",columnIndex = KNOWLEDGE, header = "Knowledge\n[]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Knowledge required for cultivation; 0 = no knowledge required", isDouble=False)
        WeightOfProfit = LuGenParameter(paraName="WeightOfProfit",columnIndex = WEIGHTOFPROFIT, header = "Weight of profit\n[]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Weighting factor for importance of profit to the decision-maker", isDouble=False)
        WeightOfCosts = LuGenParameter(paraName="WeightOfCosts",columnIndex = WEIGHTOFCOSTS, header = "Weight of costs\n[]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Weighting factor for importance of costs to the decision-maker", isDouble=False)
        WeightOfRisk = LuGenParameter(paraName="WeightOfRisk",columnIndex = WEIGHTOFRISK, header = "Weight of risk\n[]", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Weighting factor for importance of risk to the decision-maker", isDouble=False)
        WeightOfKnowledge = LuGenParameter(paraName="WeightOfKnowledge",columnIndex = WEIGHTOFKNOWLEDGE, header = "Weight of\nknowledge []", theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Weighting factor for importance of knowledge to the decision-maker", isDouble=False)
        ArableLand = LuGenParameter(paraName="ArableLand",columnIndex = ARABLELAND, header = "Arable land?", theRange=(0.0, 1.0),singleStepSize=1, decimals=0, toolTip="Select 1, if the land is available for choice plots", isDouble=False)
        PrivateLand = LuGenParameter(paraName="PrivateLand",columnIndex = PRIVATELAND, header = "Private land?", theRange=(0.0, 1.0),singleStepSize=1, decimals=0, toolTip="Select 1, if the land use can be cropped, and 0 if not (e.g. water bodies, protected areas)", isDouble=False)
        ResidentialArea = LuGenParameter(paraName="ResidentialArea",columnIndex = RESIDENTIALAREA, header = "Residential\narea?", theRange=(0.0, 1.0),singleStepSize=1, decimals=0, toolTip="Select 1 for residential areas; farm households will be located here, cropping is not possible", isDouble=False)
        StapleCrop = LuGenParameter(paraName="StapleCrop",columnIndex = STAPLECROP, header = "Staple crop?", theRange=(0.0, 1.0),singleStepSize=1, decimals=0, toolTip="Mark 1, if this land use produces the main staple crop in the area (can only be one)", isDouble=False)
       # Fallow = LuGenParameter(paraName="Fallow",columnIndex = FALLOW,header = "Fallow?", theRange=(0.0, 1.0),singleStepSize=1, decimals=0, toolTip="Index Choice Choice", isDouble=False)
        
        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
        return sorted_list         
         
    def initColumns(self, _H_headerList):
        horizontal_headerList = [None]*len(self.parameterList)
        
        for parameter in self.parameterList:
            horizontal_headerList[parameter.getColumnIndex()] =  parameter.getHeader()
        
        self.setMyColumnCount(len(horizontal_headerList), horizontal_headerList)         
 
    @pyqtSlot(QModelIndex, QModelIndex) # Crop V, Soil V, Expan H
    def addVerticalHeader(self, index_one, index_two):
        if index_one.column() == 0: # make sure we getting only Soils or Landuses from column 1 of the model
            self.dirty = True
            if (index_one.row() + 1) > self.tableWidget.rowCount(): # plus one because of index starting from 0
                self.setMyRowCount(index_one.row() + 1)
                self.tableWidget.setVerticalHeaderItem(index_one.row(), QTableWidgetItem())
            
            self.tableWidget.verticalHeaderItem(index_one.row()).setData(Qt.DisplayRole, qt_to_str(index_one.data()))

    # indentation bug
	# def getHorizontalHeaderItem(self, column):
	# 	return '{}'.format(self.parameterList[column].getParaName())
		
	# def getVerticalHeaderItem(self, row):
	# 	name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
	# 	name = ''.join(name.split())
	# 	return name
			
    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP 
        elif orientation == "horizontal":
            a_list = ["{}\nRange:{}".format(parameter.getToolTip(),parameter.getRange()) for parameter in self.parameterList] 
            return a_list  
        
        
    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        for r in range(rows):
            for c in range(columns):
                if c in self.non_editable_columns:
                    item = self.tableWidget.item(r, c)
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setData(Qt.DisplayRole, "{}".format(r+1))
                else:
                     delegate = MyTableWidgetSpinBoxDelegate( self.parameterList[c], self)
                     self.tableWidget.setItemDelegateForColumn(c, delegate) 