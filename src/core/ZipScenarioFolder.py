'''
Created on 28 Aug 2012

@author: jesko
'''

from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import fnmatch
import os
import src.globals as GLOBAL_VAR
 
class ZipScenarioFolder(object):
    '''
    classdocs
    '''


    def __init__(self, pathToFolder, currentScenarioName, zipFileName):
        '''
        Constructor
        '''
        self.zippedScenarioFileName = zipFileName
        self.setZipFileName(pathToFolder, currentScenarioName)
        
    
    def setZipFileName(self, pathToFolder, currentScenarioName ):  
        self.rootPath = u"{0}".format(pathToFolder)
        self.currentScenarioName = currentScenarioName 

    def letsZip(self):
        # we should always return back to the last current working dir
        # we never know where we come from...
        currentPath = os.getcwd()
        # change in the scenario folder for the relative path of the files we will add to the ZIP
        os.chdir(self.rootPath)
        # different pattern of fileendings we want to add to the ZIP
        pattern = ( '*.dat', '*.lut', '*.txt', '*.map', '*.tss', '*.xml')
        
        
        # remove old ZIP files if they exist ...
        if os.path.isfile(self.zippedScenarioFileName):
            os.remove(self.zippedScenarioFileName)
        
          
        try:
            myzip = ZipFile(self.zippedScenarioFileName, 'w')
            for patter in pattern:
                for root, dirs, files in os.walk(self.rootPath):
                    for filename in fnmatch.filter(files, patter):
                        asNameInZip =  os.path.join(str(self.currentScenarioName), os.path.relpath(os.path.join(root, filename),self.rootPath))
                        absoluteFileName = os.path.relpath(os.path.join(root, filename),self.rootPath)
                        absoluteFileName = os.path.join(root, filename)
                        myzip.write(absoluteFileName, asNameInZip, ZIP_DEFLATED)
                        
        except(WindowsError) as why:
            print("ERROR {0}".format(str(why)))
        finally:
            myzip.close()
            os.chdir(currentPath)
    
    def deleteZipFile(self, pathToFolder, currentScenarioName):
        self.setZipFileName(pathToFolder, currentScenarioName)
        if os.path.isfile(self.zippedScenarioFileName):
            os.remove(self.zippedScenarioFileName)  
       
    def getZippedScenarioFileName(self):
        filePath = os.path.join(self.rootPath, self.zippedScenarioFileName)
        if not os.path.isfile(filePath):
            filePath = "not found"
        return filePath
                
        