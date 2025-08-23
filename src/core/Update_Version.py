# -*- coding: utf-8 -*- 
from __future__ import unicode_literals

if sys.version_info < (3, 0):
    from urllib import urlopen
else:
    from urllib.request import urlopen

TEST = "2.8.45.beta"

def getOnlineVersion():
        return_flag = False
        url = "http://lucia-web.uni-hohenheim.de/downloads/current_lucia.version" 
        html = version = "" 
        try: 
            html = urlopen(url).read()
        except (IOError, UnboundLocalError) as why:
            return (return_flag, version)
            
        # Ich erwarte die Zeile LUCIA_GUI_VERSION="X.Y.Z"
        # rpartition mach daraus ("LUCIA_GUI_VERSION", "=","X.Y.Z") 
        # oder ("", "=", "") im Fehler fall
        a_tuple = html.rpartition("=")
        
        if "LUCIA_GUI_VERSION" in a_tuple:
            version = str(a_tuple[2]).replace("\"", "")
            
            splitted_online =  version.split(".")
            splitted_local =  TEST.split(".")
            
            if (len(splitted_local) == 4) and (len(splitted_local) == len(splitted_online)):
                if splitted_local[0] != splitted_online[0] or splitted_local[1] != splitted_online[1]:
                     return_flag = True
                     
#             if version != GLOBAL_VAR.LUCIA_GUI_VERSION:
#                 return_flag = True
        return (return_flag, version)       
        
if __name__ == '__main__':
    print(getOnlineVersion())