
def flatten(S):
    count +=1
    if S == []:
        return S
    if isinstance(S[0], list):
        return flatten(S[0]) + flatten(S[1:])
    return S[:1] + flatten(S[1:])


def p(l, count):
    global index
    for i in l:
        if isinstance(i, list):
            count +=1
            p(i, count)
            count -=1
        else:
            index +=1
            print(index)
            
#             print("-"*count + i)

if __name__ == "__main__":
    d = [["1", ["1.1", "1.2", "1.3"], "2", ["3.1", "3.2", "3.3", ["3.4.1", "3.4.2"], "5"], "6"]]
    tabList = [ ["Start"],
            ["Maps",["Land use change", "Lookup Generator", ["LUT1", "LUT2", "LUT3"]]] ,
            ["Management",["Burning", "Fertiliser", "Manure", "Rubber","Weeds","Planting design", "Irrigation", "Physiological stress", "Harvest Residues"]],
            ["Land cover",[ "Assimilates", "Plant NPK", "Plant Quality", "Canopy structure", "Present vegetation", "Soil under LU", "Plant Impact", "Litter initialisation"]],
            ["Soil", ["SOM"]],
            ["Weather"],
            ["Output"],
            ["Sensitivity"]]
    index = 0
    p(tabList, 0)

        
        
    
