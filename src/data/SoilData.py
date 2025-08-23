"""
Created on 11.01.2010

@author: jequit
"""
from __future__ import unicode_literals

import sys

from PyQt5.QtWidgets import QMessageBox, QWidget
from src.core.utils import qt_to_str


from src.data.ModelAttribute import ModelAttribut
from src.core.DebugOutput import DebugAndLog
from src.data.PedoTransfer import calculatePedoTransferH1, calculatePedoTransferH2

#    Include the const variables from Landuse to select the
#    variable with LC.CONST_NAME
#    LC means Landuse Const
import src.globals.soil as SC
from src.core.utils import qt_to_str, qt_to_int, qt_to_float, ModelValue

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class SoilData(object):
    """
    classdocs
    """

    def __init__(self, id, name, dictParameter):

        self._dictParameter = {}
        self._dictParameter = dictParameter

        self._parameterList = []
        self.errorString = "Error could not be specified"

        # Parameter
        self.initPara()

        self.flag_init_pedo_index = True

        if not len(self._dictParameter) <= 0:
            tmpParams = {}
            tmpParams = self.__dict__
            dictTmp = {}
            for i in tmpParams:
                if isinstance(tmpParams[i], ModelAttribut):
                    dictTmp[tmpParams[i].getIdentifier()] = tmpParams[i]

            for k, v in self._dictParameter.items():
                if str(k) in dictTmp:
                    dictTmp[str(k)].setValue(v)

        self.name = ModelAttribut(SC.NAME, "s", "Soil\nUnit", "name")
        self.name.setValue(name)

        self.id = ModelAttribut(SC.ID, "i", "Soil\nID", "id")
        self.id.setValue(id)

        self.setVariationLists()

        all = self.__dict__
        for i in all:
            if isinstance(all[i], ModelAttribut):
                self._parameterList.append(all[i])

        # be sure call this function after you
        # generate the paraList cause the pedoValues
        # should not be saved
        self.initPedotransferValues()
        self.allModelAttribut = self.allDict()
        self.calculatePedroTransferValues(None)
        self.setToolTipsEditorConfig()

    #         Soil tab:

    #        Nmin top,
    #        Nmin sub,
    #        PBray top,
    #        PBray sub

    def setVariationLists(self):
        self.paraDensityFactorTop.setVariationList(["True", "soil.lut", "soil"])
        self.paraDensityFactorSub.setVariationList(["True", "soil.lut", "soil"])
        self.paraCorgTop.setVariationList(["True", "soil.lut", "soil"])
        self.paraCorgSub.setVariationList(["True", "soil.lut", "soil"])
        self.paraNminTop.setVariationList(["True", "soil.lut", "soil"])
        self.paraNminSub.setVariationList(["True", "soil.lut", "soil"])
        self.paraPbrayTop.setVariationList(["True", "soil.lut", "soil"])
        self.paraPbraySub.setVariationList(["True", "soil.lut", "soil"])
        self.paraThicknessTop.setVariationList(["True", "soil.lut", "soil"])
        self.paraThicknessSub.setVariationList(["True", "soil.lut", "soil"])
        # self.paraWaterTop.setVariationList(["True", "soil.lut", "soil"])
        # self.paraWaterSub.setVariationList(["True", "soil.lut", "soil"])
        # self.paraStonesTop.setVariationList(["True", "soil.lut", "soil"])
        # self.paraStonesSub.setVariationList(["True", "soil.lut", "soil"])
        self.parapSorption.setVariationList(["True", "soil.lut", "soil"])

    def allDict(self):
        myDict = {}
        for key, values in self.__dict__.items():
            if isinstance(values, ModelAttribut):
                myDict[values.getIndex()] = values.getListMember()
        return myDict

    #    def __init__(self, columnIndex, typ, header="", identifier="", value=0, toolTip="None", listEditorConfig=[1, (0,365), 0, ModelValue(1), ""]):

    def initPara(self):
        INT = 0
        DOUBLE = 1
        self.paraThicknessTop = ModelAttribut(
            SC.PARA_THICKNESS_TOP, "i", "Thickness\nTop", "paraThicknessTop", 20
        )
        self.paraThicknessSub = ModelAttribut(
            SC.PARA_THICKNESS_SUB, "i", "Thickness\nSub", "paraThicknessSub", 80
        )
        self.paraStonesTop = ModelAttribut(
            SC.PARA_STONES_TOP, "i", "Stones\nTop", "paraStonesTop", 0
        )
        self.paraStonesSub = ModelAttribut(
            SC.PARA_STONES_SUB, "i", "Stones\nSub", "paraStonesSub", 0
        )
        self.paraDensityFactorTop = ModelAttribut(
            SC.PARA_DENSITYFACTOR_TOP,
            "i",
            "BD adjustment\nfactor Topsoil",
            "paraDensityFactorTop",
            1.0,
        )
        self.paraDensityFactorSub = ModelAttribut(
            SC.PARA_DENSITYFACTOR_SUB,
            "i",
            "BD adjustment\nfactor Subsoil",
            "paraDensityFactorSub",
            1.0,
        )
        # --> war schon ausc. self.paraBulkDensitySub = ModelAttribut( SC.PARA_BULKDENSITY_SUB, "i", "BD\nSub", "paraBulkDensitySub",1.3)
        self.paraSandTop = ModelAttribut(
            SC.PARA_SAND_TOP, "i", "Sand\nTop", "paraSandTop", 0.35
        )
        self.paraSandSub = ModelAttribut(
            SC.PARA_SAND_SUB, "i", "Sand\nSub", "paraSandSub", 0.35
        )
        self.paraClayTop = ModelAttribut(
            SC.PARA_CLAY_TOP, "i", "Clay\nTop", "paraClayTop", 0.3
        )
        self.paraClaySub = ModelAttribut(
            SC.PARA_CLAY_SUB, "i", "Clay\nSub", "paraClaySub", 0.4
        )
        self.paraCorgTop = ModelAttribut(
            SC.PARA_CORG_TOP, "i", "SOC\nTop", "paraCorgTop", 2
        )
        self.paraCorgSub = ModelAttribut(
            SC.PARA_CORG_SUB, "i", "SOC\nSub", "paraCorgSub", 1
        )
        self.paraNtTop = ModelAttribut(SC.PARA_NT_TOP, "i", "Nt Top", "paraNtTop", 1.3)
        self.paraNtSub = ModelAttribut(SC.PARA_NT_SUB, "i", "Nt Sub", "paraNtSub", 0.8)
        self.paraNminTop = ModelAttribut(
            SC.PARA_NMIN_TOP, "i", "N min\nTop", "paraNminTop", 0.015
        )
        self.paraNminSub = ModelAttribut(
            SC.PARA_NMIN_SUB, "i", "N min\nSub", "paraNminSub", 0.08
        )
        self.paraPbrayTop = ModelAttribut(
            SC.PARA_PBRAY_TOP, "i", "P Bray\nTop", "paraPbrayTop", 5
        )
        self.paraPbraySub = ModelAttribut(
            SC.PARA_PBRAY_SUB, "i", "P Bray\nSub", "paraPbraySub", 2
        )
        self.paraKavTop = ModelAttribut(
            SC.PARA_KAV_TOP, "i", "K av Top", "paraKavTop", 0.6
        )
        self.paraKavSub = ModelAttribut(
            SC.PARA_KAV_SUB, "i", "K av Sub", "paraKavSub", 0.2
        )
        self.paraPhTop = ModelAttribut(SC.PARA_PH_TOP, "i", "pH Top", "paraPhTop", 5.5)
        self.paraPhSub = ModelAttribut(SC.PARA_PH_SUB, "i", "pH Sub", "paraPhSub", 4.5)
        self.paraKsatParent = ModelAttribut(
            SC.PARA_KSATPARENT, "i", "Ksat\nparent", "paraKsatParent", 30
        )
        self.paraWaterTop = ModelAttribut(
            SC.PARA_WATER_TOP, "i", "Theta\nTop", "paraWaterTop", 0.6
        )
        self.paraWaterSub = ModelAttribut(
            SC.PARA_WATER_SUB, "i", "Theta\nSub", "paraWaterSub", 0.6
        )
        self.parapSorption = ModelAttribut(
            SC.PARA_PSORPTIO,
            "i",
            "P sorption",
            "parapSorption",
            0.8,
            "Phosphorus sorption to soil minerals",
            [DOUBLE, (0, 0.8), 1, ModelValue(0.1), "[ ]"],
        )
        self.paraPWeathered = ModelAttribut(
            SC.PARA_PWEATHERED, "i", "P weathered", "paraPWeathered", 0.0001
        )
        self.paraKWeathered = ModelAttribut(
            SC.PARA_KWEATHERED, "i", "K weathered", "paraKWeathered", 0.0001
        )

    def initPedotransferValues(self):
        self.dictPedoTransfer = {}
        self.pedoTransBDTop = ModelAttribut(
            SC.PEDOTRANSFER_BD_TOP, "i", "BD Top", "pedoTransBDTop"
        )
        self.pedoTransBDSub = ModelAttribut(
            SC.PEDOTRANSFER_BD_SUB, "i", "BD Sub", "pedoTransBDSub"
        )
        self.pedoTransTpvTop = ModelAttribut(
            SC.PEDOTRANSFER_TPV_TOP, "i", "TPV Top", "pedoTransTpvTop"
        )
        self.pedoTransTpvSub = ModelAttribut(
            SC.PEDOTRANSFER_TPV_SUB, "i", "TPV Sub", "pedoTransTpvSub"
        )
        self.pedoTransFcTop = ModelAttribut(
            SC.PEDOTRANSFER_FC_TOP, "i", "FC Top", "pedoTransFcTop"
        )
        self.pedoTransFcSub = ModelAttribut(
            SC.PEDOTRANSFER_FC_SUB, "i", "FC Sub", "pedoTransFcSub"
        )
        self.pedoTransPwpTop = ModelAttribut(
            SC.PEDOTRANSFER_PWP_TOP, "i", "PWP Top", "pedoTransPwpTop"
        )
        self.pedoTransPwpSub = ModelAttribut(
            SC.PEDOTRANSFER_PWP_SUB, "i", "PWP Sub", "pedoTransPwpSub"
        )
        self.pedoTransLamdatop = ModelAttribut(
            SC.PEDOTRANSFER_LAMBDA_TOP, "i", "Lambda\nTop", "pedoTransLamdatop"
        )
        self.pedoTransLamdaSub = ModelAttribut(
            SC.PEDOTRANSFER_LAMBDA_SUB, "i", "Lambda\nSub", "pedoTransLamdaSub"
        )
        self.pedoTransKsatTop = ModelAttribut(
            SC.PEDOTRANSFER_KSAT_TOP, "i", "Ksat Top", "pedoTransKsatTop"
        )
        self.pedoTransKsatSub = ModelAttribut(
            SC.PEDOTRANSFER_KSAT_SUB, "i", "Ksat Sub", "pedoTransKsatSub"
        )
        self.pedoTransPsiETop = ModelAttribut(
            SC.PEDOTRANSFER_PSIE_TOP, "i", "Psi E Top", "pedoTransPsiETop"
        )
        self.pedoTransPsiESub = ModelAttribut(
            SC.PEDOTRANSFER_PSIE_SUB, "i", "Psi E Sub", "pedoTransPsiESub"
        )

        self.dictPedoTransfer = self.initDict("pedoTrans")

    def initDict(self, name):
        """ this functions needs the name slice of the variable-string
            and returns an dict with the index/id as key and as value
            a list of all other members from the class "ModelAttribut"
        """
        myDict = {}
        for key, values in self.__dict__.items():
            if qt_to_str(key).startswith(name):
                myDict[values.getIndex()] = values.getListMember()
        return myDict

    def initPedoTransferIndexValues(self, a_range):
        index_list = []
        index_list.extend(a_range)

        dict_all_model_attributes = self.allDict()
        columnRange = range(len(index_list))

        self.pedoH1InputIndex = {
            "paraSandTop": -1,
            "paraClayTop": -1,
            "paraCorgTop": -1,
            "paraDensityFactorTop": -1,
            "paraStonesTop": -1,
        }
        self.pedoH1OutputIndex = {
            "pedoTransBDTop": -1,
            "pedoTransTpvTop": -1,
            "pedoTransFcTop": -1,
            "pedoTransPwpTop": -1,
            "pedoTransLamdatop": -1,
            "pedoTransKsatTop": -1,
            "pedoTransPsiETop": -1,
            "pedoTransPsiESub": -1,
        }
        ##################
        self.pedoH2InputIndex = {
            "paraSandSub": -1,
            "paraClaySub": -1,
            "paraCorgSub": -1,
            "paraDensityFactorSub": -1,
            "paraStonesSub": -1,
        }
        self.pedoH2OutputIndex = {
            "pedoTransBDSub": -1,
            "pedoTransTpvSub": -1,
            "pedoTransFcSub": -1,
            "pedoTransPwpSub": -1,
            "pedoTransLamdaSub": -1,
            "pedoTransKsatSub": -1,
        }

        for cIndex, column in enumerate(columnRange):
            for d in (
                self.pedoH1InputIndex,
                self.pedoH1OutputIndex,
                self.pedoH2InputIndex,
                self.pedoH2OutputIndex,
            ):
                if unicode(dict_all_model_attributes[index_list[column]][1]) in d:
                    d[unicode(dict_all_model_attributes[index_list[column]][1])] = (
                        cIndex + 1
                    )

    def getPedoIndex(self):
        return (
            self.pedoH1InputIndex,
            self.pedoH1OutputIndex,
            self.pedoH2InputIndex,
            self.pedoH2OutputIndex,
        )

    def calculatePedroTransferValues(self, a_range):
        # we need to calculate the index only once !
        if a_range and self.flag_init_pedo_index:
            self.initPedoTransferIndexValues(a_range)
            self.flag_init_pedo_index = False

        pedoValues = calculatePedoTransferH1(
            sand=qt_to_float(self.paraSandTop.getValue()),
            clay=qt_to_float(self.paraClayTop.getValue()),
            corg=qt_to_float(self.paraCorgTop.getValue()),
            densityFactor=qt_to_float(self.paraDensityFactorTop.getValue()),
            stonesVol=qt_to_float(self.paraStonesTop.getValue()),
        )
        if pedoValues["errorString"] != "":
            self.errorString = pedoValues["errorString"]
        else:
            self.errorString = "Error could not be specified"

        # set values for H1
        self.checkAndSetValue(self.pedoTransBDTop, pedoValues["bd"], 2)  #   bdH1,2)
        self.checkAndSetValue(
            self.pedoTransTpvTop, pedoValues["saturationAdj"], 2
        )  #   saturationAdjH1, 2)
        self.checkAndSetValue(
            self.pedoTransFcTop, pedoValues["fcApprox2"], 2
        )  #   fcApprox2H1, 2)
        self.checkAndSetValue(self.pedoTransPwpTop, pedoValues["pwp"], 2)  #   pwpH1, 2)
        self.checkAndSetValue(
            self.pedoTransLamdatop, pedoValues["lambda"], 2
        )  #   lambdaH1, 2)
        self.checkAndSetValue(
            self.pedoTransKsatTop, pedoValues["kSat"], 2
        )  #   kSatH1, 2)
        self.checkAndSetValue(
            self.pedoTransPsiETop, pedoValues["psiEApprox2"], 2
        )  #   psiEApprox2H1, 2)

        pedoValues = calculatePedoTransferH2(
            sand=qt_to_float(self.paraSandSub.getValue()),
            clay=qt_to_float(self.paraClaySub.getValue()),
            corg=qt_to_float(self.paraCorgSub.getValue()),
            densityFactor=qt_to_float(self.paraDensityFactorSub.getValue()),
            stonesVol=qt_to_float(self.paraStonesSub.getValue()),
        )

        if pedoValues["errorString"] != "":
            self.errorString = pedoValues["errorString"]
        else:
            self.errorString = "Error could not be specified"
        # set values for H2
        self.checkAndSetValue(self.pedoTransBDSub, pedoValues["bd"], 2)  # bdH2,2)
        self.checkAndSetValue(
            self.pedoTransTpvSub, pedoValues["saturationAdj"], 2
        )  # saturationAdjH2, 2)
        self.checkAndSetValue(
            self.pedoTransFcSub, pedoValues["fcApprox2"], 2
        )  # fcApprox2H2, 2)
        self.checkAndSetValue(self.pedoTransPwpSub, pedoValues["pwp"], 2)  # pwpH2, 2)
        self.checkAndSetValue(
            self.pedoTransLamdaSub, pedoValues["lambda"], 2
        )  # lambdaH2, 2)
        self.checkAndSetValue(
            self.pedoTransKsatSub, pedoValues["kSat"], 2
        )  # ksatH2, 2)
        self.checkAndSetValue(
            self.pedoTransPsiESub, pedoValues["psiEApprox2"], 2
        )  #   psiEApprox2H1, 2)

    def checkAndSetValue(self, parameter, value, roundValue):
        if value == None:
            QMessageBox.warning(
                QWidget(),
                "Value Error in SoilData",
                " At least one wrong parameter: {0} \n couldn't calculate this value \n because of some wrong dependencies \n Error: {1}".format(
                    parameter.getHeader(), self.errorString
                ),
            )
            DebugAndLog.writeLog(
                "Value Error in SoilData:",
                "{0}\nError: {1}".format(parameter.getHeader(), self.errorString),
            )
        else:
            parameter.setValue(round(value, roundValue))

    def getAllModelAttributes(self):
        return self.allModelAttribut

    def getPedotransferDict(self):
        return self.dictPedoTransfer

    def getParaList(self):
        return self._parameterList

    def getId(self):
        return qt_to_int(self.id.getListMember()[2])

    def getName(self):
        return qt_to_str(self.name.getListMember()[2])

    def setName(self, value):
        self.name.getListMember()[2] = value

    def setToolTipsEditorConfig(self):
        INT = 0
        DOUBLE = 1
        # EditorPrams [DOUBLE/INT, RANGE(MIN, MAX),int(DIGITS), ModelValue(SETPS), str(SUFFIX)]

        self.name.setToolTipsEditorConfig("Type soil name here")
        self.id.setToolTipsEditorConfig("Soil ID\nNot editable")
        self.paraThicknessTop.setToolTipsEditorConfig(
            "Topsoil thickness", [DOUBLE, (0, 99), 2, ModelValue(0.01), "[cm]"]
        )  # needs digits, sensitive
        self.paraThicknessSub.setToolTipsEditorConfig(
            "Subsoil thickness", [DOUBLE, (0, 999), 2, ModelValue(0.01), "[cm]"]
        )  # 2 digits, max 999
        self.paraStonesTop.setToolTipsEditorConfig(
            "Stone contents topsoil",
            [DOUBLE, (0, 0.5), 3, ModelValue(0.01), "[dec % vol.]"],
        )  # 2 digits
        self.paraStonesSub.setToolTipsEditorConfig(
            "Stone contents subsoil",
            [DOUBLE, (0, 0.5), 3, ModelValue(0.01), "[dec % vol.]"],
        )  # 2 digits
        self.paraDensityFactorTop.setToolTipsEditorConfig(
            "Adjustment factor for BD, relevant e.g. for loosening, compaction, pseudosand",
            [DOUBLE, (0.7, 1.2), 3, ModelValue(0.001), "[ ]"],
        )  # 3 digits
        self.paraDensityFactorSub.setToolTipsEditorConfig(
            "Adjustment factor for BD,  relevant e.g. for  loosening, compaction, pseudosand",
            [DOUBLE, (0.7, 1.2), 3, ModelValue(0.001), "[ ]"],
        )  # 3 digits
        # self.paraBulkDensitySub.setToolTipsEditorConfig("Bulk density subsoil",[DOUBLE, (0.3,2.8), 2, ModelValue(0.01),u"[Mg.m\u00AF\u00B3]"]) # 2 digits
        self.paraSandTop.setToolTipsEditorConfig(
            "Sand contents topsoil", [DOUBLE, (0, 0.96), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.paraSandSub.setToolTipsEditorConfig(
            "Sand contents subsoil", [DOUBLE, (0, 0.96), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.paraClayTop.setToolTipsEditorConfig(
            "Clay contents topsoil", [DOUBLE, (0, 0.6), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.paraClaySub.setToolTipsEditorConfig(
            "Clay contents subsoil", [DOUBLE, (0, 0.6), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.paraCorgTop.setToolTipsEditorConfig(
            "Soil organic carbon topsoil", [DOUBLE, (0, 15), 3, ModelValue(0.01), "[%]"]
        )  # 2 digits
        self.paraCorgSub.setToolTipsEditorConfig(
            "Soil organic carbon subsoil", [DOUBLE, (0, 15), 3, ModelValue(0.01), "[%]"]
        )  # 2 digits
        self.paraNtTop.setToolTipsEditorConfig(
            "Total nitrogen topsoil",
            [DOUBLE, (0, 10), 3, ModelValue(0.01), "[g.kg\u00AF\u00B9]"],
        )  # 3 digits
        self.paraNtSub.setToolTipsEditorConfig(
            "Total nitrogen subsoil",
            [DOUBLE, (0, 10), 3, ModelValue(0.01), "[g.kg\u00AF\u00B9]"],
        )  # 3 digits
        self.paraNminTop.setToolTipsEditorConfig(
            "N min topsoil",
            [DOUBLE, (0, 2), 5, ModelValue(0.0001), "[g.kg\u00AF\u00B9]"],
        )  # "0-2",u"[g.kg^-1]") # 4 digits
        self.paraNminSub.setToolTipsEditorConfig(
            "N min subsoil",
            [DOUBLE, (0, 2), 5, ModelValue(0.0001), "[g.kg\u00AF\u00B9]"],
        )  # "0-2",u"[g.kg^-1]") # 4 digits
        self.paraPbrayTop.setToolTipsEditorConfig(
            "P Bray I topsoil",
            [DOUBLE, (0, 500), 2, ModelValue(0.1), "[mg.kg\u00AF\u00B9]"],
        )  # 1 digit
        self.paraPbraySub.setToolTipsEditorConfig(
            "P Bray I subsoil",
            [DOUBLE, (0, 500), 2, ModelValue(0.1), "[mg.kg\u00AF\u00B9]"],
        )  # "0-500",u"[mg.kg^-1]") # 1 digit
        self.paraKavTop.setToolTipsEditorConfig(
            "Available K topsoil",
            [DOUBLE, (0, 10), 3, ModelValue(0.01), "[g.kg\u00AF\u00B9]"],
        )  # "0-10",u"[g.kg^-1]") # 2 digits
        self.paraKavSub.setToolTipsEditorConfig(
            "Available K subsoil",
            [DOUBLE, (0, 10), 3, ModelValue(0.01), "[g.kg\u00AF\u00B9]"],
        )  # "0-10",u"[g.kg^-1]") # 2 digits
        self.paraPhTop.setToolTipsEditorConfig(
            "pH CaCl2 topsoil", [DOUBLE, (2, 14), 3, ModelValue(0.01), "[ ]"]
        )  # "2-14",u"[ ]") # 2 digits
        self.paraPhSub.setToolTipsEditorConfig(
            "pH CaCl2 subsoil", [DOUBLE, (2, 14), 3, ModelValue(0.01), "[ ]"]
        )  # "2-14",u"[ ]") # 2 digits
        self.paraKsatParent.setToolTipsEditorConfig(
            "Saturated conductivity of the parent material",
            [DOUBLE, (2, 3000), 2, ModelValue(0.01), "[mm.d\u00AF\u00B9]"],
        )  # "0-1000",u"[mm.d^-1]") # 1 digit, max 9999
        # die folgenden sind Berechnungen aus den PTF, weiss nicht inwieweit man da die Nachkommastellen runden kann, anbei die benoetigte Genauigkeit
        self.pedoTransBDTop.setToolTipsEditorConfig(
            "Bulk density topsoil",
            [DOUBLE, (0.3, 1.8), 3, ModelValue(0.01), "[Mg.m\u00AF\u00B3]"],
        )  # 2 digits
        self.pedoTransBDSub.setToolTipsEditorConfig(
            "Bulk density subsoil",
            [DOUBLE, (0.3, 1.8), 3, ModelValue(0.01), "[Mg.m\u00AF\u00B3]"],
        )  # 2 digits
        self.pedoTransTpvTop.setToolTipsEditorConfig(
            "Total pore volume topsoil", [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.pedoTransTpvSub.setToolTipsEditorConfig(
            "Total pore volume subsoil", [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"]
        )  # 2 digits
        self.pedoTransFcTop.setToolTipsEditorConfig(
            "Volumetric water contents topsoil at field capacity",
            [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"],
        )  # "0-1",u"[dec %]") # 2 digits
        self.pedoTransFcSub.setToolTipsEditorConfig(
            "Volumetric water contents subsoil at field capacity",
            [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"],
        )  # "0-1",u"[dec %]") # 2 digits
        self.pedoTransPwpTop.setToolTipsEditorConfig(
            "Volumetric water contents topsoil at permanent wilting point",
            [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"],
        )  # "0-1",u"[dec %]") # 2 digits
        self.pedoTransPwpSub.setToolTipsEditorConfig(
            "Volumetric water contents subsoil at permanent wilting point",
            [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"],
        )  # "0-1",u"[dec %]") # 2 digits
        self.pedoTransLamdatop.setToolTipsEditorConfig(
            "Slope of log tension-moisture curve, topsoil",
            [DOUBLE, (0, 1), 4, ModelValue(0.001), "[ ]"],
        )  # 3 digits
        self.pedoTransLamdaSub.setToolTipsEditorConfig(
            "Slope of log tension-moisture curve, subsoil",
            [DOUBLE, (0, 1), 4, ModelValue(0.001), "[ ]"],
        )  # 3 digits
        self.pedoTransKsatTop.setToolTipsEditorConfig(
            "Saturated conductivity topsoil",
            [DOUBLE, (0, 9999), 3, ModelValue(0.01), "[mm.d\u00AF\u00B9]"],
        )  # ">0",u"[mm.d^-1]") # 2 digits, max 9999
        self.pedoTransKsatSub.setToolTipsEditorConfig(
            "Saturated conductivity subsoil",
            [DOUBLE, (0, 9999), 3, ModelValue(0.01), "[mm.d\u00AF\u00B9]"],
        )  # ">0",u"[mm.d^-1]") # 2 digits, max 9999
        self.pedoTransPsiETop.setToolTipsEditorConfig(
            "Water potential at bubbling pressure in topsoil",
            [DOUBLE, (0.0001, 100000), 5, ModelValue(0.0001), "[kPa]"],
        )  # ">0",u"[kPa]") # 4 digits
        self.pedoTransPsiESub.setToolTipsEditorConfig(
            "Water potential at bubbling pressure in subsoil",
            [DOUBLE, (0.0001, 100000), 5, ModelValue(0.0001), "[kPa]"],
        )  # ">0",u"[kPa]") # 4 digits
        self.paraWaterTop.setToolTipsEditorConfig(
            "Water contents top soil", [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"]
        )
        self.paraWaterSub.setToolTipsEditorConfig(
            "Water contents sub soil", [DOUBLE, (0, 1), 3, ModelValue(0.01), "[ ]"]
        )
        self.paraPWeathered.setToolTipsEditorConfig(
            "Phosphorus weathered in sub soil",
            [
                DOUBLE,
                (0.0, 0.03),
                5,
                ModelValue(0.0001),
                "[mg.kg\u00AF\u00B9.d\u00AF\u00B9]",
            ],
        )
        self.paraKWeathered.setToolTipsEditorConfig(
            "Potassium weathered in sub soil",
            [
                DOUBLE,
                (0.0, 0.03),
                5,
                ModelValue(0.0001),
                "[mg.kg\u00AF\u00B9.d\u00AF\u00B9]",
            ],
        )
