from PyQt5.QtCore import QFile, QDir, QFileInfo

def copyDir(source, destination, override):
    
    directory = QDir(source);
    error = False

    if not directory.exists():
        return False
    
    filter = [ "*.out" ]
    dirs = directory.entryList(QDir.AllDirs | QDir.Hidden | QDir.NoDotAndDotDot)
    files = directory.entryList(QDir.Files | QDir.Hidden | QDir.NoDotAndDotDot)
    
    for d in dirs:
        if not QFileInfo(directory.path() + "/" + d).isDir():
            continue
           
        if d != u'maps':
            continue
        
        temp = QDir(destination + "/" + d)
        temp.mkpath(temp.path())

        if not copyDir(directory.path() + "/" + d, destination + "/" + d, override):
            error = True

    for f in files:
        tempFile = QFile(directory.path() + "/" + f)

        if QFileInfo(directory.path() + "/" + f).isDir():
            continue
        
        destFile = QFile(destination + "/" + directory.relativeFilePath(tempFile.fileName()))
        
        if destFile.exists() and override: 
            destFile.remove()

        if not tempFile.copy(destination + "/" + directory.relativeFilePath(tempFile.fileName())):
            error = True

    return not error
