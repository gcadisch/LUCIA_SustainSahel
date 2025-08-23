import traceback
import sys
import numpy as np

from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem
from PyQt5.QtWidgets import QMessageBox
from src.core.utils import qt_to_str, ModelValue

from src.modQt.MyTableWidgetDelegate import MyTableWidgetSpinBoxDelegate
from src.tabs.LutTableBase import LutTableBase, LuGenParameter
import src.choice.explanation_text as EXPLANATION_TEXT

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

VERTICAL_HEADER_TOOLTIP = ["Classes imported from land use map"]
HORIZONTAL_HEADER_TOOLTIP_REPLACE = "Select \"Checked\" if this LC can be replaced"

class LutGenCrops(LutTableBase):
    def __init__(self, mainWindow, lutName, parent=None):
        super(LutGenCrops, self).__init__(mainWindow, lutName, parent=None)
        self.setHeaderOffset(12)
        self.tabName = "lutgencropstab"

        self.addExplanationText("Land cover related inputs for the LUC generator", EXPLANATION_TEXT.INPUT_CROPS)

        self.parameterList = self.initParameters()

    def initParameters(self):
        # Please change the sequence here !!!!
#        [LANDCOVERID,ROTATIONMEMBER,TARGETAREA,
        [LANDCOVERID,CROP,TARGETAREA,
         CROPPREFERENCERANK,CONSECUTIVEYEARS,WEIGHTINGSOILS,
         WEIGHTINGSLOPE,WEIGHTINGDISTANCE,WEIGHTINGFIZZINESS,
         MAXSLOPE,MINELEVATION,MAXELEVATION] = list(range(0,12))

        # Don't change the sequence here !!!!
        landcoverID = LuGenParameter(columnIndex=LANDCOVERID  ,paraName = "landcoverID"  , header="Landcover ID", theRange=(0.0, 2.0),singleStepSize=1, decimals=0, toolTip="Index number in LU map", isDouble=False)
#        RotationMember = LuGenParameter(columnIndex=ROTATIONMEMBER  ,paraName = "RotationMember"  , header="Rotation\nmember?", theRange=(0.0, 1.0), toolTip="Not implemented", isDouble=False)
        Crop = LuGenParameter(columnIndex=CROP  ,paraName = "Crop"  , header="Crop\nmember?", theRange=(0.0, 1.0), toolTip="Not implemented", isDouble=False)
        targetArea = LuGenParameter(columnIndex=TARGETAREA  ,paraName = "targetArea"  , header="Target\narea", theRange=(0, 1), toolTip="Not implemented", isDouble=False)
        # soll die range der Landnutzungen bekommen und default oll die eigene LC drinnen stehem 1, 2, ..., n
        cropPreferenceRank = LuGenParameter(columnIndex=CROPPREFERENCERANK  ,paraName = "cropPreferenceRank"  , header="Crop\npreference\nrank", theRange=(1, 1), singleStepSize=1, toolTip="Please rank farmers' choice of Land uses", isDouble=False)
        consecutiveYears = LuGenParameter(columnIndex=CONSECUTIVEYEARS  ,paraName = "consecutiveYears"  , header="Consecutive\nyears", theRange=(0.0, 1.2), toolTip="Not active", isDouble=False)
        weightingSoils = LuGenParameter(columnIndex=WEIGHTINGSOILS  ,paraName = "weightingSoils"  , header="Weighting\nof soils", theRange=(0.0, 1.0), toolTip="Pls rank importance of soils for land use decisions\n0 = not relevant; 1 = most relevant", isDouble=False)
        weightingSlope = LuGenParameter(columnIndex=WEIGHTINGSLOPE  ,paraName = "weightingSlope"  , header="Weighting\nof slope", theRange=(0.0, 1.0), toolTip="Pls rank importance of slope for land use decisions\n0 = not relevant; 1 = most relevant", isDouble=False)
        weightingDistance = LuGenParameter(columnIndex=WEIGHTINGDISTANCE  ,paraName = "weightingDistance"  , header="Weighting\nof distance", theRange=(0.0, 1.0), toolTip="Pls rank importance of distance to villages for land use decisions\n0 = not relevant; 1 = most relevant", isDouble=False)
        weightingFizziness = LuGenParameter(columnIndex=WEIGHTINGFIZZINESS  ,paraName = "weightingFizziness"  , header="Weighting\nof uncertainty", theRange=(0.0, 1.0), toolTip="Pls rank importance of uncertainty in decision-making\n0 = not relevant; 1 = most relevant", isDouble=False)
        maxSlope = LuGenParameter(columnIndex=MAXSLOPE  ,paraName = "maxSlope"  , header="Max Slope\n[z / x]", theRange=(0.0, 100.0), singleStepSize=0.01, decimals=2,  toolTip="Maximum slope for this land use\nCan be > 1!", isDouble=False)
        minElevation = LuGenParameter(columnIndex=MINELEVATION  ,paraName = "minElevation"  , header="Min elevation\n[m asl]", theRange=(-200.0, 4000.0), singleStepSize=1, decimals=0, toolTip="Minimum elevation for this land use", isDouble=False)
        maxElevation = LuGenParameter(columnIndex=MAXELEVATION  ,paraName = "maxElevation"  , header="Max elevation\n[m asl]", theRange=(-200.0, 4000.0), singleStepSize=1, decimals=0, toolTip="Maximum elevation for this land use", isDouble=False)

        a_list = [val for val in locals().values() if isinstance(val, LuGenParameter)]
        sorted_list = sorted(a_list, key=lambda para: para.getColumnIndex())
        return sorted_list

