# -*- coding: utf-8 -*-
"""
Created on Mon Jul 10 20:19:11 2017

@author: Faizan
"""
from __future__ import division

import numpy as np
from pcraster import pcr2numpy, numpy2pcr, scalar, cellarea

try:
    from src.pyLivSim.LivSim import Herd
    from src.pyLivSim.Cattle import Cow, Bull
    from src.pyLivSim.InitLivSimExcel import InitLivSim
    from src.pyLivSim.OutputLivSim import (OutputCow, OutputBull, WriteOutput)
    from src.pyLivSim.GHG_emissions import Tier2_livestock
    

except ImportError:
    from GHG_emissions import Tier2_livestock
    from LivSim import Herd
    from Cattle import Cow, Bull
    from InitLivSimExcel import InitLivSim
    from OutputLivSim import (OutputCow, OutputBull, WriteOutput)

class HerdModif(Herd):
    '''Same things as Herd but with an extra method to simulate a month only
    '''

    def __init__(self, init_livsim, sim_length, GHG=False):
        super(HerdModif, self).__init__(init_livsim=init_livsim,
                                        sim_length=sim_length,
                                        GHG=GHG)
        
        self.herd_id = 0
        self.output_cows = None
        return

    def setHerdId(self, herd_id):
        self.herd_id = herd_id
        
    
    def run_single_month_LivSim(self, month, year):
        self.run_herd(month=month,
                      year=year,
                      output_cows=self.output_cows)
        return

    def getAnimalIds(self):
        return [cow.id for cow in self.cows]

    def herd_contains_animal(self, a_id):
        return a_id in self.getAnimalIds()

    def getAnimalParameter(self, id, parameter):
        '''Get value of the 'parameter' for a given 'id' in 'herd' at the 
        current state
        '''

        id = int(id)
        parameter = str(parameter)
        prm_val = None

        for cow in self.cows:
            if int(cow.id) == id:
                prm_val = getattr(cow, parameter)
                break

        return prm_val

    def getAnimalReplaced(self, id):
        _id = int(id)
        for cow in self.cows:
            if (int(cow.id) == _id):
                return cow.replaced

        return 0

    def setAnimalAsReplaced(self, id):
        '''At the current state of simulation replace the animal so that it is
        not a part of the simulation anymore
        '''
        id = int(id)
        replace_succ = False

        for cow in self.cows:
            if (int(cow.id) == id) and (int(cow.replaced) == 0):
                cow.replaced = 1
                self.herd_size -= 1
                replace_succ = True
                break

        return replace_succ

    def updateAnimal(self,
                  id,
                  breed,
                  sex,
                  age,
                  bw,
                  gestating,
                  lactating,
                  pregind,
                  calvind,
                  lactind,
                  damid):
        
        for cow in self.cows:
            if (int(cow.id) == id):
                # Cattle
                cow.id = id
                cow.sex = sex
                cow.breed = sex
                cow.dam_id = damid
                cow.age = age
                cow.bw = bw
            
                if cow.sex == 1:
                # Cow
                    cow.gestating = gestating
                    cow.lactating = lactating
                    # The indices are specified in months in the interface and are here
                    # converted to years
                    cow.preg_ind = pregind / 12
                    cow.calv_ind = calvind / 12
                    cow.lact_ind = lactind / 12
                
                else:
                # Bull
                    pass

    def addAnimal(self,
                  id,
                  breed,
                  sex,
                  age,
                  bw,
                  gestating,
                  lactating,
                  pregind,
                  calvind,
                  lactind,
                  damid):
        '''Add a new animal based on input_pyLivSim.xlsx
        
        A modification of the Herd.compose_herd method
        '''

        id = int(id)
        sex = int(sex)

        cow_data = {}

        cow_data['id'] = id
        cow_data['breed'] = breed
        cow_data['sex'] = sex
        cow_data['age'] = age
        cow_data['bw'] = bw
        self.bw = bw
        cow_data['gestating'] = gestating
        cow_data['lactating'] = lactating
        cow_data['pregind'] = pregind
        cow_data['calvind'] = calvind
        cow_data['lactind'] = lactind
        cow_data['damid'] = damid

        sex = cow_data['sex']
        breed = cow_data['breed']
        # Call method to select the right sets of parameters for the current
        # animal
        afrc, param = self.assign_breed_values(sex=sex, breed=breed)
        if sex == 1:
            self.cows.append(Cow(new_born=False,
                                 cow_data=cow_data,
                                 afrc=afrc,
                                 param=param,
                                 nb_timesteps=self.number_of_months))
        elif sex == 0:
            self.cows.append(Bull(new_born=False,
                                  cow_data=cow_data,
                                  afrc=afrc,
                                  param=param,
                                  nb_timesteps=self.number_of_months))
        else:
            raise ValueError('sex can be 0 or 1 only!')

        if self.GHG:
            self.cows[-1].GHG = Tier2_livestock()
            
        self.herd_size += 1
        return


