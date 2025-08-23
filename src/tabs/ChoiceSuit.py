import os

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem

from pcraster import pcr2numpy, readmap
from numpy import nan, nanmax, nanmin

from src.tabs.LutTableBase import LutTableBase, LuGenParameter
from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate
import src.choice.explanation_text as EXPLANATION_TEXT
from src.core.utils import qt_to_str, ModelValue

VERTICAL_HEADER_TOOLTIP = ["Class imported from land use map"]
HORIZONTAL_HEADER_TOOLTIP = ["ChoiceSuit horizontal header tooltip"]

class ChoiceSuit(LutTableBase):
    def __init__(self, mainWindow, lutName, parent = None):
        super(ChoiceSuit, self).__init__(mainWindow, lutName, parent = None)
        self.tabName = "choicesuit"
        self.addExplanationText("Land suitability information", EXPLANATION_TEXT.CHOICE_SUIT)

        self.maps_path = str(mainWindow.currentMapsPath.absolutePath())
        self.initParameters()

#        self.parameterList = self.initParameters()

    def initParameters(self):
        # should be the same in maptab tab
        full_slopes_path = os.path.abspath(os.path.join(self.maps_path, 'dem_slope.map'))
        if not os.path.exists(full_slopes_path):
            print('DEM slope file "' + full_slopes_path + '" does not exist!')
            print('Using 0 and 100 % for minimum and maximum slopes respectively')
            self.min_slope = 0.0
            self.max_slope = 5.0
        else:
            self.min_slope = nanmin(pcr2numpy(readmap(full_slopes_path), nan))
            self.max_slope = nanmax(pcr2numpy(readmap(full_slopes_path), nan))

#        print('min and max slopes are:', self.min_slope, self.max_slope)

        # Please change the sequence here !!!!
        [MINELEVATION, MAXELEVATION, MAXSLOPE,
         MINSOILDEPTH, MAXSANDCONTENTSSUBSOIL, MAXCLAYCONTENTSSUBSOIL,
         MINCORGINTOPSOIL] = list(range(0, 7))

        #insert index from above in this list to have the column not editable
        self.non_editable_columns = []
        # Don't change the sequence here, but above !!!!
        MinElevation = LuGenParameter(paraName = "MinElevation", columnIndex = MINELEVATION, header = "Min elevation\n[m asl]",theRange=(-200.0, 5000.0),singleStepSize=1, decimals=0, toolTip="Minimum altitude above sea-level for this land use", isDouble=False)
        MaxElevation = LuGenParameter(paraName = "MaxElevation", columnIndex = MAXELEVATION, header = "Max elevation\n[m asl]",theRange=(-200.0, 5000.0),singleStepSize=1, decimals=0, toolTip="Maximum altitude above sea-level for this land use", isDouble=False)
        MaxSlope = LuGenParameter(paraName = "MaxSlope", columnIndex = MAXSLOPE, header = "Max slope\n[dec %]",theRange=(self.min_slope, self.max_slope),singleStepSize=0.1, decimals=2, toolTip="Maximum slope gradient for cultivation", isDouble=False)
        MinSoilDepth = LuGenParameter(paraName = "MinSoilDepth", columnIndex = MINSOILDEPTH, header = "Min soil depth\n[cm]",theRange=(0.0, 150.0),singleStepSize=1, decimals=0, toolTip="Minimum soil depth required as rooting space", isDouble=False)
        MaxSandContentsSubsoil = LuGenParameter(paraName = "MaxSandContentsSubsoil", columnIndex = MAXSANDCONTENTSSUBSOIL, header = "Max sand contents\nsubsoil [dec %]",theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Maximum tolerable sand contents for cultivation", isDouble=False)
        MaxClayContentsSubsoil = LuGenParameter(paraName = "MaxClayContentsSubsoil", columnIndex = MAXCLAYCONTENTSSUBSOIL, header = "Max clay contents\nsubsoil [dec %]",theRange=(0.0, 1.0),singleStepSize=0.01, decimals=2, toolTip="Maximum tolerable clay contents for cultivation", isDouble=False)
        MinCorgInTopsoil = LuGenParameter(paraName = "MinCorgInTopsoil", columnIndex = MINCORGINTOPSOIL, header = "Min Corg\nin topsoil[%]", theRange=(0.0, 10.0),singleStepSize=0.01, decimals=2, toolTip="Mimimum required soil organic carbon contents for cultivation", isDouble=False)

        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
#        print('MaxSlope range:', MaxSlope.getRange()[0], MaxSlope.getRange()[1])
        self.parameterList = sorted_list # I need it here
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

            self.tableWidget.verticalHeaderItem(index_one.row()).setData(Qt.DisplayRole, ModelValue(qt_to_str(index_one.data())))

    def getHorizontalHeaderItem(self, column):
        return '{}'.format(self.parameterList[column].getParaName())

    def getVerticalHeaderItem(self, row):
        name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
        name = ''.join(name.split())
        return name

    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP
        elif orientation == "horizontal":
            a_list = ["{}\nRange:{}".format(parameter.getToolTip(), parameter.getRange()) for parameter in self.parameterList]
            return a_list

    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
#        import pdb
#        pdb.set_trace()
        for r in range(rows):
            for c in range(columns):
                item = self.tableWidget.item(r, c)

                if c in self.non_editable_columns:
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setData(Qt.DisplayRole, ModelValue("{}".format(r+1)))
                else:
                     delegate = MyTableWidgetSpinBoxDelegate(self.parameterList[c], self)
                     self.tableWidget.setItemDelegateForColumn(c, delegate)

                     try:
                         pre_data_val = float(self.myGetData(r, c))
                     except:
                        pre_data_val = -9999.0

                     if pre_data_val != -9999.0:
                         curr_min_val = float(self.parameterList[c].getRange()[0])
                         curr_max_val = float(self.parameterList[c].getRange()[1])

                         if pre_data_val < curr_min_val:
                             item.setData(Qt.DisplayRole, ModelValue("{}".format(curr_min_val)))

                         elif pre_data_val > curr_max_val:
                             item.setData(Qt.DisplayRole, ModelValue("{}".format(curr_max_val)))