# ['upper' if item.isupper() else 'lower' for item in 'Omg! paNCAkEs!!!' if item.isalpha()]
#     [ str(x.strip()) if x is not None else '' for x in row ]


    #
    # These were the original implementations of getHorizontalHeaderItem(), however,
    # it wasnt being called because it was indented incorrectly with tabs,

    # def getHorizontalHeaderItem(self, column):
    #     return '{}'.format(self.parameterList[column].getParaName())

    def getHorizontalHeaderItem(self, column):
        name = '{}'.format(qt_to_str(self.tableWidget.horizontalHeaderItem(column).data(Qt.DisplayRole)))
        name = ''.join(name.split())
        return name

    def getVerticalHeaderItem(self, row):
        name = qt_to_str(self.tableWidget.verticalHeaderItem(row).data(Qt.DisplayRole))
        name = ''.join(name.split())
        return name


    def generateLUT(self):
        lRow = []
        lColumn = []
        header_with_name = []
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()

        # generate a list with all parameter Names
        # this is for debug output inside the lut
        if self.mainWindow.lookUpFlag():
            header_with_name.append(unicode("None"))
            for column in range(columns):
                item =  self.tableWidget.horizontalHeaderItem(column)
                s = qt_to_str(item.data(Qt.DisplayRole))
                header_with_name.append(str(s))

            lRow.append(header_with_name)

        l = [str(k) for k in range(1, columns + 1)]
        l.insert(0, "-9")
        lRow.append(l)
        try:
            for r in range(rows):
                lColumn = []
                lColumn.append(str("{0}".format(r + 1)))
                for c in range(columns):
                    if r == (c - self.getHeaderOffset()):
#                         print("Diagonale in {}".format(__name__))
                        s = "-9999"
                    elif c > self.getHeaderOffset() - 1:
                        s = str(self.myGetData(r, c).replace(",", "."))
                        if s == "1":
                            s = r + 1
#                             print("s {}  r{} c{}".format(s, r, c))
                    else:
                        s = str(self.myGetData(r, c).replace(",", "."))
                    lColumn.append(s)
                lRow.append(lColumn)
                #
        except (IndexError)  as e:
            QMessageBox.information(self, "Invalid Data found", "The data you try to save is invalid ... \nRow {0}\nColumn: {1} is has error {2}".format( r, c, str(e)))
            return False
        try:
            num_array = np.array(lRow, dtype=unicode)
        except:
            for i in traceback.extract_tb(sys.exc_info()[-1]):
                print(i)
        fmt_str = str('%{0}s'.format(len(l)))
        np.savetxt( self.lutName, num_array, fmt=fmt_str )
        return True


    def restore(self):
        super(LutGenCrops, self).restore()
        self.disableDiagonals()
        self.dirty = False

    def disableDiagonals(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        for r in range(rows):
            for c in range(columns):
                if r == (c - self.getHeaderOffset()):
                    item = self.tableWidget.item(r, c)
                    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsTristate)