class LucParam:
    def __init__(self):
        self.name = None
        self.max_val = 0.0
        self.col = np.nan
        self.row = np.nan
        return


def mergeHerdIntoLIVSIM(livsim_herd, externalHerd):
    # those constants and defines are from helper_livsim_mpmas
    id_list = externalHerd['id']
    for index, the_id in enumerate(id_list):
        if livsim_herd.herd_contains_animal(the_id):
            print("UPDATE {}".format(the_id))
            livsim_herd.updateAnimal(id=the_id,
                                  breed=externalHerd[str(breed[MPMAS_INDEX])][index],
                                  sex=externalHerd[str(sex[MPMAS_INDEX])][index],
                                  age=externalHerd[str(age[MPMAS_INDEX])][index],
                                  bw=externalHerd[str(bw[MPMAS_INDEX])][index],
                                  gestating=externalHerd[str(gestating[MPMAS_INDEX])][index],
                                  lactating=externalHerd[str(lactating[MPMAS_INDEX])][index],
                                  pregind=externalHerd[str(pregnand[MPMAS_INDEX])][index],
                                  calvind=externalHerd[str(calv[MPMAS_INDEX])][index],
                                  lactind=externalHerd[str(lactind[MPMAS_INDEX])][index],
                                  damid=externalHerd[str(damid[MPMAS_INDEX])][index])
        else:
            print("ADD {}".format(the_id))
            livsim_herd.addAnimal(id=the_id,
                                  breed=externalHerd[str(breed[MPMAS_INDEX])][index],
                                  sex=externalHerd[str(sex[MPMAS_INDEX])][index],
                                  age=externalHerd[str(age[MPMAS_INDEX])][index],
                                  bw=externalHerd[str(bw[MPMAS_INDEX])][index],
                                  gestating=externalHerd[str(gestating[MPMAS_INDEX])][index],
                                  lactating=externalHerd[str(lactating[MPMAS_INDEX])][index],
                                  pregind=externalHerd[str(pregnand[MPMAS_INDEX])][index],
                                  calvind=externalHerd[str(calv[MPMAS_INDEX])][index],
                                  lactind=externalHerd[str(lactind[MPMAS_INDEX])][index],
                                  damid=externalHerd[str(damid[MPMAS_INDEX])][index])
            
        
        if externalHerd[str(removed[MPMAS_INDEX])][index] == 1:
            livsim_herd.setAnimalAsReplaced(the_id)

    return
            
#     livsim_herd.cows = livsim_herd.compose_herd(herd_data=externalHerd)
#     
#     #maybe this is enought !?!?!?!?
#     if livsim_herd.GHG:
#             for cow in livsim_herd.cows:
#                 cow.GHG = Tier2_livestock()
    


if __name__ == '__main__':

    path = r'input_pyLivSim.xlsx'
    init_livsim = InitLivSim(path)

    a_table = "herd_id;id;breed;sex;age;bw;gestating;lactating;pregind;calvind;lactind;damid;removed;milk;feeding_group_id\n"\
"300;1;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"\
"300;2;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"\
"300;3;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"\
"300;4;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"
# "300;5;Boran;0;5;350;0;0;0;0;0;0;0;0;1\n"\
# "300;6;Boran;0;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;7;Boran;0;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;8;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;9;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;10;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;11;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;12;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;13;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;14;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;15;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;16;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;17;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;18;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;19;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;20;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;21;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;22;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;23;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;24;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;25;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;26;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;27;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;28;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;29;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;30;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;31;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;32;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;33;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;34;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;35;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;36;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;37;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;38;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;39;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;40;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;41;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;42;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;43;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;44;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;45;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"

    a_d = convert_MPMAS_to_LIVSIM(a_table)

