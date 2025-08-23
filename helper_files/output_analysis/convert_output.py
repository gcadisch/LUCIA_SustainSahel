import numpy as np
import os
########### USER INPUT ###################
# Important: Place folder with Ucode inputs in Lucia /maps folder
# Number of test points from LUCIA run
TP_number = 9
#########################################
cur_path = os.path.dirname(__file__)
# USER: Enter relative path from /maps folder to LUCIA output files
out_file_1 = os.path.relpath('./Outputs/yCSC_p.out', cur_path)
# Read LUCIA output files for maize yields SC (deleting top rows)
yCSC_data = np.genfromtxt(out_file_1, skip_header = (TP_number + 3))
# USER: Enter coordinates (col, rows starting from 1)
yM2011_FC = yCSC_data.item((275, 1))
yM2011_GC = yCSC_data.item((275, 4))
yM2011_RC = yCSC_data.item((275, 7))
yM2013_FC = yCSC_data.item((640, 1))
yM2013_GC = yCSC_data.item((640, 4))
yM2013_RC = yCSC_data.item((640, 7))
yMSC_arr = np.array([yM2011_FC, yM2011_GC, yM2011_RC, yM2013_FC, yM2013_GC, yM2013_RC])
yMSC_arr2 = yMSC_arr.reshape(6,1)
np.savetxt("yCSC_data.tss", yMSC_arr2, fmt='%.6e')
# np.savetxt("yCSC_data.tss", yMSC_arr2, fmt='%.6e', header = str("jif @\nStandardfile 0 1 6"), comments='')
# Hier entsteht am Schluss eine leere Zeile

# Read LUCIA output files for maize yields IC
out_file_2 = os.path.relpath('./Outputs/yCIC_p.out', cur_path)
yCIC_data = np.genfromtxt(out_file_2, skip_header = (TP_number + 3))
yM2011_FQ = yCIC_data.item((275, 2))
yM2011_GQ = yCIC_data.item((275, 5))
yM2011_RQ = yCIC_data.item((275, 8))
yM2013_FQ = yCIC_data.item((640, 2))
yM2013_GQ = yCIC_data.item((640, 5))
yM2013_RQ = yCIC_data.item((640, 6))
yMIC_arr = np.array([yM2011_FQ, yM2011_GQ, yM2011_RQ, yM2013_FQ, yM2013_GQ, yM2013_RQ])
yMIC_arr2 = yMIC_arr.reshape(6,1)
np.savetxt("yCIC_data.tss", yMIC_arr2, fmt='%.6e')

# Read LUCIA output files for bean yields SC
out_file_3 = os.path.relpath('./Outputs/secYSC_p.out', cur_path)
secYSC_data = np.genfromtxt(out_file_3, skip_header = (TP_number + 3))
yB2011_FC = secYSC_data.item((364, 1))
yB2011_GC = secYSC_data.item((364, 4))
yB2011_RC = secYSC_data.item((364, 7))
yB2013_FC = secYSC_data.item((729, 1))
yB2013_GC = secYSC_data.item((729, 4))
yB2013_RC = secYSC_data.item((729, 7))
yBSC_arr = np.array([yB2011_FC, yB2011_GC, yB2011_RC, yB2013_FC, yB2013_GC, yB2013_RC])
yBSC_arr2 = yBSC_arr.reshape(6,1)
np.savetxt("secYSC_data.tss", yBSC_arr2, fmt='%.6e')

# Read LUCIA output files for bean yields IC
out_file_4 = os.path.relpath('./Outputs/secYIC_p.out', cur_path)
secYIC_data = np.genfromtxt(out_file_4, skip_header = (TP_number + 3))
yB2011_FQ = secYIC_data.item((364, 2))
yB2011_GQ = secYIC_data.item((364, 5))
yB2011_RQ = secYIC_data.item((364, 8))
yB2013_FQ = secYIC_data.item((729, 2))
yB2013_GQ = secYIC_data.item((729, 5))
yB2013_RQ = secYIC_data.item((729, 8))
yBIC_arr = np.array([yB2011_FQ, yB2011_GQ, yB2011_RQ, yB2013_FQ, yB2013_GQ, yB2013_RQ])
yBIC_arr2 = yBIC_arr.reshape(6,1)
np.savetxt("secYIC_data.tss", yBIC_arr2, fmt='%.6e')
np.savetxt("ucodetest.tss", yBIC_arr2, fmt='%.6e')

print "done"