#                     item.setCheckState(Qt.Checked)
                    item.setBackground(Qt.gray)
                    item.setData(Qt.DisplayRole, ModelValue("{}".format("None")))
                    item.setData(Qt.CheckStateRole, ModelValue("{}".format(1)))


    def setHeaderOffset(self, offset):
        self.headerOffset = offset

    def getHeaderOffset(self):
        return self.headerOffset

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

    @pyqtSlot(QModelIndex, QModelIndex)
    def update_horizontal_header(self, index_one, index_two):
        if index_one.column() == 0:
            header_list = []
            for h in range(self.tableWidget.columnCount()): # I take the  old range
                header_string = qt_to_str(self.tableWidget.horizontalHeaderItem(h).data(Qt.DisplayRole))
                header_list.append(header_string)

            if (index_one.row() + self.getHeaderOffset() + 1 ) > self.tableWidget.columnCount():
                s = "Can {}\nreplace\nthis LU?".format(qt_to_str(index_one.data()))
                header_list.append(s)

            self.setMyColumnCount(len(header_list), header_list)

    def mySetData(self, row, column, data):
        item = self.tableWidget.item(row, column)
        if column > self.getHeaderOffset() - 1:
            if data  == "1":
                item.setCheckState(Qt.Checked)
            else:
                item.setCheckState(Qt.Unchecked)
        elif row == (column - self.getHeaderOffset()):
            item.setCheckState(Qt.Unchecked)

        elif column == 0:
            item.setData(Qt.DisplayRole, ModelValue("{}".format(row+1)))
        else:
            item.setData(Qt.DisplayRole, ModelValue(qt_to_str(data)))

    def getToolTipList(self, orientation):
        if orientation == "vertical":
            return VERTICAL_HEADER_TOOLTIP
        elif orientation == "horizontal":
            a_list = ["{}\nRange:{}".format(parameter.getToolTip(), parameter.getRange()) for parameter in self.parameterList]
            a_list.append(HORIZONTAL_HEADER_TOOLTIP_REPLACE)
            return a_list

    def initColumns(self, _H_headerList):
        horizontal_headerList = [None]*len(self.parameterList)

        for parameter in self.parameterList:
            horizontal_headerList[parameter.getColumnIndex()] =  parameter.getHeader()

        for l in _H_headerList:
            horizontal_headerList.append("Can {}\nreplace\nthis LU?".format(l))

        self.setMyColumnCount(len(horizontal_headerList), horizontal_headerList)

    def initRows(self, _V_headerList):
        if _V_headerList:
            self.setMyRowCount(len(_V_headerList), _V_headerList)

        if self.tableWidget.rowCount() != 0:
            for p in self.parameterList:
                if p.getParaName() == 'cropPreferenceRank':
                    the_range = (1, self.tableWidget.rowCount())
                    p.setRange(the_range)


    #save and generate luts
    def myGetData(self, row, column):
        if column > self.getHeaderOffset() - 1:
            data = qt_to_str(self.tableWidget.item(row, column).data(Qt.CheckStateRole))
            if data == "2":
                data = "1"
            else:
                data = "0"
            return data
        else:
            return super(LutGenCrops, self).myGetData(row, column)

    def configureTableCell(self):
        rows = self.tableWidget.rowCount()
        columns = self.tableWidget.columnCount()
        for r in range(rows):
            for c in range(columns):
                if c > self.getHeaderOffset() - 1:
                    item = self.tableWidget.item(r, c)
                    item.setFlags(Qt.ItemIsEnabled| Qt.ItemIsUserCheckable| Qt.ItemIsSelectable)
                    item.setCheckState(Qt.Unchecked)
                elif c == 0:
                    item = self.tableWidget.item(r, c)
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setData(Qt.DisplayRole, ModelValue("{}".format(r+1)))
                else:
                     delegate = MyTableWidgetSpinBoxDelegate(self.parameterList[c], self)
                     self.tableWidget.setItemDelegateForColumn(c, delegate)