#     for k, v in a_d.iteritems():
#         print(k, v)
#         print([type(t) for t in v])
#         print('')
# 
#     print("##")
# 
#     for k, v in init_livsim.herd.iteritems():
#         print(k, v)
#         print([type(t) for t in v])
#         print('')
# 
#     print(50 * "##")
#     for k, v in init_livsim.__dict__.iteritems():
#         print(k, v)

    init_livsim.herd = a_d

    livsim_herd = HerdModif(init_livsim=init_livsim, sim_length=1, GHG=True)
    
    livsim_herd.output_cows = \
            [OutputCow(nb_timesteps=livsim_herd.number_of_months)
             if livsim_herd.cows[i].sex == 1 else
             OutputBull(nb_timesteps=livsim_herd.number_of_months)
             for i in range(livsim_herd.herd_size)]
            

    livsim_herd.run_single_month_LivSim(month=0, year=0)

    write_output = WriteOutput()
    write_output.write_output_full_livsim(herd=livsim_herd)

    l = getLIVSIM_herd_output_for_MPMAS(livsim_herd, herd_id=0)
    
    print(l)

    a_table = "herd_id;id;breed;sex;age;bw;gestating;lactating;pregind;calvind;lactind;damid;removed;milk;feeding_group_id\n"\
"300;1;Boran;1;4;350;0;0;0;0;0;0;1;0;1\n"\
"300;2;Boran;1;4;350;0;0;0;0;0;0;1;0;1\n"\
"300;3;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"\
"300;4;Boran;1;4;350;0;0;0;0;0;0;0;0;1\n"
# "300;5;Boran;0;5;350;0;0;0;0;0;0;0;0;1\n"\
# "300;6;Boran;0;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;7;Boran;0;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;8;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;9;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;10;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;11;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;12;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;13;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;14;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;15;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;16;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;17;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;18;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;19;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;20;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;21;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;22;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;23;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;24;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;25;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;26;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;27;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;28;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;29;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;30;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;31;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;32;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;33;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;34;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;35;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;36;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;37;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;38;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;39;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;40;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;41;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;42;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;43;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;44;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"\
# "300;45;Boran;1;1;50;0;0;0;0;0;0;0;0;2\n"

    
    a_d = convert_MPMAS_to_LIVSIM(a_table)
    
    mergeHerdToLIVSIM(a_d,livsim_herd) 
    

    livsim_herd.run_single_month_LivSim(month=1, year=0)

    write_output = WriteOutput()
    write_output.write_output_full_livsim(herd=livsim_herd)

    l = getLIVSIM_herd_output_for_MPMAS(livsim_herd, herd_id=0)

    print(l)

    print("")

























# def lucia_py_livsim_couple(first_livsim_run,
#                            sim_length,
#                            call_back_function,
#                            liv_sim_vars_dict,
#                            livsim_herd,
#                            externalHerd,
#                            curr_month,
#                            strt_year,
#                            curr_year,
#                            data_path,
#                            the_grazing_table=None):

#     call_back_function(("PP"))
#     val_exist_cond = False

#     agb_arr = pcr2numpy(liv_sim_vars_dict['AGB'], np.nan)
#     if True:  # not (externalHerd and the_grazing_table):
#         try:
#             n_cols = agb_arr.shape[1]
#             max_val_arg = np.nanargmax(agb_arr)

#             update_col = max_val_arg % n_cols
#             print("update_col" + str(update_col))
#             update_row = max_val_arg // n_cols
#             print("update_row" + str(update_row))
#             val_exist_cond = True
#         except ValueError as msg:
#             call_back_function(('Error while getting max_feed_value, '
#                                 'update row and col: ' +
#                                 str(msg)))
#             update_row = np.nan
#             update_col = np.nan

#     luc_params_dict = {}
#     if externalHerd:
#         if the_grazing_table:
#             d = convert_MPMAS_to_LIVSIM(the_grazing_table)
# #             print(d)
#             for param in liv_sim_vars_dict:
#                 _arr = pcr2numpy(liv_sim_vars_dict[param], np.nan)
#                 param_dict = fill_prio_param_vals_for_livsim(d, _arr)
# #                 print(param_dict)
    
