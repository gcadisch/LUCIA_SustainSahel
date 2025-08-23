from __future__ import unicode_literals

class DebugAndLog(object):
    @staticmethod  
    def __init__():
        '''nothing happens in here'''
        pass
    
    @staticmethod  
    def setFile(filename):
        '''create the logfile
        the logfile will be start from scratch at 
        every restart of the program
        @param fileName: pass an absolute filename to this function
        '''
        global g_lucia_debug_filename
        g_lucia_debug_filename = str(filename)

        # create the file
        try:
            f = open(g_lucia_debug_filename, "w+")
            f.close()
        except:
            print("Could not open log file " + self.filename + " for writing.")
   
    @staticmethod
    def dBug(*message):
        '''echo debug messages on screen while developing
        @param message can be a list of strings
        '''
        return

    @staticmethod
    def writeLog(*message):
        '''echo debug messages in an file while the program is running 
        @param message can be a list of strings
        '''
        global g_lucia_debug_filename

        try:
            with open(g_lucia_debug_filename, "a+") as f:
                for m in message:
                    f.write(str(m) + "\n")
                f.close()
        except:
            print(str(m) + "\n")
