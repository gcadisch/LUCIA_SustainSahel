import math
 
 
def calculatePedoTransferH1( **kwargs):
    errorString = ""
    sandH1 = kwargs["sand"]
    clayH1 = kwargs["clay"]
    corgH1 = kwargs["corg"]
    densityFactorH1 = kwargs["densityFactor"]
    stonesVolH1  = kwargs["stonesVol"]
     
     
    bdH1 = saturationAdjH1 = fcApprox2H1 = pwpH1 = lambdaH1 = kSatH1 = psiEApprox2H1 = None
     
    try:        
        # Equations from Saxton & Rawls (2006), SPAW model
        # SPAW computations H1
        somH1 = corgH1 * 1.724
        pwpApproxH1 = - 0.024 * sandH1 + 0.487 * clayH1 + 0.006 * somH1 + 0.005 * sandH1 * somH1 - 0.013 * clayH1 * somH1 + 0.068 * sandH1 * clayH1 + 0.031 # [dec% vol]
        pwpH1 = pwpApproxH1 + 0.14 * pwpApproxH1 - 0.02 # [dec% vol]
        fcApprox1H1 = - 0.251 * sandH1 + 0.195 * clayH1 + 0.011 * somH1 + 0.006 * sandH1 * somH1 - 0.027 * clayH1 * somH1 + 0.452 * sandH1 * clayH1 + 0.299 # [dec % vol]
        fcApprox2H1 = fcApprox1H1 + (1.283 * fcApprox1H1 * fcApprox1H1 - 0.374 * fcApprox1H1 - 0.015) # [dec % vol]
        acApprox1H1 = 0.278 * sandH1 + 0.034 * clayH1 + 0.022 * somH1 - 0.018 * sandH1 * somH1 - 0.027 * clayH1 * somH1 - 0.584 * sandH1 * clayH1 + 0.078  # [dec % vol]
        acApprox2H1 = acApprox1H1 + (0.636 * acApprox1H1 - 0.107) # [dec % vol]
        ACandFCH1 = acApprox2H1 + fcApprox2H1 # [dec % vol]
        sandAdjFactorH1 = - 0.097 * sandH1 + 0.043
        saturationAdjH1 = ACandFCH1 + sandAdjFactorH1 # [dec % vol]
        bdMatrixOMH1 = (1 - saturationAdjH1) * 2.65    # [Mg / m^3]
        bdMatH1 = bdMatrixOMH1 * densityFactorH1    # [Mg / m^3]
        tpvH1 = 1 - (bdMatH1 / 2.65)
        porosChangeFactorH1 = max(0, 1 - bdMatH1 / 2.65) - (1 - bdMatrixOMH1 / 2.65)
        fcH1 = fcApprox2H1 + 0.2 * porosChangeFactorH1 # [dec %]
        acCompactedH1 = tpvH1 - fcH1
        lambdaH1 =  (math.log(fcH1) - math.log(pwpH1)) / (math.log(1500) - math.log(33))
        stonesWtH1 = stonesVolH1 / ((- bdMatrixOMH1 / 2.65) * stonesVolH1 + stonesVolH1 + bdMatrixOMH1 / 2.65)
        gravelRedFactorKsatH1 = (1 - stonesWtH1) / (1 - stonesWtH1 * (1 - 1.5 * (bdMatH1 / 2.65)))
        kSatH1 = 1930 * acCompactedH1 ** (3 - lambdaH1) * gravelRedFactorKsatH1 * 24
        TensionB = (math.log(1500) - math.log(33)) / (math.log(fcH1) - math.log(pwpH1))
        TensionA = math.exp(math.log(33) + (TensionB * math.log(fcH1)))
        psiEApprox1H1 = - 21.674 * sandH1 - 27.932 * clayH1 - 81.975 * acCompactedH1 + 71.121 * sandH1 * acCompactedH1 + 8.294 * clayH1 * acCompactedH1 + 14.05 * sandH1 * clayH1 + 27.161
        psiEApprox2H1 = max(0.001, psiEApprox1H1 + 0.02 * psiEApprox1H1 ** 2 - 0.113 * psiEApprox1H1 - 0.7)
        avFCH1 = (fcH1 - pwpH1) * (1 - stonesVolH1)
        bdH1 = stonesVolH1 * 2.65 + (1 - stonesVolH1) * bdMatH1
        airEntryToFCH1 = fcH1 - (10 - 33) * (tpvH1 - fcH1) / (33 - psiEApprox2H1)

    except ValueError as e:
        errorString = str(e)
     
    returnDict = {'bd': bdH1, 
                  'saturationAdj': saturationAdjH1, 
                  'fcApprox2': fcApprox2H1, 
                  'pwp': pwpH1, 
                  'lambda': lambdaH1, 
                  'kSat': kSatH1, 
                  'psiEApprox2': psiEApprox2H1, 
                  'errorString': errorString} 
    return returnDict 
 
