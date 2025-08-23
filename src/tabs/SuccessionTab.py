from __future__ import unicode_literals

import math
import numpy
from PyQt5.QtWidgets import QWidget, QHeaderView
from PyQt5.QtCore import QModelIndex
from PyQt5.Qt import Qt
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.DebugOutput import DebugAndLog
from src.core.utils import qt_to_unicode, qt_to_str, qt_to_int, qt_to_float, ModelValue
from . import ui_SuccessionTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class SuccessionTab(QWidget, ui_SuccessionTab.Ui_SuccessionTab):

    def __init__(self, landuseModel, mainWindow, parent=None):
        super(SuccessionTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "succession.lut"
        self.landuseModel = landuseModel
        self.parent = mainWindow

        self.dirty = False

        for view in self.tableViewEstimation, self.tableViewSuccession:
            view.setModel(landuseModel)
            view.horizontalHeader().resizeSections(QHeaderView.Custom)
            view.setAlternatingRowColors(True)

########## SCROLLING AND SELECT
        self.tableViewSuccession.verticalScrollBar().valueChanged.connect(self.syncScrollBar)
        self.tableViewEstimation.verticalScrollBar().valueChanged.connect(self.syncScrollBar)

        self.tableViewEstimation.verticalHeader().sectionClicked.connect(self.selectParaRow)
        self.tableViewSuccession.verticalHeader().sectionClicked.connect(self.selectObjectRow)

        self.tableViewEstimation.clicked.connect(self.selectParaRow)
        self.tableViewSuccession.clicked.connect(self.selectObjectRow)
        self.landuseModel.calculateBioMass.connect(self.calculateBioMass)


########## SCROLLING AND SELECT

    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]

        model = self.tableViewSuccession.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.append(LC.PARA_PLANTINGDENS)
        a_list.extend(list(range(LC.SUCCESSION_START, LC.SUCCESSION_STOP + 1)))

        columnRange = range(len(a_list))

        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1

        fileName = str(self.parent.getScenarioPath()) + "/" + \
            GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut

        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()

            # generate a list with all parameter Names
            # this is for debug output inside the lut
            if self.parent.lookUpFlag():
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(
                        unicode(dictModelAttr[a_list[column]][1]))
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
                    if self.tableViewSuccession.isRowHidden(row):
                        new_row_list.append(unicode(0))
                    else:
                        new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))
  #################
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
                        break
                lookUpTablesCreated = generateAndManipulate_LUT(
                    fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False

        return lookUpTablesCreated

    def resizeColumns(self):
        for view in self.tableViewEstimation, self.tableViewSuccession:
            view.resizeColumnsToContents()
            view.horizontalHeader().resizeSections(QHeaderView.Custom)

    def syncScrollBar(self, i):
        self.tableViewEstimation.verticalScrollBar().setValue(i)
        self.tableViewSuccession.verticalScrollBar().setValue(i)

    def selectParaRow(self, m):
        if isinstance(m, QModelIndex):
            i = m.row()
        elif isinstance(m, int):
            i = m
        self.tableViewSuccession.selectRow(i)

    def selectObjectRow(self, m):
        if isinstance(m, QModelIndex):
            i = m.row()
        elif isinstance(m, int):
            i = m
        self.tableViewEstimation.selectRow(i)

    def isDirty(self):
        return self.dirty

    def setDelegate(self, landuseDelegate):
        for id in range(LC.WHOLE_COUNT):
            if id < LC.SUCCESSION_START or id > LC.SUCCESSION_STOP:
                self.tableViewSuccession.hideColumn(id)

        for id in range(LC.WHOLE_COUNT):
            if id < LC.ESTIMATION_START or id > LC.ESTIMATION_STOP:
                self.tableViewEstimation.hideColumn(id)

        for id in range(LC.WHOLE_COUNT):
            if id == LC.PARA_PLANTINGDENS:
                self.tableViewEstimation.showColumn(id)

        for view in self.tableViewEstimation, self.tableViewSuccession:
            view.setItemDelegate(landuseDelegate)

#         self.resizeColumns()
#         self.tableViewEstimation.setColumnHidden(LC.PARA_LAIMAX, False)

        landuseDelegate.estimationValueChanged.connect(self.calculateBioMass)
        self.hideUncheckedRows()

    def calculateBioMass(self, modelIndex):
        # self.landuseModel.mask_calculatebiomass_signal = True
        self.doCalculateBioMass(modelIndex)
        # self.landuseModel.mask_calculatebiomass_signal = False

    def doCalculateBioMass(self, modelIndex):

        a = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.CANOPYAVALUESTEMALLOMETRY).data(Qt.DisplayRole) )
        b = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.CANOPYBVALUESTEMALLOMETRY).data(Qt.DisplayRole) )
        
        est_A_Index = self.landuseModel.index(
            modelIndex.row(), LC.ESTIMATION_A)
        est_B_Index = self.landuseModel.index(
            modelIndex.row(), LC.ESTIMATION_B)

        self.landuseModel.setData(est_A_Index, a, Qt.EditRole)
        self.landuseModel.setData(est_B_Index, b, Qt.EditRole)

        targetIndex = self.landuseModel.index(modelIndex.row(), LC.SUCCESSIONW)
        w = None
        self.dropDownText = qt_to_str(self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_DROPDOWN).data(Qt.DisplayRole))
        if self.dropDownText == "Destructive":
            w = self.landuseModel.index(
                modelIndex.row(), LC.ESTIMATION_W).data(Qt.DisplayRole)
        elif self.dropDownText == "Allometric":
            dbh = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_DBH).data(Qt.DisplayRole) )
            #a = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.CANOPYAVALUESTEMALLOMETRY).data(Qt.DisplayRole) )
            #b = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.CANOPYBVALUESTEMALLOMETRY).data(Qt.DisplayRole) )
            plantingDensity = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.PARA_PLANTINGDENS).data(Qt.DisplayRole) )
            self.shootRatio = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_SHOOTRATIO).data(Qt.DisplayRole) )
            w = self.allometrie(dbh, a, b, plantingDensity, self.shootRatio)
            
        elif self.dropDownText == "Gompertz":
            maxBio = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_MAXBIO).data(Qt.DisplayRole) )
            # initalWeight = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_INITAL_WEIGHT).data(Qt.DisplayRole) )
            mikro = qt_to_float( self.landuseModel.index( modelIndex.row(), LC.ESTIMATION_MIKRO_ZERO).data(Qt.DisplayRole) )
            standAge = qt_to_float( self.landuseModel.index( modelIndex.row(), LC.ESTIMATION_STAND_AGE).data(Qt.DisplayRole) )
            d = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_D).data(Qt.DisplayRole) )
            w = self.gompertz(maxBio, mikro, standAge, d)
        elif self.dropDownText == "Plateau":
            age = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_STAND_AGE).data(Qt.DisplayRole) )
            maxBio = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_MAXBIO).data(Qt.DisplayRole) )
            expo = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.ESTIMATION_EXPON_K).data(Qt.DisplayRole) )
            w = self.plateau(age, maxBio, expo)
        if w:
            w = float(w)
            wTmp = round(qt_to_float(w), 2)
            self.landuseModel.setData(targetIndex, ModelValue(wTmp), Qt.EditRole)
            self.wlv_Wso_Wrt_Wst_Lai(w, modelIndex)


    def wlv_Wso_Wrt_Wst_Lai(self, w, modelIndex):
        # wTmp = qt_to_float(w)
        # if wTmp > 0:
