# Equations from Saxton & Rawls (2006), SPAW model
# SPAW computations
# Inputs needed from dynamic Lucia:

#SandTop --> sand[H]
#ClayTop --> clay[H]
#Corg_Top --> c_org[H]
#DensityFactor from GUI to initial --> bd_factor[H]
#StonesTop from initial --> stones[H]
    
for H in range(total_H):
    som[H] = c_org[H] * 1.724
    pwpApprox[H] = - 0.024 * sand[H] + 0.487 * clay[H] + 0.006 * som[H] + 0.005 * sand[H] * som[H] - 0.013 * clay[H] * som[H] + 0.068 * sand[H] * clay[H] + 0.031 # [dec% vol]
    self.pwp[H] = pwpApprox[H] + 0.14 * pwpApprox[H] - 0.02 # [dec% vol]
    fcApprox1[H] = - 0.251 * sand[H] + 0.195 * clay[H] + 0.011 * som[H] + 0.006 * sand[H] * som[H] - 0.027 * clay[H] * som[H] + 0.452 * sand[H] * clay[H] + 0.299 # [dec % vol]
    self.fc[H]= fcApprox1[H] + (1.283 * fcApprox1[H] * fcApprox1[H] - 0.374 * fcApprox1[H] - 0.015) # [dec % vol]
    acApprox1[H] = 0.278 * sand[H] + 0.034 * clay[H] + 0.022 * som[H] - 0.018 * sand[H] * som[H] - 0.027 * clay[H] * som[H] - 0.584 * sand[H] * clay[H] + 0.078  # [dec % vol]
    acApprox2[H] = acApprox1[H] + (0.636 * acApprox1[H] - 0.107) # [dec % vol]
    ACandFC[H] = acApprox2[H] + self.fc[H] # [dec % vol]
    sandAdjFactor[H] = - 0.097 * sand[H] + 0.043
    self.tpv_rel[H] = ACandFC[H] + sandAdjFactor[H] # [dec % vol]
    bdMatrixOM[H] = (1 - self.tpv_rel[H]) * 2.65    # [Mg / m^3]
    bdMat[H] = bdMatrixOM[H] * bd_factor[H]    # [Mg / m^3]
    tpv[H] = 1 - (bdMat[H] / 2.65)
    porosChangeFactor[H] = max(0, 1 - bdMat[H] / 2.65) - (1 - bdMatrixOM[H] / 2.65)
    fc[H] = self.fc[H] + 0.2 * porosChangeFactor[H] # [dec %]
    acCompacted[H] = tpv[H] - fc[H]
    self.lambda_[H] =  (math.log(fc[H]) - math.log(self.pwp[H])) / (math.log(1500) - math.log(33))
    stonesWt[H] = stonesVol[H] / ((- bdMatrixOM[H] / 2.65) * stonesVol[H] + stonesVol[H] + bdMatrixOM[H] / 2.65)
    gravelRedFactorKsat[H] = (1 - stonesWt[H]) / (1 - stonesWt[H] * (1 - 1.5 * (bdMat[H] / 2.65)))
    self.ksat[H] = 1930 * acCompacted[H] ** (3 - self.lambda_[H]) * gravelRedFactorKsat[H] * 24
    TensionB = (math.log(1500) - math.log(33)) / (math.log(fc[H]) - math.log(self.pwp[H]))
    TensionA = math.exp(math.log(33) + (TensionB * math.log(fc[H])))
    psiEApprox1[H] = - 21.674 * sand[H] - 27.932 * clay[H] - 81.975 * acCompacted[H] + 71.121 * sand[H] * acCompacted[H] + 8.294 * clay[H] * acCompacted[H] + 14.05 * sand[H] * clay[H] + 27.161
    self.psi_e[H] = max(0.001, psiEApprox1[H] + 0.02 * psiEApprox1[H] ** 2 - 0.113 * psiEApprox1[H] - 0.7)
    avFC[H] = (fc[H] - self.pwp[H]) * (1 - stonesVol[H])
    self.bd[H] = stonesVol[H] * 2.65 + (1 - stonesVol[H]) * bdMat[H]
    airEntryToFC[H] = fc[H] - (10 - 33) * (tpv[H] - fc[H]) / (33 - self.psi_e[H])

#Outputs
#bdH1 (PTF), self.BDTop, self.BDSub (lucia) --> self.bd[H]
#saturationAdjH1 (PTF), TPVTop_rel (lucia) --> self.tpv_rel[H]

# tpv already existis in PTF, but is not the same as TPVTop/Sub in Lucia! tpv_rel is used in lucia leaching part. So we keep tpv_rel here and convert it to tpv in lucia.
# However, one of both tpv needs to be renamed!
self.tpv[H] = self.tpv_rel[H] * self.thickness[H] * 10     # [mm]

# Renamed parameters:
# fcApprox2H1, self.FCTop --> self.fc[H]
# pwpH1, PWPTop --> self.pwp[H]
# lambdaH1, lambdaTop --> self.lambda_[H]
# kSatH1, KsatTop --> self.ksat[H]
# psiEApprox2H1, self.PsiETop --> self.psi_e[H]