#                 luc_params_dict[param] = param_dict
#     else:
#         # this is for later use
#         for param in liv_sim_vars_dict:
#             curr_luc_param = LucParam()
#             curr_luc_param.name = param

#             if val_exist_cond:
#                 _arr = pcr2numpy(liv_sim_vars_dict[param], np.nan)
#                 max_val = _arr[update_row, update_col]

#                 if np.isnan(max_val):
#                     call_back_function(('max_val is NaN for %s, '
#                                         'setting it to zero!') % param)
#                     max_val = 0.0

#             else:
#                 max_val = 0.0

#             curr_luc_param.max_val = max_val
#             curr_luc_param.col = update_col
#             curr_luc_param.row = update_row
            
#             luc_params_dict[param] = curr_luc_param

#     if first_livsim_run:
#         # Run LivSim for one month only
#         init_livsim = InitLivSim(data_path)
#         if externalHerd:
#             init_livsim.herd = externalHerd

#         livsim_herd = HerdModif(init_livsim=init_livsim,
#                                 sim_length=sim_length,
#                                 GHG=True)
        
#         # only if MPMAS is cpupled
#         if externalHerd:
#         # for now get the first element out of all herd ids...
#             herd_id =  getHerdIds(init_livsim.herd)[:1]
#             livsim_herd.setHerdId(herd_id)
        
#         livsim_herd.output_cows = \
#             [OutputCow(nb_timesteps=livsim_herd.number_of_months)
#              if livsim_herd.cows[i].sex == 1 else
#              OutputBull(nb_timesteps=livsim_herd.number_of_months)
#              for i in range(livsim_herd.herd_size)]
    
#         first_livsim_run = False
#     else:
#         if externalHerd:
#             call_back_function("SecondTime A {}".format(40*'#'))
#             mergeHerdIntoLIVSIM(livsim_herd ,externalHerd)

#     # Dont know what where i should get these from or loop?
#     # if these are many then for loops
#     # some are strs some are ints?
#     herd_id = '300'
#     feed_gr = 1
#     season = '1'
#     prio = '1'

#     if (curr_month == 1) and (curr_year == strt_year):
#         tot_bw = sum([cow.bw for cow in livsim_herd.cows])

#         if externalHerd and the_grazing_table:
#             # do we even need this? or it comes from MPMAS?
#             luc_params_dict['AGB'][herd_id][feed_gr][season][prio][0] = (
#                 0.03 * tot_bw)
#         else:
#             luc_params_dict['AGB'].max_val = 0.03 * tot_bw

#     past_dict = {'Pasture_1': '1'}

#     animal_classes = list(livsim_herd.feed_quantity.keys())

#     # update the feed information for each cow
#     for animal_class in animal_classes:
#         feed_dict = livsim_herd.feed_quantity[animal_class]
#         pasture_quantity_dict = feed_dict['3'][past_dict['Pasture_1']]

#         if externalHerd and the_grazing_table:
#             pasture_quantity_dict[(curr_month - 1)] = (
#                 luc_params_dict['AGB'][herd_id][feed_gr][season][prio][0])
#         else:
#             pasture_quantity_dict[(curr_month - 1)] = (
#                 luc_params_dict['AGB'].max_val)

#         call_back_function(('New %s pasture quantity: ' % animal_class) + 
#                            str(pasture_quantity_dict[(curr_month - 1)]))

#     pasture_quality_dict = \
#         livsim_herd.feed_quality['3'][past_dict['Pasture_1']]
    
#     # PKCP conc from max AGB cell to pasture_1 in LIVSIM dict (not: excel!)
#     if externalHerd and the_grazing_table:
#         pasture_quality_dict['P'][(curr_month - 1)] = (
#             luc_params_dict['P_Conc_AGB'][herd_id][feed_gr][season][prio][0])
#         pasture_quality_dict['K'][(curr_month - 1)] = (
#             luc_params_dict['K_Conc_AGB'][herd_id][feed_gr][season][prio][0])
#         pasture_quality_dict['CP'][(curr_month - 1)] = (
#             luc_params_dict['CP_Conc_AGB'][herd_id][feed_gr][season][prio][0])
#     else:
#         pasture_quality_dict['P'][(curr_month - 1)] = \
#             luc_params_dict['P_Conc_AGB'].max_val
#         pasture_quality_dict['K'][(curr_month - 1)] = \
#             luc_params_dict['K_Conc_AGB'].max_val
#         pasture_quality_dict['CP'][(curr_month - 1)] = \
#             luc_params_dict['CP_Conc_AGB'].max_val