# # This will lead to underestimation of wrt for small w (below ~5Mg/ha)            
            # wTmp1 = math.log10(wTmp / 1000)
        # else:
            # wTmp1 = 0
        rootP1 = qt_to_float( self.landuseModel.index( modelIndex.row(), LC.ASSIMILATESROOTP1).data(Qt.DisplayRole) )
        leavesD1 = qt_to_float( self.landuseModel.index( modelIndex.row(), LC.ASSIMILATESLEAFD1).data(Qt.DisplayRole) )
#         laiMax = qt_to_float( self.landuseModel.index(modelIndex.row(), LC.PARA_LAIMAX).data(Qt.DisplayRole) )
        if self.dropDownText == "Allometric":
            wrt = w * (1 - self.shootRatio)
        else:
            # wrt = max(0, w * (-0.0139 * wTmp1 * wTmp1 + 0.0501 * wTmp1 + 0.3052))
            # Yielding root ratio of 63% at 0.1Mg/ha biomass, decreasing to 22% at 400Mg/ha
            wrt = max(0, 0.47 * w ** 0.87)
            wshoot = w - wrt
# Needs improvement as Wlv can be unrealistically high compared to Wst
        # wlv = max(0, min(7., w * (0.0084 * wTmp1 * wTmp1 - 0.1366 * wTmp1 + 0.4864)))
        wlv = min(0.8 * wshoot, 7. * (1 - math.exp(-0.9 * wshoot)))
        wst = max(0, w - wlv - wrt)
