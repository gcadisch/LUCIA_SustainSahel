# -*- coding: utf-8 -*- 

import string
import codecs

from src.core.DebugOutput import DebugAndLog


def writeGUIReportLine(name, newLine, _luciaFile):
    try:
        newText = ""
        allLines = []
        with codecs.open(_luciaFile, 'r', encoding='utf-8') as luciaFile:
            allLines = luciaFile.readlines()
        
        for actLine in allLines:
            if "GUIReport=" in actLine and name in actLine:
                found = False
                for item in actLine.split(","):
                    if item == name:
                        newText += actLine + u"\n"
                        newText += newLine + u"\n"
                        found = True
                if not found:
                    newText += actLine
            else:
                newText += actLine
        
        with codecs.open(_luciaFile, 'w', encoding='utf-8') as luciaFile:
            luciaFile.write(newText)


    except (IOError) as e:
        DebugAndLog().writeLog("{0}".format(str(e)))



def writeLinelandCoverMaps(newLine, _luciaFile):
        try:
            allLines = []
            newText = ""
            with codecs.open(_luciaFile, 'r', encoding='utf-8') as luciaFile:
                
                allLines = luciaFile.readlines()
            
            for actLine in allLines:
    #            while not luciaFile.atEnd():
#                    actLine = luciaFile.readLine()
                ## here
                if "if(Year eq 1," in actLine:
                    newText += newLine + u"\n"
                    
                elif "if(Year eq" in actLine:
                    continue
                else:
                    newText += actLine
                    
            newText += u"\n"
            with codecs.open(_luciaFile, 'w', encoding='utf-8') as luciaFile:
                luciaFile.write(newText)
                
                
        except (IOError) as e:
            DebugAndLog().writeLog("{0}".format(str(e)))
   

def writeMainWindowValues(line, valueDict):
    newLine = line = str(line)
    try:
        
        for item in valueDict:
            if line.find(item) == 0:
                if valueDict[item] == u"Select...":
                    return  newLine
                else:  
                    # find the index of the =, we need everything beyond this index thats way +1
                    startString = line[0:line.find("=") + 1]
                    if ";" in line:
                        # find the index of the ; We need everything from this index including the ";"
                        endString = line[line.find(";"):]
                        
                    else:
                        return newLine
                    insertString = valueDict[item]
                    # dirty hack. This two strings should be exported with "," insted of "."
                    # ignore them while replacing "," as "." as decimal delimiter
                    if not "repmonthly=" in item and not "erosion=" in item:
                        if "," in insertString:
                            insertString = string.replace(insertString , ",", ".")
                            
                    newLine= startString + insertString  + endString
                    
                    return newLine
    except (UnicodeDecodeError) as why:
        DebugAndLog().writeLog("{0}".format(str(why)))   
    return  newLine