#     call_back_function('New P conc in AGB: ' + 
#                        str(pasture_quality_dict['P'][(curr_month - 1)]))
#     call_back_function('New K conc in AGB: ' + 
#                        str(pasture_quality_dict['K'][(curr_month - 1)]))
#     call_back_function('New CP conc in AGB: ' + 
#                        str(pasture_quality_dict['CP'][(curr_month - 1)]))
        
#     livsim_herd.run_single_month_LivSim(month=(curr_month - 1),
#                                         year=(curr_year - strt_year))

#     write_output = WriteOutput()
#     write_output.write_output_full_livsim(herd=livsim_herd)

#     # get manure from each cow and add it to faec
#     # these can be several variables
#     # The following are all in kg / month
#     faec_dm = 0.0
#     faec_n = 0.0
#     faec_p = 0.0
#     faec_k = 0.0
    
#     urinary_n = 0.0
#     urinary_p = 0.0
#     urinary_k = 0.0
#     roughage_intake = 0.0
#     bw = 0.0
    
#     # Add up for all animals in the herd
#     for cow in livsim_herd.cows:
#         faec_dm += cow.output.faec_dm[(curr_month - 1)]
#         faec_n += cow.output.faec_n[(curr_month - 1)]
#         faec_p += cow.output.faec_p[(curr_month - 1)]
#         faec_k += cow.output.faec_k[(curr_month - 1)]

#         urinary_n += cow.output.urinary_n[(curr_month - 1)]
#         urinary_p += cow.output.urinary_p[(curr_month - 1)]
#         urinary_k += cow.output.urinary_k[(curr_month - 1)]
#         roughage_intake += cow.output.input_rough_dm[(curr_month - 1)]
#         bw += cow.output.bw[(curr_month - 1)]

#     call_back_function((('faec dm, N, P, K, urine N, P, K [kg/herd/month]: '
#                          '%f, %f, %f, %f, %f, %f, %f') %
#                         (faec_dm,
#                          faec_n,
#                          faec_p,
#                          faec_k,
#                          urinary_n,
#                          urinary_p,
#                          urinary_k)))

#     call_back_function('body weight [kg/herd]: %f' % bw)
#     call_back_function('update_row: %s' % str(update_row))
#     call_back_function('update_col: %s' % str(update_col))
            
#     liv_sim_dict = {}
#     liv_sim_dict['first_livsim_run'] = first_livsim_run
#     liv_sim_dict['livsim_herd'] = livsim_herd

#     liv_sim_dict['faec_dm'] = faec_dm
#     liv_sim_dict['faec_n'] = faec_n
#     liv_sim_dict['faec_p'] = faec_p
#     liv_sim_dict['faec_k'] = faec_k

#     liv_sim_dict['urinary_n'] = urinary_n
#     liv_sim_dict['urinary_p'] = urinary_p
#     liv_sim_dict['urinary_k'] = urinary_k
#     liv_sim_dict['roughage_intake'] = roughage_intake
    
#     liv_sim_dict['map_shape'] = agb_arr.shape
    
#     if externalHerd and the_grazing_table:
#         # for now update_row and update_row are input like this.
#         # we need to input them only once for a given herd_id, feed_gr,
#         # season and prio because all params have the same grazing table.
#         for param in luc_params_dict:
#             liv_sim_dict['pre_' + param] = (
#                 luc_params_dict[param][herd_id][feed_gr][season][prio][0])

#         liv_sim_dict['update_row'] = (
#             luc_params_dict[param][herd_id][feed_gr][season][prio][1])
#         liv_sim_dict['update_col'] = (
#             luc_params_dict[param][herd_id][feed_gr][season][prio][2])
#     else:
#         liv_sim_dict['update_row'] = update_row
#         liv_sim_dict['update_col'] = update_col
#         for param in luc_params_dict:
#             liv_sim_dict['pre_' + param] = luc_params_dict[param].max_val

#     return liv_sim_dict