#         laiIni = 0.003 + laiMax * (1 - math.exp((-0.002*wlv*laiMax)))

        self.landuseModel.setData(self.landuseModel.index(
            modelIndex.row(), LC.SUCCESSIONWLV), ModelValue(round(wlv, 2)), Qt.EditRole)
        self.landuseModel.setData(self.landuseModel.index(
            modelIndex.row(), LC.SUCCESSIONWRT), ModelValue(round(wrt, 2)), Qt.EditRole)
        self.landuseModel.setData(self.landuseModel.index(
            modelIndex.row(), LC.SUCCESSIONWST), ModelValue(round(wst, 2)), Qt.EditRole)
#         self.landuseModel.setData(self.landuseModel.index(modelIndex.row(), LC.SUCCESSIONLAIINITIAL), ModelValue(round(laiIni, 2)) , Qt.EditRole)

    def saveMe(self):
        self.dirty = False
        return True

    def allometrie(self, dbh, a, b, plantingDensity, shootRatio):
        if self.shootRatio != 0:
            return ModelValue(min(800, (a * dbh**b) / 10**3 * (plantingDensity / self.shootRatio)))
        else:
            return ModelValue(0)

    def plateau(self, age, maxBio, expo):
        return ModelValue(maxBio * (1 - math.exp(-expo * age)))

    def gompertz(self, maxBio, mikro, standAge, d):
        if d != 0:
            return ModelValue(maxBio * math.exp(-d * math.exp(-mikro * standAge)))
        else:
            return ModelValue(0)

    def disableEstimationRow(self, modelIndex, estimationTyp):
        self.calculateBioMass(modelIndex)

        
    
    def hideUncheckedRows(self):
        self.setDisabled(True)
        for row_num in range(self.landuseModel.rowCount()):
            #print('xxx'*30, 'row is:', row_num)
            checkBoxValue = qt_to_int( self.landuseModel.index(row_num, LC.FLAGEXISTINGVEGETATION).data(Qt.CheckStateRole) )
            for tableView in self.tableViewEstimation, self.tableViewSuccession:
                if checkBoxValue == 0:
                    tableView.hideRow(row_num)
                else:
                    self.setDisabled(False)
                    tableView.showRow(row_num)

            if not checkBoxValue == 0:
                allo_a = qt_to_float( self.landuseModel.index( row_num, LC.CANOPYAVALUESTEMALLOMETRY).data(Qt.DisplayRole) )
                allo_b = qt_to_float( self.landuseModel.index( row_num, LC.CANOPYBVALUESTEMALLOMETRY).data(Qt.DisplayRole) )

                est_A_Index = self.landuseModel.index(row_num, LC.ESTIMATION_A)
                est_B_Index = self.landuseModel.index(row_num, LC.ESTIMATION_B)

                self.landuseModel.setData(est_A_Index, allo_a, Qt.EditRole)
                self.landuseModel.setData(est_B_Index, allo_b, Qt.EditRole)
                #print('set values successfully')
