# -*- coding: utf-8 -*- 
'''
Created on 24.01.2010

@author: jequit
'''
from __future__ import unicode_literals

from src.core.utils import qt_to_int, qt_to_float, qt_to_unicode, ModelValue

COL_INDEX, IDENTIFIER, VALUE, TYP, HEADER, TOOLTIP, EDITOR_CONFIG, DEFAULT, VARIATION_LIST = list(range(9))

# list EditorConfig
INT_OR_DOUBLE, RANGE, DIGITS, STEP, SUFFIX = list(range(5))


class ModelAttribut(object):
    def __init__(self, columnIndex, typ, header="ddd", identifier="", value=0, toolTip="None", listEditorConfig=[1, (-1,365), 0, ModelValue(1), "[ ]"], variationList=[None, ""]):

        # 1            2        3        4    5        6        7                8       9
        #COL_INDEX, IDENTIFIER, VALUE, TYPE, HEADER, TOOLTIP, EDITOR_CONFIG, DEFAULT, VARIATION_LIST       
        self.listMember = [None] * 9 
        self.setVariationList(variationList)
        self.setIndex(columnIndex)
        self.setIdentifier(identifier)
        self.setType(typ)
        self.setEditorConfig(listEditorConfig)
        self.setValue(value)
        self.setHeader(header)
        self.setToolTip(toolTip)
        self.setDefaultValue(value)

###############################################################
    
    def setVariationList(self, variationList):
        self.listMember[VARIATION_LIST] = variationList
        
    def getVariationList(self):
        return self.listMember[VARIATION_LIST]   
    
    def getVariationLutName(self):
        return self.listMember[VARIATION_LIST][1]
    
    def getVariationIsTrue(self):
        return self.listMember[VARIATION_LIST][0]

    def getVariationType(self):
        return self.listMember[VARIATION_LIST][2]

#############################################################################################
         
    def setDefaultValue(self, value):            
        self.listMember[DEFAULT] = value
        
    def getDefaultValue(self):
        if self.type() == "b":
            if self.listMember[DEFAULT] == 2:
                return 1      
        return self.listMember[DEFAULT]
    
    def setToolTipsEditorConfig(self, toolTip, listEditorConfig=[1, (0,1), 0, ModelValue(1), ""]):
        self.setToolTip(toolTip)
        self.listMember[EDITOR_CONFIG] = listEditorConfig

    def setEditorConfig(self, listEditorConfig=[1, (0,365), 0, ModelValue(1), ""]):
        self.listMember[EDITOR_CONFIG] = listEditorConfig
    
#############################################################################################
  
    def getEditorStepSize(self):
        if self.getEditorType() == 0:
            return qt_to_int(self.listMember[EDITOR_CONFIG][STEP])
        else:
            return qt_to_float(self.listMember[EDITOR_CONFIG][STEP])
        
    def getEditorType(self):
        return self.listMember[EDITOR_CONFIG][INT_OR_DOUBLE]
    
    def getEditorRange(self):
        return self.listMember[EDITOR_CONFIG][RANGE]
        
    def getEditorConfig(self):
        return self.listMember[EDITOR_CONFIG]
    
    def getEditorDigits(self):
        return self.listMember[EDITOR_CONFIG][DIGITS]
    
    def getEditorSuffix(self):
        return self.listMember[EDITOR_CONFIG][SUFFIX]

#############################################################################################


    def getListMember(self):
        return self.listMember
    
    def type(self):
        return self.listMember[TYP]
    
    def setType(self, typ):
        self.listMember[TYP] = qt_to_unicode(typ)
    
    def setToolTip(self, toolTip):
        self.listMember[TOOLTIP] = qt_to_unicode(toolTip)
    
    def getToolTip(self):
        return self.listMember[TOOLTIP]
    
    def setHeader(self, header):
        self.listMember[HEADER] = qt_to_unicode(header)
    
    def getHeader(self):
        return self.listMember[HEADER]
    
    def setValue(self, value):
        self.listMember[VALUE] = ModelValue(value)
    
    def getValue(self):
        return self.listMember[VALUE]
    
    def getIndex(self):
        return self.listMember[COL_INDEX]
    
    def setIndex(self, index):
        self.listMember[COL_INDEX] = index
        
    def getIdentifier(self):
        return self.listMember[IDENTIFIER]
    
    def setIdentifier(self, identifier):
        self.listMember[IDENTIFIER] = qt_to_unicode(identifier)
