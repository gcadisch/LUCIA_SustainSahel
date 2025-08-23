import re
import os
if __name__ == '__main__':
    
    # Liste zur LAufzeit im SKript generieren und dann hier einf�gen
    # siehe dazu LuciaMaster wie der DEbugMode gemacht wird mit 
    # locals() und __dict__() und alle filtern die pcraster._pcraster.Field sind. 
    # Diese Liste hier einf�gen.
    # Schauen ob es Parameter gibt die "self.T" oder so hei�en, also nut ein Buchstaben haben
    # die verusachen dsa auch True zu self.True geselfed wird ...
    
    # Hier den Pfad zu den Files angeben ....
    os.chdir("./test_pcr______")
    a_list = [ "C_in_Fodder", "Canopy_coverSpB_unshaded", "N_LeachLatOutSub", 
"LC_Intercropped", "areaReqSpB", "N_SoluteCon_Leach_Top", 
"P_min_Sub", "N_MinImm_Top", "FCSub", 
"CN_SoilLitterMetab_Sub", "TempLimTop", "P_LeachTopSub_Cum", 
"Burn", "StonesTop", "N_LeachLatOutSubPot", 
"PotDeep", "P_Soil_Stable_Sub", "SoilTTop", 
"Slow_C_Sub_Conc", "SoilLitterStruc2Active_C_Sub", "N_ExportedTot", 
"SurfLitterStruc2Slow_C", "PWPProfile", "ManureApp1_MetabShare", 
"ET0", "SedLoadLand_Cum", "LossBal"]
    old_content = ""
    new_content = []
    with open('luciaMasterIC_Ansatz7_Loop.py', 'r') as content_file:
        old_content = content_file.read()
    
    
    for para in a_list:
        #"gggg ?= StemLitterMetabIn_P sdfStemLitterMetabIn_Psfs sdfsdf "
        old_content = re.sub(r'([\s\(\/\-]+){0}([\w\s]*)'.format(para), r'\1self.{0}\2'.format(para), old_content)
        
#         
#     
    with open('luciaMasterIC_Ansatz7_Loop_Selfed.py', 'w') as content_file:
        content_file.write(old_content)
        
#     print("Ende")