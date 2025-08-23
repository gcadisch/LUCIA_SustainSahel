
from __future__ import unicode_literals

import sys

from PyQt5.QtWidgets import QMessageBox, QWidget
from src.core.utils import qt_to_str

from src.data.ModelAttribute import ModelAttribut
from src.core.DebugOutput import DebugAndLog
from src.data.PedoTransfer import  calculatePedoTransferH1,  calculatePedoTransferH2
#    Include the const variables from Landuse to select the
#    variable with LC.CONST_NAME
#    LC means Landuse Const
import src.globals.horizon as SC
from src.core.utils import qt_to_str, qt_to_int, qt_to_float, ModelValue

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


class HorizonData(object):
    '''
    classdocs
    '''
    def __init__(self, id, name, dictParameter):

        self._dictParameter = {}
        self._dictParameter = dictParameter

        self._parameterList = []
        self.errorString = "Error could not be specified"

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

        self.name = ModelAttribut( SC.NAME, "s", "Horizon\nUnit", "name")
        self.name.setValue(name)

        self.id = ModelAttribut( SC.ID, "i", "Horizon\nID", "id")
        self.id.setValue(id)

        self.setVariationLists()

        all = self.__dict__
        for i in all:
            if isinstance(all[i], ModelAttribut):
                self._parameterList.append(all[i])


        # be sure call this function after you
        # generate the paraList because the pedoValues
        # should not be saved
        # self.initPedotransferValues()
        self.allModelAttribut = self.allDict()
        #self.calculatePedroTransferValues(None)
        self.setToolTipsEditorConfig()



    def setVariationLists(self):
        self.paraDensityFactor.setVariationList(["True", "soil.lut", "soil"])
        self.paraCorg.setVariationList(["True", "soil.lut", "soil"])
        self.paraNmin.setVariationList(["True", "soil.lut", "soil"])
        self.paraPbray.setVariationList(["True", "soil.lut", "soil"])
        self.paraThickness.setVariationList(["True", "soil.lut", "soil"])


    def allDict(self):
        myDict = {}
        counter = 0
        for key, values in self.__dict__.items():
            if isinstance(values, ModelAttribut):
                myDict[values.getIndex()] = values.getListMember()
        return myDict
