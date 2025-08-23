'''
Created on 30.04.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtGui import QValidator
from PyQt5.QtCore import QRegExp


class NameValidator(QValidator):
    '''
    classdocs
    '''


    def __init__(self, min=3, max=20, parent = None):
        QValidator.__init__(self, parent)
        '''
        Constructor
        '''
        self.min = min
        self.max = max
    
    def validate(self, s, pos):
#        regEx = QRegExp("[^\w\s]")
#        print(s.contains(regEx))
#        if s.contains(regEx):
#            return (QValidator.Invalid, pos)

        if len(s) > self.max:
            return (QValidator.Invalid, pos)
        
        if len(s) < self.min:
            return (QValidator.Invalid, pos)
        
        return (QValidator.Acceptable, pos)
    
    def fixup(self, s):
        pass