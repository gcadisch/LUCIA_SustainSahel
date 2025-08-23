from src.tabs.LutTableBase import LutTableBase, LuGenParameter

from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem



VERTICAL_HEADER_LIST = ["Subsistence\nplots","Choice\nplots"]

VERTICAL_HEADER_TOOLTIP = ["Enter the relative importance: 0 = not relevant to 1 = most relevant"]
HORIZONTAL_HEADER_TOOLTIP = ["Enter weigthing factors for subsistence and choice plots, resp"]

import src.choice.explanation_text as EXPLANATION_TEXT

class ChoiceWeighting(LutTableBase):
    def __init__(self,mainWindow, lutName, parent = None):
        super(ChoiceWeighting, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "choiceweighting"
        self.verticalHeader = VERTICAL_HEADER_LIST
        self.setMyRowCount(len(self.verticalHeader), self.verticalHeader)
        self.addExplanationText("Relative importance of plot characteristics for cultivation", EXPLANATION_TEXT.CHOICE_WEIGHTING)
        
        
        self.parameterList = self.initParameters()
        
    def initParameters(self):
        # Please change the sequence here !!!!
        [PLOTSIZE, SLOPE, ORGANICC,
         SOILTYPE, DISTANCETOVILLAGE,DISTANCETOROADRIVER] = list(range(0,6))
        #insert index from above in this list to have the column not editable
        self.non_editable_columns = []
        # Don't change the sequence here !!!!
        PlotSize = LuGenParameter(paraName = "PlotSize", columnIndex = PLOTSIZE , header="Plot size", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting factor for plot size (adjacent pixels)", isDouble=False)
        Slope = LuGenParameter(paraName = "Slope", columnIndex = SLOPE, header="Slope", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting factor for optimal slope gradient", isDouble=False)
        OrganicC = LuGenParameter(paraName = "OrganicC", columnIndex = ORGANICC, header="Organic C", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting factor for soil organic carbon", isDouble=False)
        SoilType = LuGenParameter(paraName = "SoilType", columnIndex = SOILTYPE, header="Soil type", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting for optimal soil type", isDouble=False)
        DistanceToVillage = LuGenParameter(paraName = "DistanceToVillage", columnIndex = DISTANCETOVILLAGE, header="Distance to village", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting factor for nearness to village / market", isDouble=False)
        DistanceToRoadRiver = LuGenParameter(paraName = "DistanceToRoadRiver", columnIndex = DISTANCETOROADRIVER, header="Distance to road / river", theRange=(0.0, 1.0), singleStepSize=0.01, decimals=2, toolTip="Weighting factor for nearness to transport route", isDouble=False)
        
        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
        return sorted_list

    def initColumns(self, _H_headerList):
        horizontal_headerList = [None]*len(self.parameterList)
        
        for parameter in self.parameterList:
            horizontal_headerList[parameter.getColumnIndex()] =  parameter.getHeader()
        
        self.setMyColumnCount(len(horizontal_headerList), horizontal_headerList)
        
#     def getToolTipList(self, orientation):
#         if orientation == "vertical":
#             return VERTICAL_HEADER_TOOLTIP 
#         elif orientation == "horizontal":
#             return HORIZONTAL_HEADER_TOOLTIP 
#             
    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP
        elif orientation == "horizontal":
            a_list = ["{}\nRange:{}".format(parameter.getToolTip(),parameter.getRange()) for parameter in self.parameterList] 
            return a_list
 
    # indentation bug
	# def getHorizontalHeaderItem(self, column):
	# 	print("In der Base Klasse {}".format(self.objectName()))
	# 	name = '{}'.format(qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)))
	# 	name = ''.join(name.split())
	# 	return name
		
	# def getVerticalHeaderItem(self, row):
	# 	name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
	# 	name = ''.join(name.split())
	# 	return name
			  
    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        for r in range(rows):
            for c in range(columns):
                if c in self.non_editable_columns:
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setData(Qt.DisplayRole, "{}".format(r+1))
                else:
                    delegate = MyTableWidgetSpinBoxDelegate( self.parameterList[c], self)
                    self.tableWidget.setItemDelegateForColumn(c, delegate)     
