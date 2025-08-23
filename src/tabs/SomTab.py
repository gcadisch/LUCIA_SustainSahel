'''
Created on 29.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget
from src.modQt.MySomOneParameters import MySomOneParameters
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
from src.core.utils import ModelValue


INT = 0
DOUBLE = 1
from . import ui_SomTab
class SomTab(QWidget, ui_SomTab.Ui_SomTab):
    '''
    classdocs
    '''
    def __init__(self, mainWindow, soilTab, parent = None):
        '''
        Constructor
        '''
        super(SomTab, self).__init__(parent)
        self.setupUi(self)
        self.parent = mainWindow
        self.dirty = False
        self.scrollAreaWidgetContents_2.setEnabled(False)
        self.dictMySomPara = {}
        self.kSurfaceGroup()
        self.cpGroup()
        self.cnGroup()
        self.groupBox_3.hide()
        self.groupBox_2.hide()
        all = self.__dict__
        for i , item in enumerate(all):
            if isinstance(all[item], MySomOneParameters):
                self.dictMySomPara[i] = all[item]

        self.setTextLabe()
        self.restore()
        
        soilTab.checkBoxOne.toggled.connect(self.scrollAreaWidgetContents_2.setEnabled)
        
    def setTextLabe(self):
        self.groupBox_6.setTitle("Soil organic matter")
        self.label.setText(
        '''These parameters describe the behaviour of different litter and organic matter pools according to the CENTURY concept (Parton et al 1997).
        They are generic, i.e. not related to any particular soil type.''') 
        
    
    def setDirty(self):
        self.dirty = True   
        
    def machweas(self):
        self.kSurLitterMetabolic.setVariationList(["True", "som.lut", "SOM"])
        self.kSurfaceLitterStructural.setVariationList(["True", "som.lut", "SOM"])
        self.kSoilLitterMetabolicTop.setVariationList(["True", "som.lut", "SOM"])
        self.kSoilLitterMetabolicSub.setVariationList(["True", "som.lut", "SOM"])
        self.kSoilLitterStructuralTop.setVariationList(["True", "som.lut", "SOM"])
        self.kSoilLitterStructuralSub.setVariationList(["True", "som.lut", "SOM"])
        self.kActiveTop.setVariationList(["True", "som.lut", "SOM"])
        self.kActiveSub.setVariationList(["True", "som.lut", "SOM"])
        self.kSlowTop.setVariationList(["True", "som.lut", "SOM"])
        self.kSlowSub.setVariationList(["True", "som.lut", "SOM"])
        self.kPassiveTop.setVariationList(["True", "som.lut", "SOM"])
        self.kPassiveSub.setVariationList(["True", "som.lut", "SOM"])
        
        
    
    def kSurfaceGroup(self):
        self.kSurLitterMetabolic = MySomOneParameters("k", "kSurLitterMetabolic", "k Surface litter metabolic", u"[d\u00AF\u00B9]", "Decomposition rate of metabolic surface litter", (0.005,0.1), ModelValue(0.001), 3, DOUBLE, self, ModelValue(0.025))
        self.verticalLayoutkSurface.addWidget(self.kSurLitterMetabolic)
        self.kSurfaceLitterStructural = MySomOneParameters("k", "kSurfaceLitterStructural", "k Surface litter structural", u"[d\u00AF\u00B9]", "Decomposition rate of structural surface litter", (0.0005,0.02), ModelValue(0.0001), 4, DOUBLE, self, ModelValue(0.0042))
        self.verticalLayoutkSurface.addWidget(self.kSurfaceLitterStructural)
        self.kSoilLitterMetabolicTop = MySomOneParameters("k", "kSoilLitterMetabolicTop", "k topsoil litter metabolic", u"[d\u00AF\u00B9]", "Decomposition rate of metabolic topsoil litter", (0.005,0.1), ModelValue(0.001), 3, DOUBLE, self, ModelValue(0.05))
        self.verticalLayoutkSurface.addWidget(self.kSoilLitterMetabolicTop)
        self.kSoilLitterMetabolicSub = MySomOneParameters("k", "kSoilLitterMetabolicSub", "k subsoil litter metabolic", u"[d\u00AF\u00B9]", "Decomposition rate of metabolic subsoil litter", (0.005,0.1), ModelValue(0.001), 3, DOUBLE, self, ModelValue(0.035))
        self.verticalLayoutkSurface.addWidget(self.kSoilLitterMetabolicSub)
        self.kSoilLitterStructuralTop = MySomOneParameters("k", "kSoilLitterStructuralTop", "k topsoil litter structural", u"[d\u00AF\u00B9]", "Decomposition rate of structural topsoil litter", (0.000005,0.02), ModelValue(0.000001), 6, DOUBLE, self, ModelValue(0.013429))
        self.verticalLayoutkSurface.addWidget(self.kSoilLitterStructuralTop)
        self.kSoilLitterStructuralSub = MySomOneParameters("k", "kSoilLitterStructuralSub", "k subsoil litter structural", u"[d\u00AF\u00B9]", "Decomposition rate of structural subsoil litter", (0.000005,0.02), ModelValue(0.000001), 6, DOUBLE, self, ModelValue(0.01))
        self.verticalLayoutkSurface.addWidget(self.kSoilLitterStructuralSub)
        self.kActiveTop = MySomOneParameters("k", "kActiveTop", "k ActiveTop", u"[d\u00AF\u00B9]", "Decomposition rate of active topsoil SOM", (0.001,0.04), ModelValue(0.0001), 3, DOUBLE, self, ModelValue(0.02))
        self.verticalLayoutkSurface.addWidget(self.kActiveTop)
        self.kActiveSub = MySomOneParameters("k", "kActiveSub", "k ActiveSub", u"[d\u00AF\u00B9]", "Decomposition rate of active subsoil SOM", (0.0010,0.04), ModelValue(0.0001), 3, DOUBLE, self, ModelValue(0.01))
        self.verticalLayoutkSurface.addWidget(self.kActiveSub)
        self.kSlowTop = MySomOneParameters("k", "kSlowTop", "k SlowTop", u"[d\u00AF\u00B9]", "Decomposition rate of slow topsoil SOM", (0.00005,0.002), ModelValue(0.000001), 6, DOUBLE, self, ModelValue(0.000443))
        self.verticalLayoutkSurface.addWidget(self.kSlowTop)
        self.kSlowSub = MySomOneParameters("k", "kSlowSub", "k SlowSub", u"[d\u00AF\u00B9]", "Decomposition rate of slow subsoil SOM", (0.00005,0.001), ModelValue(0.000001), 6, DOUBLE, self, ModelValue(0.0003))
        self.verticalLayoutkSurface.addWidget(self.kSlowSub)
        self.kPassiveTop = MySomOneParameters("k", "kPassiveTop", "k PassiveTop", u"[d\u00AF\u00B9]", "Decomposition rate of passive topsoil SOM", (0.0000001,0.0005), ModelValue(0.0000001), 7, DOUBLE, self, ModelValue(0.0000186))
        self.verticalLayoutkSurface.addWidget(self.kPassiveTop)
        self.kPassiveSub = MySomOneParameters("k", "kPassiveSub", "k PassiveSub", u"[d\u00AF\u00B9]", "Decomposition rate of passive subsoil SOM", (0.0000001,0.0005), ModelValue(0.0000001), 7, DOUBLE, self, ModelValue(0.000012))
        self.verticalLayoutkSurface.addWidget(self.kPassiveSub)
    
    def cnGroup(self):
        self.cnTargetMetabolic = MySomOneParameters("cn", "cnTargetMetabolic", "CN target metabolic", u"[ ]", u"Target C:N ratio of metabolic surface and soil litter", (10,25), ModelValue(1), 0, INT, self, ModelValue(15)) # integer 
        self.verticalLayoutCn.addWidget(self.cnTargetMetabolic)
        self.cnStructural = MySomOneParameters("cn", "cnStructural", "CN structural", u"[ ]", u"C:N ratio of structural surface and soil litter", (50,250), ModelValue(1), 0, INT, self, ModelValue(66)) # integer 
        self.verticalLayoutCn.addWidget(self.cnStructural)
        self.cnActive = MySomOneParameters("cn", "cnActive", "CN active", u"[ ]", u"C:N ratio of active SOM pool", (5,15), ModelValue(1), 0, INT, self, ModelValue(10))# integer  
        self.verticalLayoutCn.addWidget(self.cnActive)
        self.cnSlow = MySomOneParameters("cn", "cnSlow", "CN slow", u"[ ]", u"C:N ratio of slow SOM pool", (10,20), ModelValue(1), 0, INT, self, ModelValue(17))# integer  
        self.verticalLayoutCn.addWidget(self.cnSlow)
        self.cnPassive = MySomOneParameters("cn", "cnPassive", "CN passive", u"[ ]", u"C:N ratio of passive SOM pool", (6,20), ModelValue(1), 0, INT, self, ModelValue(7))# integer  
        self.verticalLayoutCn.addWidget(self.cnPassive)

    def cpGroup(self):
        self.cpStructural = MySomOneParameters("cp", "cpStructural", "CP structural", u"[ ]", u"C:P ratio of structural surface and soil litter", (200,1000), ModelValue(1), 0, INT, self, ModelValue(300))# integer
        self.verticalLayoutCp.addWidget(self.cpStructural)
        self.cpActive = MySomOneParameters("cp", "cpActive", "CP active", u"[ ]", u"C:P ratio of active SOM pool", (30,150), ModelValue(1), 0, INT, self, ModelValue(50))# integer
        self.verticalLayoutCp.addWidget(self.cpActive)
        self.cpSlow = MySomOneParameters("cp", "cpSlow", "CP slow", u"[ ]", u"C:P ratio of slow SOM pool", (50,300), ModelValue(1), 0, INT, self, ModelValue(117))# integer
        self.verticalLayoutCp.addWidget(self.cpSlow)
        self.cpPassive = MySomOneParameters("cp", "cpPassive", "CP passive", u"[ ]", u"C:P ratio of passive SOM pool", (40,300), ModelValue(1), 0, INT, self, ModelValue(62))       # integer
        self.verticalLayoutCp.addWidget(self.cpPassive)
                    
    def isDirty(self):
        return self.dirty

    def saveMe(self):
        if self.save():
            self.dirty = False
            return True
        return False
            
    def save(self):
        DebugAndLog().writeLog("Map is saved ....")
        successfullSaved = None
        objectName = "somObject"
        tabName = "som"
        listElementStrings = []
        
        Settings.clearTabData(tabName, self.parent.getScenarioSettingsFile())
        saveString = ''
        saveString += "<" + objectName + " "
        for item in self.dictMySomPara:
            saveString += self.dictMySomPara[item].getIdentifier() + "=\"" + self.dictMySomPara[item].getValueAsString() + "\" "
        saveString += " />\n" #close objects
        listElementStrings.append(saveString)
        successfullSaved = Settings.saveTabData(tabName, self.parent.getScenarioSettingsFile(), listElementStrings)
        if successfullSaved:
            self.dirty = False
        return successfullSaved           
    def my_setEnabled(self, flag):
        print(self)

        
        
    def restore(self):
        objectName = "somObject"
        self.dictSavedItems = Settings.readTabData(objectName, self.parent.getScenarioSettingsFile())
        if len(self.dictSavedItems) > 0:
            for dictItem in self.dictSavedItems:
                for savedItemName in dictItem: 
                    savedItemValue = dictItem[savedItemName]
                    for item in self.dictMySomPara:
                        if self.dictMySomPara[item].getIdentifier() == savedItemName:
                            self.dictMySomPara[item].setValue(ModelValue(savedItemValue))