#    def __init__(self, columnIndex, typ, header="", identifier="", value=0, toolTip="None", listEditorConfig=[1, (0,365), 0, ModelValue(1), ""]):

    def initPara(self):
        INT = 0
        DOUBLE = 1
        self.paraThickness = ModelAttribut( SC.PARA_THICKNESS, "i", "Thickness", "paraThickness",20)
        self.paraStones = ModelAttribut( SC.PARA_STONES, "i", "Stones", "paraStones",0)
        self.paraDensityFactor = ModelAttribut( SC.PARA_DENSITYFACTOR, "i", "BD adjustment\nfactor soil", "paraDensityFactor",1.0)
        self.paraSand = ModelAttribut( SC.PARA_SAND, "i", "Sand", "paraSand",0.35)
        self.paraClay = ModelAttribut( SC.PARA_CLAY, "i", "Clay", "paraClay",0.3)
        self.paraCorg = ModelAttribut( SC.PARA_CORG, "i", "SOC", "paraCorg",2)
        self.paraNt = ModelAttribut( SC.PARA_NT, "i", "Nt ", "paraNt",1.3)
        self.paraNmin = ModelAttribut( SC.PARA_NMIN, "i", "N min", "paraNmin",0.015)
        self.paraPbray = ModelAttribut( SC.PARA_PBRAY, "i", "P Bray", "paraPbray",5)
        self.paraKav = ModelAttribut( SC.PARA_KAV, "i", "K av ", "paraKav",0.6)
        self.paraPh =  ModelAttribut( SC.PARA_PH, "i", "pH ", "paraPh",5.5)
        self.paraKsatParent = ModelAttribut( SC.PARA_KSATPARENT, "i", "Ksat\nparent", "paraKsatParent",30)
        self.paraWater = ModelAttribut(SC.PARA_WATER, "i", "Theta", "paraWater",0.6)
        self.parapSorption = ModelAttribut(SC.PARA_PSORPTIO, "i", "P sorption", "parapSorption", 0.8, "Phosphorus sorption to soil minerals", [DOUBLE, (0, 0.8), 1, ModelValue(0.1) ,u"[ ]"])
        self.paraPWeathered = ModelAttribut(SC.PARA_PWEATHERED, "i", "P weathered", "paraPWeathered",0.0001)
        self.paraKWeathered = ModelAttribut(SC.PARA_KWEATHERED, "i", "K weathered", "paraKWeathered",0.0001)
        self.paraNO3Proportion = ModelAttribut(SC.PARA_NO3PROPORTION, "i", "NO3 in min. N", "paraNO3Proportion",0.00)
        self.paraAdsKNO3 = ModelAttribut(SC.PARA_ADSKNO3, "i", "Ads coeff. NO3", "paraAdsKNO3",0.00)
        self.paraAdsKNH4 = ModelAttribut(SC.PARA_ADSKNH4, "i", "Ads coeff. NH4", "paraAdsKNH4",0.00)

    # def initPedotransferValues(self):
    #     self.dictPedoTransfer ={}
    #     self.pedoTransBD = ModelAttribut(SC.PEDOTRANSFER_BD, "i", "B ", "pedoTransBD")
    #     self.pedoTransTpv = ModelAttribut(SC.PEDOTRANSFER_TPV, "i", "TPV", "pedoTransTpv")
    #     self.pedoTransFc = ModelAttribut(SC.PEDOTRANSFER_FC, "i", "FC", "pedoTransFc")
    #     self.pedoTransPwp = ModelAttribut(SC.PEDOTRANSFER_PWP, "i", "PWP", "pedoTransPwp")
    #     self.pedoTransLamda = ModelAttribut(SC.PEDOTRANSFER_LAMBDA, "i","Lambda" , "pedoTransLamda")
    #     self.pedoTransKsat = ModelAttribut(SC.PEDOTRANSFER_KSAT, "i", "Ksat", "pedoTransKsat")
    #     self.pedoTransPsiE = ModelAttribut(SC.PEDOTRANSFER_PSIE, "i", "Psi E ", "pedoTransPsiE")

        self.dictPedoTransfer = self.initDict("pedoTrans")

    def initDict(self, name):
        ''' this functions needs the name slice of the variable-string
            and returns an dict with the index/id as key and as value
            a list of all other members from the class "ModelAttribut"
        '''
        myDict = {}
        for key, values in self.__dict__.items():
            if qt_to_str(key).startswith(name):
                myDict[values.getIndex()] = values.getListMember()
        return myDict




    def checkAndSetValue(self, parameter, value, roundValue):
        if value == None:
            QMessageBox.warning(QWidget(), u"Value Error in HorizonData",    u" At least one wrong parameter: {0} \n couldn't calculate this value \n because of some wrong dependencies \n Error: {1}".format(parameter.getHeader(), self.errorString))
            DebugAndLog.writeLog(u"Value Error in HorizonData:", "{0}\nError: {1}".format(parameter.getHeader(), self.errorString ))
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
        self.paraThickness.setToolTipsEditorConfig("soil thickness",[DOUBLE, (0,99), 2, ModelValue(0.01),u"[cm]"]) # needs digits, sensitive
        self.paraStones.setToolTipsEditorConfig("Stone contents soil",[DOUBLE, (0,0.5), 3, ModelValue(0.01),u"[dec % vol.]"]) # 2 digits
        self.paraDensityFactor.setToolTipsEditorConfig("Adjustment factor for BD, relevant e.g. for loosening, compaction, pseudosand" ,[DOUBLE, (0.7,1.2), 3, ModelValue(0.001),u"[ ]"]) # 3 digits
        self.paraSand.setToolTipsEditorConfig("Sand contents soil",[DOUBLE, (0,0.96), 3, ModelValue(0.01),u"[ ]"])# 2 digits
        self.paraClay.setToolTipsEditorConfig("Clay contents soil",[DOUBLE, (0,0.6), 3, ModelValue(0.01),u"[ ]"]) # 2 digits
        self.paraCorg.setToolTipsEditorConfig("Soil organic carbon soil",[DOUBLE, (0,15), 3, ModelValue(0.01),u"[%]"]) # 2 digits
        self.paraNt.setToolTipsEditorConfig("Total nitrogen soil",[DOUBLE, (0,10), 3, ModelValue(0.01), u"[g.kg\u00AF\u00B9]"]) # 3 digits
        self.paraNmin.setToolTipsEditorConfig("N min soil",[DOUBLE, (0,2), 5, ModelValue(0.0001), u"[g.kg\u00AF\u00B9]"])#"0-2",u"[g.kg^-1]") # 4 digits
        self.paraPbray.setToolTipsEditorConfig("P Bray I soil",[DOUBLE, (0,500), 2, ModelValue(0.1), u"[mg.kg\u00AF\u00B9]"]) # 1 digit
        self.paraKav.setToolTipsEditorConfig("Available K soil",[DOUBLE, (0,10), 3, ModelValue(0.01), u"[g.kg\u00AF\u00B9]"])#"0-10",u"[g.kg^-1]") # 2 digits
        self.paraPh.setToolTipsEditorConfig("pH CaCl2 soil",[DOUBLE, (2,14), 3, ModelValue(0.01), u"[ ]"])#"2-14",u"[ ]") # 2 digits
        self.paraKsatParent.setToolTipsEditorConfig("Saturated conductivity of the parent material",[DOUBLE, (2,3000), 2, ModelValue(0.01), u"[mm.d\u00AF\u00B9]"])#"0-1000",u"[mm.d^-1]") # 1 digit, max 9999
        # self.pedoTransBD.setToolTipsEditorConfig("Bulk density soil",[DOUBLE,(0.3,1.8),3,ModelValue(0.01),u"[Mg.m\u00AF\u00B3]"])    # 2 digits
        # self.pedoTransTpv.setToolTipsEditorConfig("Total pore volume soil",[DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"]) # 2 digits
        # self.pedoTransFc.setToolTipsEditorConfig("Volumetric water contents soil at field capacity",[DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"]) #"0-1",u"[dec %]") # 2 digits
        # self.pedoTransPwp.setToolTipsEditorConfig("Volumetric water contents soil at permanent wilting point",[DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"]) #"0-1",u"[dec %]") # 2 digits
        # self.pedoTransLamda.setToolTipsEditorConfig("Slope of log tension-moisture curve, soil",[DOUBLE, (0,1), 4, ModelValue(0.001),u"[ ]"]) # 3 digits
        # self.pedoTransKsat.setToolTipsEditorConfig("Saturated conductivity soil",[DOUBLE, (0,9999), 3, ModelValue(0.01),u"[mm.d\u00AF\u00B9]"]) #">0",u"[mm.d^-1]") # 2 digits, max 9999
        # self.pedoTransPsiE.setToolTipsEditorConfig("Water potential at bubbling pressure in soil",[DOUBLE, (0.0001,100000), 5, ModelValue(0.0001),u"[kPa]"]) #">0",u"[kPa]") # 4 digits
        # self.paraWater.setToolTipsEditorConfig("Water contents soil", [DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"])
        # self.paraPWeathered.setToolTipsEditorConfig("Phosphorus weathered in sub soil", [DOUBLE, (0.0,0.03), 5, ModelValue(0.0001),u"[mg.kg\u00AF\u00B9.d\u00AF\u00B9]"])
        # self.paraKWeathered.setToolTipsEditorConfig("Potassium weathered in sub soil", [DOUBLE, (0.0,0.03), 5, ModelValue(0.0001),u"[mg.kg\u00AF\u00B9.d\u00AF\u00B9]"])
        # self.paraWater.setToolTipsEditorConfig("Water contents soil", [DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"])
        self.paraNO3Proportion.setToolTipsEditorConfig("NO3 proportion", [DOUBLE, (0,1), 3, ModelValue(0.01),u"[ ]"])
        self.paraAdsKNO3.setToolTipsEditorConfig("Adsorption coefficient", [DOUBLE, (0,1), 3, ModelValue(0.001),u"[L/Kg]"])
        self.paraAdsKNH4.setToolTipsEditorConfig("Adsorption coefficient", [DOUBLE, (0,5), 3, ModelValue(0.01),u"[L/Kg]"])
