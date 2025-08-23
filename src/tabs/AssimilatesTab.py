'''
Created on 23.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView
from PyQt5.QtGui import QColor, QPen
from PyQt5.Qt import Qt
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
import sys

from src.core.DebugOutput import DebugAndLog
from src.styles.MyColors import MyColors
from src.qwtClasses.MyQwtPlot import MyXYPlot
from src.qwtClasses.MyQwtPlotCurve import MyQwtPlotCurve
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.utils import qt_to_float, qt_to_str, qt_to_unicode
from . import ui_AssimilatesTab

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str




class AssimilatesTab(QWidget, ui_AssimilatesTab.Ui_AssimilatesTab):
    '''
    classdocs
    '''
    def __init__(self, landuseModel, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(AssimilatesTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "assimilates.lut"
        # key should be greater then value
        self.dependencyDict = {LC.ASSIMILATESROOTD1: ["lt", LC.ASSIMILATESROOTD2],
                               LC.ASSIMILATESROOTD2: ["gt", LC.ASSIMILATESROOTD1],
                               LC.ASSIMILATESLEAFD1: ["lt", LC.ASSIMILATESLEAFD2],
                               LC.ASSIMILATESLEAFD2: ["gt", LC.ASSIMILATESLEAFD1],
                               LC.ASSIMILATESHARVESTD1: ["lt", LC.ASSIMILATESHARVESTD2],
                               LC.ASSIMILATESHARVESTD2: ["gt", LC.ASSIMILATESHARVESTD1],
                               LC.ASSIMILATESAMDD1: ["lt", LC.ASSIMILATESAMDD2],
                               LC.ASSIMILATESAMDD2: ["gt", LC.ASSIMILATESAMDD1],
                               LC.ASSIMILATESSLAD1: ["lt", LC.ASSIMILATESSLAD2],
                               LC.ASSIMILATESSLAD2: ["gt", LC.ASSIMILATESSLAD1],

                               LC.NPKNITROGENLEAF_D1: ["lt", LC.NPKNITROGENLEAF_D2],
                               LC.NPKNITROGENLEAF_D2: ["gt", LC.NPKNITROGENLEAF_D1],
                               LC.NPKNITROGENROOT_D1: ["lt", LC.NPKNITROGENROOT_D2],
                               LC.NPKNITROGENROOT_D2: ["gt", LC.NPKNITROGENROOT_D1],
                               LC.NPKNITROGENSTEM_D1: ["lt", LC.NPKNITROGENSTEM_D2],
                               LC.NPKNITROGENSTEM_D2: ["gt", LC.NPKNITROGENSTEM_D1],
                               LC.NPKNITROGENFRUIT_D1: ["lt", LC.NPKNITROGENFRUIT_D2],
                               LC.NPKNITROGENFRUIT_D2: ["gt", LC.NPKNITROGENFRUIT_D1],
                               LC.NPKPHOSPHORUSLEAF_D1: ["lt", LC.NPKPHOSPHORUSLEAF_D2],
                               LC.NPKPHOSPHORUSLEAF_D2: ["gt", LC.NPKPHOSPHORUSLEAF_D1],
                               LC.NPKPHOSPHORUSROOT_D1: ["lt", LC.NPKPHOSPHORUSROOT_D2],
                               LC.NPKPHOSPHORUSROOT_D2: ["gt", LC.NPKPHOSPHORUSROOT_D1],
                               LC.NPKPHOSPHORUSSTEM_D1: ["lt", LC.NPKPHOSPHORUSSTEM_D2],
                               LC.NPKPHOSPHORUSSTEM_D2: ["gt", LC.NPKPHOSPHORUSSTEM_D1],
                               LC.NPKPHOSPHORUSFRUIT_D1: ["lt", LC.NPKPHOSPHORUSFRUIT_D2],
                               LC.NPKPHOSPHORUSFRUIT_D2: ["gt", LC.NPKPHOSPHORUSFRUIT_D1],
                               LC.NPKPOTASSIUMLEAF_D1: ["lt", LC.NPKPOTASSIUMLEAF_D2],
                               LC.NPKPOTASSIUMLEAF_D2: ["gt", LC.NPKPOTASSIUMLEAF_D1],
                               LC.NPKPOTASSIUMROOT_D1: ["lt", LC.NPKPOTASSIUMROOT_D2],
                               LC.NPKPOTASSIUMROOT_D2: ["gt", LC.NPKPOTASSIUMROOT_D1],
                               LC.NPKPOTASSIUMSTEM_D1: ["lt", LC.NPKPOTASSIUMSTEM_D2],
                               LC.NPKPOTASSIUMSTEM_D2: ["gt", LC.NPKPOTASSIUMSTEM_D1],
                               LC.NPKPOTASSIUMFRUIT_D1: ["lt", LC.NPKPOTASSIUMFRUIT_D2],
                               LC.NPKPOTASSIUMFRUIT_D2: ["gt", LC.NPKPOTASSIUMFRUIT_D1]}

        self.parent = mainWindow
        self.dirty = False
        self.plot = MyXYPlot("", "Development stage", "Allocation")
        self.plot.setAxisScale(1, 0.0, 2.0, 1)
        self.rootBrown = MyColors().rootBrown
        self.leafGreen = MyColors().leafGreen
        self.harvestRed = MyColors().harvestRed
        self.plot.hide()
#        self.groupBox.layout().addWidget(self.plot)
        listCurves = [MyQwtPlotCurve("Root"), MyQwtPlotCurve("Leaf"), MyQwtPlotCurve("Harvest"), MyQwtPlotCurve("")]
        colors = [self.rootBrown, self.leafGreen, self.harvestRed, QColor(0,0,0)]
        for i, curve in enumerate(listCurves):
            curve.attach(self.plot)
            curve.setAxes(1, 2)
            color = colors[i]
            color.setAlpha(255)
            curve.setPen(QPen(color))
        self.landuseModel = landuseModel
        self.landuseModel.setAssimilatesTab(self)
        self.tableViewAssimilates.setModel(landuseModel)
        self.tableViewAssimilates.horizontalHeader().resizeSections(QHeaderView.Custom)
        self.tableViewAssimilates.setAlternatingRowColors(True)

        self.tableViewAssimilates.clicked.connect(self.showGraph)
        self.setLabelText()

    def getDependencyDict(self):
        return self.dependencyDict

    def setLabelText(self, fontSize=1):
        self.groupBox.setTitle("Partitioning of assimilates")
        self.label.setText("Please define allocation of assimilates to different plant organs - roots, leaves, stems and harvestables (fruits and tubers) - for different development stages.\n"
                           "LUCIA asks for two cardinal points per parameter, representing two development stages (D1, D2) and their respective allocation values (P1, P2).\n"
                           "Development stage 0 stands for germination, 1 for flowering and 2 for maturity.\n"
                           "Values between D1 and D2 are linearly interpolated. Below D1 and above D2 values are kept constant up to D=0 and D=2, respectively.\n"
                           "Within the shoot, leaf, harvestables and stems (calculated) add up to 1. Root and shoot ratio add up to 1, too. \n"
                           "Two-point parameterisation is also applied for parameters AMD and SLA.\n")

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]


        model = self.tableViewAssimilates.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.ASSIMILATES_START, LC.ASSIMILATES_STOP + 1)))

        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1

        fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()

            # generate a list with all parameter Names
            # this is for debug output inside the lut
            if self.parent.lookUpFlag():
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(unicode(dictModelAttr[a_list[column]][1]))
                value_list.append(header_with_name)

                for i in header_with_name:
                    if len(i) > format_count:
                        format_count = len(i)


            # write column number
            header_list.append(unicode("-9"))
            for cIndex, column in enumerate(columnRange):
                header_list.append(unicode(cIndex + 1))

            value_list.append(header_list)
            for i in header_list:
                    if len(i) > format_count:
                        format_count = len(i)


            # write values
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))

                for column in columnRange:
                    new_row_list.append(qt_to_unicode( objectList[row].getAllModelAttributes()[a_list[column]][2] ))

                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)


        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))

            if len(sensi_list) > 0:
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1

                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)


        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False

        return lookUpTablesCreated

    def resizeColumns(self):
        self.tableViewAssimilates.resizeColumnsToContents()
        self.tableViewAssimilates.horizontalHeader().resizeSections(QHeaderView.ResizeToContents)

        self.tableViewAssimilates.horizontalHeader().resizeSections(QHeaderView.Custom)

    def showGraph(self, index=None):
        p1LeafIndex = index.model().index(index.row(), LC.ASSIMILATESLEAFP1)
        p1Leaf = qt_to_float(p1LeafIndex.data(Qt.DisplayRole))
        p1HarvestIndex = index.model().index(index.row(), LC.ASSIMILATESHARVESTP1)
        p1Harvest = qt_to_float(p1HarvestIndex.data(Qt.DisplayRole))
        p2LeafIndex = index.model().index(index.row(), LC.ASSIMILATESLEAFP2)
        p2Leaf = qt_to_float(p2LeafIndex.data(Qt.DisplayRole))
        p2HarvestIndex = index.model().index(index.row(), LC.ASSIMILATESHARVESTP2)
        p2Harvest = qt_to_float(p2HarvestIndex.data(Qt.DisplayRole))

#        if (p1Leaf + p1Harvest) > 1 or (p2Leaf + p2Harvest) > 1:
#            QMessageBox.warning(self, "Error", "sdfdfs")
#            index.model().setData(p1LeafIndex, ModelValue(p1Leaf) ,Qt.EditRole)
#            index.model().setData(p1HarvestIndex, ModelValue(p1Harvest) ,Qt.EditRole)
#            index.model().setData(p2LeafIndex, ModelValue(p2Leaf) ,Qt.EditRole)
#            index.model().setData(p2HarvestIndex ,ModelValue(p2Harvest) ,Qt.EditRole)
#            return

        titel = qt_to_str( index.model().index(index.row(), LC.NAME).data(Qt.DisplayRole) )
        self.plot.setTitle(titel)
        self.plot.show()
        # holds the X-Y koordiantes of all four curves
        listValuesCurvesX = []
        listValuesCurvesY = []
        # holdes the X-Y koordinates of the root-curve
        listXRoot = []
        listYRoot = []
        for columns in range(LC.ASSIMILATESROOTD1, LC.ASSIMILATESROOTP2, 2):
            c = columns
            tabelValueX = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            listXRoot.append(tabelValueX)
            c +=1
            tabelValueY = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            listYRoot.append(tabelValueY * (-1))
        listValuesCurvesX.append(listXRoot)
        listValuesCurvesY.append(listYRoot)

        # holdes the X-Y koordinates of the leaf-curve
        listXLeaf = []
        listYLeaf = []
        i = 0
        for columns in range(LC.ASSIMILATESLEAFD1, LC.ASSIMILATESLEAFP2, 2):
            c = columns
            tabelValueX = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            listXLeaf.append(tabelValueX)
            c +=1
            tabelValueY = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            pLeaf = tabelValueY * (1 + listYRoot[i])
            i += 1
            listYLeaf.append(pLeaf)
        listValuesCurvesX.append(listXLeaf)
        listValuesCurvesY.append(listYLeaf)

        # holdes the X-Y koordinates of the harvest-curve
        listXHarvest = []
        listYHarvest = []
        i = 0
        for columns in range(LC.ASSIMILATESHARVESTD1, LC.ASSIMILATESHARVESTP2, 2):
            c = columns
            tabelValueX = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            listXHarvest.append(tabelValueX)
            c +=1
            tabelValueY = qt_to_float( index.model().index(index.row(), c).data(Qt.DisplayRole) )
            pHarvest = tabelValueY * (1 + listYRoot[i])
            i += 1
            listYHarvest.append(pHarvest)
        listValuesCurvesX.append(listXHarvest)
        listValuesCurvesY.append(listYHarvest)


#        # holdes the X-Y koordinates of the stem-curve
#        listXStem = []
#        listYStem = []
#        x1 =
#        listXStem.append(0)
#        listYStem.append(0)
#        listValuesCurvesX.append(listXStem)
#        listValuesCurvesY.append(listYStem)
#
#
        listValuesCurvesX.append([0,0])
        listValuesCurvesY.append([0,0])
        # iterrate over all curves and generate list of x and y values for
        # each curve and pass it to plot
        x, y = [], []
        listCurves = self.plot.itemList()
        curveIndex = 0
        lengthList = len(listValuesCurvesY)
        for i in range(0, lengthList):
            x, y = [], []
            # Startpoint
            x.append(0)
            y.append(listValuesCurvesY[i][0])

            # point 1
            x.append(listValuesCurvesX[i][0])
            y.append(listValuesCurvesY[i][0])

            # point 2
            x.append(listValuesCurvesX[i][1])
            y.append(listValuesCurvesY[i][1])

            # Endpoint
            x.append(2)
            y.append(listValuesCurvesY[i][1])

            listCurves[curveIndex].setData(x, y)
            curveIndex += 1

        self.plot.replot()
        self.plot.setFocus()
#        self.plot.setWindowFlags(Qt.WindowStaysOnTopHint)

    def isDirty(self):
        return self.dirty

    def saveMe(self):
        self.dirty = False
        return True

    def setDelegate(self, landuseDelegate):
        self.tableViewAssimilates.setItemDelegate(landuseDelegate)

        for id in range(LC.WHOLE_COUNT):
            if id < LC.ASSIMILATES_START or id > LC.ASSIMILATES_STOP:
                self.tableViewAssimilates.hideColumn(id)
#         self.resizeColumns()