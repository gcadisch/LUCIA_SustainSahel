'''
Created on 01.03.2010

@author: jequit
'''
from __future__ import unicode_literals

import sys

from PyQt5.QtXml import QDomDocument, QDomNode
from PyQt5.QtCore import (QIODevice, QFile, QTextStream, QFile, QDir, QFileInfo, QProcess, QObject)

from PyQt5.Qt import Qt
from PyQt5.QtWidgets import QMessageBox, QFileDialog, QApplication, QWidget

from src.core.DebugOutput import DebugAndLog 
from src.configuration.SaveSettings import Settings
from src.core.utils import qt_to_str, qt_to_bool

import src.globals as GLOBAL_VAR
import os
import base64
import tempfile

class Profil(QObject):
    '''
    The profile class holds all information of the current profile
    and has all getter and setter for the paths to the "MASTER" map directory,
    the initial main settings.xml, the initial scenario.xml to create a new scenario
    while starting from scratch. 
    '''


    def __init__(self, currentWorkingDirLuciaExe):
        '''
        Constructor
        '''
        super(Profil, self).__init__()
        self.path2CurrentProfileDir = QDir(QDir().homePath())
        self.path2CurrentMainXMLFile = QFile()
        self.path2CurrentProfileSettingsDir = QDir()
        self.path2MainMapDir = QDir()
        self.currentWorkingDirLuciaExe = currentWorkingDirLuciaExe
        self.defaultsDir = QDir().homePath()  + "/Lucia/defaults"
        self.isNew = False
        self.aguilaPath = None
        self.mapEditPath = None
        self.pcrCalcPath = None
        
        self.listFiles = [self.aguilaPath,
                          self.mapEditPath, 
                          self.pcrCalcPath]
        

    def setToolPaths(self, dictToolPaths):
        for index, name in enumerate(GLOBAL_VAR.PCRASTER_TOOLCHAIN):
            if name in dictToolPaths:
                self.listFiles[index] = dictToolPaths[name][0].text()
                
                         
    def checkCurrentPath(self, path):
        '''
        Checks the path "path" and configure the ProfileDialog.
        The user should recognize whether it is an existing profile, otherwise
        he can select "create new" and start the wizard.
        
        a profile should contain a folder called .settings including settings.xml,
        a folder called maps including all maps and lookup tables, *.tss files etc; 
        we will check if those two folders exist
        '''
        if QDir(path).exists():
            self.lastDir = path
            self.setCurrentProfilePath(path)
            if  QDir(path + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER).exists()\
            and QFile(path + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER + "/" + GLOBAL_VAR.MAIN_SETTING_FILE).exists()\
            and (
                 QDir(path + "/" + GLOBAL_VAR.ORIGINAL_MAP_FOLDER).exists()\
                 or 
                 QDir(path + "/" + GLOBAL_VAR.OLDNAME_ORIGINAL_MAP_FOLDER).exists()):
                return True
            else:
                return False
            
            
    def checkPCRasterPath(self, path):
        ok = False
        if QDir(path).exists() and not path == '':
            if self.checkForPCRasterTools(path):
                Settings().write("pcraster_folder_path", path)
                ok = True
        else:
            (found_flag, path) = self.checkEnv()
            if found_flag:
                Settings().write("pcraster_folder_path", path)
                ok = True
        return ok
    
    def checkEnv(self):
        s = ""
        path = ""
        foundFlag = False
        for s in QProcess().systemEnvironment():
            s = qt_to_str(s)
            if foundFlag:
                break
            if s.startswith("PATH"):
                path_parts = s.split(";")
                for path in path_parts:
                    if "pcraster" in path.lower():
                        path = path.replace("/bin", "")
                        path = path.replace("\\bin", "")
                        break
        return (foundFlag , path)       

    def checkForPCRasterTools(self):
        foundFlag = True
        pcraster_tools_list = []

        for tool in GLOBAL_VAR.PCRASTER_TOOLCHAIN:
            if os.name == 'nt':
                tool += '.exe'
            pcraster_tools_list.append(tool)
        
        for index, exe in enumerate(pcraster_tools_list):
            if os.name == 'nt':
                exe = exe.replace('.exe','')
            tool_path = qt_to_str(Settings().read(exe + "_path", ""))
            self.listFiles[index] = tool_path
            
        
        return foundFlag

            
    def setCurrentProfilePath(self, path):
        DebugAndLog().writeLog("setCurrentProfilePath(self, path)", path)
        self.path2CurrentProfileDir.setPath(path)
        self.path2MainMapDir.setPath(path + "/" + GLOBAL_VAR.ORIGINAL_MAP_FOLDER)
        self.setMainXMLFile(path + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER \
                            + "/" + GLOBAL_VAR.MAIN_SETTING_FILE)
        