def calculatePedoTransferH2( **kwargs):
    errorString = ""
    sandH2 = kwargs["sand"]
    clayH2 = kwargs["clay"] 
    corgH2 = kwargs["corg"]
    densityFactorH2 = kwargs["densityFactor"] 
    stonesVolH2  = kwargs["stonesVol"]
     
    bdH2 = saturationAdjH2 = fcApprox2H2= pwpH2= lambdaH2 = ksatH2 = None
     
    try:
        # SPAW computations H2:
        somH2 = corgH2 * 1.724
        pwpApproxH2 = - 0.024 * sandH2 + 0.487 * clayH2 + 0.006 * somH2 + 0.005 * sandH2 * somH2 - 0.013 * clayH2 * somH2 + 0.068 * sandH2 * clayH2 + 0.031 # [dec% vol]
        pwpH2 = pwpApproxH2 + 0.14 * pwpApproxH2 - 0.02 # [dec% vol]
        fcApprox1H2 = - 0.251 * sandH2 + 0.195 * clayH2 + 0.011 * somH2 + 0.006 * sandH2 * somH2 - 0.027 * clayH2 * somH2 + 0.452 * sandH2 * clayH2 + 0.299 # [dec % vol]
        fcApprox2H2 = fcApprox1H2 + (1.283 * fcApprox1H2 * fcApprox1H2 - 0.374 * fcApprox1H2 - 0.015) # [dec % vol]
        acApprox1H2 = 0.278 * sandH2 + 0.034 * clayH2 + 0.022 * somH2 - 0.018 * sandH2 * somH2 - 0.027 * clayH2 * somH2 - 0.584 * sandH2 * clayH2 + 0.078  # [dec % vol]
        acApprox2H2 = acApprox1H2 + (0.636 * acApprox1H2 - 0.107) # [dec % vol]
        ACandFCH2 = acApprox2H2 + fcApprox2H2 # [dec % vol]
        sandAdjFactorH2 = - 0.097 * sandH2 + 0.043
        saturationAdjH2 = ACandFCH2 + sandAdjFactorH2 # [dec % vol]
        bdMatrixOMH2 = (1 - saturationAdjH2) * 2.65    # [Mg / m^3]
        bdMatH2 = bdMatrixOMH2 * densityFactorH2    # [Mg / m^3]
        tpvH2 = 1 - (bdMatH2 / 2.65)
        porosChangeFactorH2 = max(0, 1 - bdMatH2 / 2.65) - (1 - bdMatrixOMH2 / 2.65)
        fcH2 = fcApprox2H2 + 0.2 * porosChangeFactorH2 # [dec %]
        acCompactedH2 = tpvH2 - fcH2
        lambdaH2 =  (math.log(fcH2) - math.log(pwpH2)) / (math.log(1500) - math.log(33))
        stonesWtH2 = stonesVolH2 / ((- bdMatrixOMH2 / 2.65) * stonesVolH2 + stonesVolH2 + bdMatrixOMH2 / 2.65)
        gravelRedFactorKsatH2 = (1 - stonesWtH2) / (1 - stonesWtH2 * (1 - 1.5 * (bdMatH2 / 2.65)))
        kSatH2 = 1930 * acCompactedH2 ** (3 - lambdaH2) * gravelRedFactorKsatH2 * 24
        TensionB = (math.log(1500) - math.log(33)) / (math.log(fcH2) - math.log(pwpH2))
        TensionA = math.exp(math.log(33) + (TensionB * math.log(fcH2)))
        psiEApprox1H2 = - 21.674 * sandH2 - 27.932 * clayH2 - 81.975 * acCompactedH2 + 71.121 * sandH2 * acCompactedH2 + 8.294 * clayH2 * acCompactedH2 + 14.05 * sandH2 * clayH2 + 27.161
        psiEApprox2H2 = max(0.0001, psiEApprox1H2 + 0.02 * psiEApprox1H2 ** 2 - 0.113 * psiEApprox1H2 - 0.7)
        avFCH2 = (fcH2 - pwpH2) * (1 - stonesVolH2)
        bdH2 = stonesVolH2 * 2.65 + (1 - stonesVolH2) * bdMatH2
        airEntryToFCH2 = fcH2 - (10 - 33) * (tpvH2 - fcH2) / (33 - psiEApprox2H2)
         
    except ValueError as e:
        errorString = str(e)
     
    returnDict = {'bd': bdH2, 
                  'saturationAdj' : saturationAdjH2,
                  'fcApprox2' : fcApprox2H2, 
                  'pwp' : pwpH2, 
                  'lambda' : lambdaH2, 
                  'kSat' : kSatH2, 
                  'errorString' : errorString,
                  'psiEApprox2' :  psiEApprox2H2}
    return returnDict 
     
