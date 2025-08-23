from numpy import loadtxt, savetxt
import os

from src.data.PedoTransfer import calculatePedoTransferH1,  calculatePedoTransferH2


def generateAndManipulate_LUT(fileName,
                              num_array,
                              sensi_list,
                              format_count,
                              sensitivity_dict,
                              fmt_str,
                              extra_update_params=None):
    #    import pdb
    #    pdb.set_trace()
    
    # extra_update_params is a list of lists of lists that holds the dependent
    # parameter values that depend on the variable used in sensitivity or monte
    # carlo analysis. It has the form:
    # [[index at which to change the num_array (dependent parameter 0), 
    # [values corresponding to sensi_list]],.., [index at which to change the 
    # num_array (dependent parameter N), [values corresponding to sensi_list]]]

    ok = False
    row = sensitivity_dict["column"]

    if row == -1:
        raise ValueError('Variable \'column\' has not been updated in the '
                         'createLookUpTable function!')

    line = sensitivity_dict["line"]
    destination_folder = sensitivity_dict["destination_folder"]

    for index in range(len(sensi_list)):
        value = sensi_list[index]
        line_count = len(num_array)
        if line <= line_count and line > 0:
            row_count = len(num_array[line])
            if row <= row_count and row > 0:
                s = str(fileName).replace(".lut", "{0}.lut".format(index))
                b = os.path.basename(s)
                s = os.path.join(destination_folder, b)
                s = os.path.normpath(s)
                if os.path.exists(s):
                    num_array = loadtxt(s)
                
                num_array[line, row] = value
                
                if extra_update_params is not None:
                    for prm_list in extra_update_params:
                        num_array[line, prm_list[0]] = prm_list[1][index]

                savetxt(s, num_array, fmt=fmt_str)

                ok = True
    return ok


def generateAndManipulate_LUT_SOIL(tuple_index, fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str):
    pedoH1Input = tuple_index[0]
    pedoH1Output = tuple_index[1]

    pedoH2Input = tuple_index[2]
    pedoH2Output = tuple_index[3]

    line_count = len(num_array)
    line = sensitivity_dict["line"]
    column = sensitivity_dict["column"]
    destination_folder = sensitivity_dict["destination_folder"]

    ok = False
    for index in range(len(sensi_list)):
        value = sensi_list[index]

        if line <= line_count and line > 0:
            row_count = len(num_array[line])
            if column <= row_count and column > 0:
                # print('LUT_SOIL value: %0.5f, line: %d, row: %d' % (value,
                # line, column))
                num_array[line][column] = value
                digits = 4
                # diese Zeile muss mit den jeweiligen Parametern an die PedoTransfer Funktionen geschickt werden.
                # das Extrahieren der Paramter sollte irgendiwe generisch von s
                # aber wie ...
                # Vergleich in SoilData !!!!
                # calculatePedroTransferValues
#                 print(num_array[line])
                l = num_array[line]
                pedoValues = calculatePedoTransferH1(sand=float(l[pedoH1Input['paraSandTop']]),
                                                     clay=float(
                                                         l[pedoH1Input['paraClayTop']]),
                                                     corg=float(
                                                         l[pedoH1Input['paraCorgTop']]),
                                                     densityFactor=float(
                                                         l[pedoH1Input['paraDensityFactorTop']]),
                                                     stonesVol=float(l[pedoH1Input['paraStonesTop']]))
        #
                # set values for H1
                l[pedoH1Output['pedoTransBDTop']] = round(
                    pedoValues['bd'], digits)  # bdH1,2)
                l[pedoH1Output['pedoTransTpvTop']] = round(
                    pedoValues['saturationAdj'], digits)  # saturationAdjH1
                l[pedoH1Output['pedoTransFcTop']] = round(
                    pedoValues['fcApprox2'], digits)  # fcApprox2H1
                l[pedoH1Output['pedoTransPwpTop']] = round(
                    pedoValues['pwp'], digits)  # pwpH1
                l[pedoH1Output['pedoTransLamdatop']] = round(
                    pedoValues['lambda'], digits)  # lambdaH1
                l[pedoH1Output['pedoTransKsatTop']] = round(
                    pedoValues['kSat'], digits)  # kSatH1
                l[pedoH1Output['pedoTransPsiETop']] = round(
                    pedoValues['psiEApprox2'], digits)  # psiEApprox2H1
                l[pedoH1Output['pedoTransPsiESub']] = round(
                    pedoValues['psiEApprox2'], digits)  # psiEApprox2H1

                pedoValues = calculatePedoTransferH2(sand=float(l[pedoH2Input['paraSandSub']]),
                                                     clay=float(
                                                         l[pedoH2Input['paraClaySub']]),
                                                     corg=float(
                                                         l[pedoH2Input['paraCorgSub']]),
                                                     densityFactor=float(
                                                         l[pedoH2Input['paraDensityFactorSub']]),
                                                     stonesVol=float(l[pedoH2Input['paraStonesSub']]))

                # set values for H2
                l[pedoH2Output['pedoTransBDSub']] = round(
                    pedoValues['bd'], digits)
                l[pedoH2Output['pedoTransTpvSub']] = round(
                    pedoValues['saturationAdj'], digits)  # saturationAdjH2
                l[pedoH2Output['pedoTransFcSub']] = round(
                    pedoValues['fcApprox2'], digits)  # fcApprox2H2
                l[pedoH2Output['pedoTransPwpSub']] = round(
                    pedoValues['pwp'], digits)  # pwpH2
                l[pedoH2Output['pedoTransLamdaSub']] = round(
                    pedoValues['lambda'], digits)  # lambdaH2
                l[pedoH2Output['pedoTransKsatSub']] = round(
                    pedoValues['kSat'], digits)  # ksatH2

                s = str(fileName).replace(".lut", "{0}.lut".format(index))
                b = os.path.basename(s)
                s = os.path.join(destination_folder, b)
                s = os.path.normpath(s)
                if os.path.exists(s):
                    num_array = loadtxt(s)
                    num_array[line][column] = value
                    savetxt(s, num_array, fmt=fmt_str)
                else:
                    savetxt(s, num_array, fmt=fmt_str)
                ok = True

    return ok