#        DebugAndLog.setFile(str(path) + "/lucia.log")

    def getCurrentProfilePath(self):
        return self.path2CurrentProfileDir.absolutePath()
    
    def getCurrentProfileDir(self):
        return self.path2CurrentProfileDir
    
    
    def getMainXMLFile(self):
        return self.path2CurrentMainXMLFile

    def setMainXMLFile(self, path2File):
        self.path2CurrentMainXMLFile.setFileName(path2File)
    
    def newScenario(self, name):
        ''' create an new dir, copying all necessary files from base
        and generate the new xml-file for this scenario
        it will not make the entry in the MAIN-XML file'''
        error = None
        DebugAndLog().writeLog("def newScenario(self, name):", name)
        newScenarioPath = self.getCurrentProfilePath() + u"/" + name
        newScenarioMapPath = newScenarioPath + u"/maps"
        try:
            QDir().mkdir(newScenarioPath)
            QDir().mkdir(newScenarioMapPath)
            newSettingsFile = QFile(newScenarioPath + u"/settings.xml")
            for mapFile in QDir(self.path2MainMapDir).entryList():
                srcFile = QDir(self.path2MainMapDir).absoluteFilePath(mapFile)
                dstFile = QFile(newScenarioMapPath + u"/" + mapFile).fileName()
                QFile().copy(srcFile, dstFile)
        
        except (OSError) as e:
            error = u"Copy map Dir:\n%s" % str(e)
            return False, error
        try:
            newSettingsFile.open(QIODevice.WriteOnly)
            textStream = QTextStream(newSettingsFile)
            textStream << Settings().newScenarioXml(name)
        except (OSError) as e:
            error = u"Create new scenario Error\n%s" % str(e)
        finally:
            newSettingsFile.close()
            
        if error is not None:
            return False, error
        return True, u"New scenario created"
    
    def getMapDirPath(self):
        return self._mapDirPath
    
                
    def createNewProfile(self, projectName, inputFolder):
        if not QDir(self.getCurrentProfilePath()).exists():
            try:
                QDir().mkpath(self.getCurrentProfilePath())
            except IOError as e:
                    return False, u"Error" + __name__ + str(e)

        ### Maps- etc. path and copying into new profile folder

        if QDir(inputFolder).exists():
            #source folder, selected from user
            srcMapDir = QDir(inputFolder)
            try:
                # new target folder in new e folder
                QDir(self.getCurrentProfilePath()).mkdir(GLOBAL_VAR.ORIGINAL_MAP_FOLDER)
                # copy all files 
                for file in srcMapDir.entryList():
                    srcFile = srcMapDir.absoluteFilePath(file)
                    dstPath = self.getCurrentProfilePath() + "/" + GLOBAL_VAR.ORIGINAL_MAP_FOLDER + "/" + file
                    dstFile = QFile(dstPath)
                    DebugAndLog.writeLog("src", srcFile, "    dest:", dstFile.fileName())
                    QFile().copy(srcFile, dstFile.fileName())
            except IOError as e:
                return False, "Error" + __name__ + str(e)
        # create .settings folder
        if not QDir(self.getCurrentProfilePath() + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER).exists():
            QDir().mkdir(self.getCurrentProfilePath() + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER)
        self.path2CurrentProfileSettingsDir = QDir(self.getCurrentProfilePath() + "/" + GLOBAL_VAR.MAIN_SETTINGS_FOLDER) 
        
        ok, error = self.createConfigXml(projectName)
        return ok, error

    def getScenarioNodes(self, name):
        try:
            mainDoom = self.getDom(self.getMainXMLFile())
            nodeList = mainDoom.elementsByTagName(name) 
        except AttributeError as e:
            DebugAndLog().writeLog("getScenarioNodes failed", str(e))
            Settings().write("show_select_profile", "True")
            nodeList = None 
        return nodeList
    
    def deleteScenarioNameFromXML(self, currentProjectDir, scenarios):
        mainDom = QDomDocument()
        mainDom.setContent(self.getConfigXmlString(currentProjectDir.path(), currentProjectDir.dirName()))
        for scenario in scenarios:
            element = mainDom.createElement("scenario")        
            n = mainDom.createAttribute("name")
            n.setValue(scenario)
            p = mainDom.createAttribute("path")
            p.setValue("../%s" % scenario)
            a = mainDom.createAttribute("active")
            a.setValue("no")
            element.setAttributeNode(n)
            element.setAttributeNode(p)
            element.setAttributeNode(a)
             
            nodeList = mainDom.elementsByTagName("project") 
            
            for index in range(nodeList.count()):
                nodeList.item(index).appendChild(element)
#        print(mainDom.toString(1))
        self.writeDom(self.getMainXMLFile(), mainDom)
        

    def changeScenarioNameInXMLFile(self, pathName, name):
        path = self.getCurrentProfilePath() + "/" + name + "/" +GLOBAL_VAR.SCENARIO_SETTING_FILE
        file = QFile(path)        
        if file.exists():
            mainDom = self.getDom(file)
            nodeList = mainDom.elementsByTagName("scenario")
            
            for i in range(nodeList.count()):
                #.toElement().tagName()
                n = nodeList.item(i)
                scenarioAttribute = n.attributes()
                nameNode = scenarioAttribute.namedItem("name")
                nameNode.setNodeValue(name)
                break;
                
            self.writeDom(file, mainDom)    
            
                

    def createNewScenario(self, name, new_scenario=True):
        if new_scenario:
            
            ok , error = self.newScenario(name)
        else:
            ok = True
        if ok:
            self.dirty = True
            mainDom = self.getDom(self.getMainXMLFile())
            nodeList = self.getScenarioNodes("scenario")   
            
            for i in range(nodeList.count()):
                #.toElement().tagName()
                n = nodeList.item(i)
                scenarioAttribute = n.attributes()
                nameNode = scenarioAttribute.namedItem("name")
                if nameNode.nodeValue() == name:
                    # if ne name is in use call it self again till the Name is ok 
                    if not self.createNewScenario("%s :Name is already in use" % name):
                        return
                    else: break
                    
                
            e = mainDom.createElement("scenario")
            
            n = mainDom.createAttribute("name")
            n.setValue(name)
            p = mainDom.createAttribute("path")
            p.setValue("../%s" % name)
            a = mainDom.createAttribute("active")
            a.setValue("no")
            e.setAttributeNode(n)
            e.setAttributeNode(p)
            e.setAttributeNode(a)
             
            nodeList = mainDom.elementsByTagName("project") 
            
            for node in range(nodeList.count()):
                nodeList.item(node).appendChild(e)
            
            self.writeDom(self.getMainXMLFile(), mainDom)
            
    ##################################################################################            
    def createConfigXml(self, projectName):
        error = ""
        try:
            self.path2CurrentProfileSettingsFile = QFile(self.path2CurrentProfileSettingsDir.absolutePath() + "/configuration.xml")
            self.path2CurrentProfileSettingsFile.open(QIODevice.WriteOnly | QIODevice.Truncate)
            textStream = QTextStream(self.path2CurrentProfileSettingsFile)
            textStream << self.getConfigXmlString(self.path2CurrentProfileDir.path(), projectName)

        except (IOError) as e:
            error =u"in createConfigXml %s" % e
            return False, error
        finally:
            self.path2CurrentProfileSettingsFile.close()
#            SOMETHING IS NOT RIGHT HERE
#        self._mainXMLFile = os.getcwd() + "/configuration.xml" 
        return True, error
    
    def getConfigXmlString(self, path, projectName):
        configXml = u"<?xml version='1.0' encoding='UTF-8'?>\n\
                    <!DOCTYPE LUCIA>\n\
                    <LUCIA VERSION='%s'>\n\
                    <project path='%s' name='%s' >\n\
                    </project>\n\
                    </LUCIA>" % (GLOBAL_VAR.SCENARIO_SETTINGS_XML_VERSION , path,  projectName)
        dom = QDomDocument(configXml)
        dom.setContent(configXml)
        configXml = dom.toString(1)
        return configXml   

    @staticmethod
    def getDom(xmlFile):
        dom = QDomDocument()
        text = ''
        error = None
        try:
            if not xmlFile.exists():
                raise IOError("no filename specified for loading")
            if not xmlFile.open(QIODevice.ReadOnly):
                raise IOError(xmlFile.errorString())
            #while not xmlFile.atEnd():
            #    text += str(xmlFile.readLine(),'utf-8')
            text = qt_to_str(xmlFile.readAll())
            if not dom.setContent(text):
                raise ValueError("Could not parse XML" + file)
        except (IOError, OSError, ValueError) as e:
            error = "Failed to import: %s" % e
        finally:
            if xmlFile is not None:
                xmlFile.close()
            if error is not None:
                return False, error 
        return dom
    
    @staticmethod   
    def writeDom(xmlFile, dom):
        error = None
        try:
            if not xmlFile.open(QIODevice.WriteOnly):
                raise IOError(xmlFile.errorString())
            stream = QTextStream(xmlFile)
            stream << dom.toString(1)
        except (IOError,OSError,ValueError) as e:
            error = "Failed to write: %s" % (e)
        finally:
            if xmlFile is not None:
                xmlFile.close()
                if error is not None:
                    return False, error
                return True, "Load"