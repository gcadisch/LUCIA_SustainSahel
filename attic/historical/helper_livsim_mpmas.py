import os
from InitLivSimExcel import InitLivSim
from OutputLivSim import (OutputCow, OutputBull, WriteOutput)
import numpy as np
import pickle

import csv
from StringIO import StringIO

np.set_printoptions(precision=3,
                    threshold=2000,
                    linewidth=200000,
                    formatter={'float': '{:0.3f}'.format})

MPMAS_INDEX = 0
LIVSIM_INDEX = 1 
TYPE_INDEX = 2   
# Note a Type with "False" is not used as an input. It is output from LIVSIM to MPMAS only !
herd_id_list = ["herd_id","herd_id", False]
id_list = ["id","id", long]
breed_list = ["breed","breed", str]
sex_list = ["sex","sex", long]
age_list = ["age","age", float]
bw_list = ["bw","bw", float]
gestating_list = ["gestating","gestating", bool]
lactating_list = ["lactating","lactating", bool]
pregnand_list = ["pregind", "preg_ind", long]
calv_list = ["calvind", "calv_ind", long]
lactind_list = ["lactind", "lact_ind", long]
damid_list = ["damid", "dam_id", long]
removed_list = ["removed", "removed", long]
milk_list = ["milk", "cum_milk_yield", False]
feeding_group_id_list = ["feeding_group_id", "feeding_group_id", long]
target_herd_list = ["target_herd", "target_herd", long]
replacement_age_bulls_list = ["replacement_age_bulls", "replacement_age_bulls", long]
max_open_list = ["max_open", "max_open", long]
max_bulls_list = ["max_bulls", "max_bulls", long]
max_age_cows_list = ["max_age_cows", "max_age_cows", long]
max_lact_list = ["max_lact", "max_lact", long]

#herd_id;id;breed;sex;age;bw;gestating;lactating;pregind;calvind;lactind;damid;milk
# version d: herd_id;id;breed;sex;age;bw;gestating;lactating;pregind;calvind;lactind;damid;removed;milk
constant_global_exchange_parameter_LIVSIM_MPMAS = [herd_id_list, id_list, breed_list, sex_list, age_list, 
                                                   bw_list, gestating_list, lactating_list, 
                                                   pregnand_list, calv_list, lactind_list, damid_list, 
                                                   removed_list, milk_list, feeding_group_id_list,
                                                   target_herd_list,replacement_age_bulls_list,
                                                   max_open_list, max_bulls_list, max_age_cows_list,
                                                   max_lact_list]


constant_global_exchange_parameter_LIVSIM_HERD =  [herd_id_list, id_list, breed_list, sex_list, age_list, 
                                                   bw_list, gestating_list, lactating_list, 
                                                   pregnand_list, calv_list, lactind_list, damid_list, 
                                                   removed_list, milk_list]

constant_global_feeding_table = ["herd_id", "feeding_group_id""feed_type","feed_id","jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"]

G_FEED_TYPE_PASTURE = '3'




# convert_csv_to_list() converts a csv file or string to a list of dictionaries
def convert_csv_to_list(csv_string):
    if csv_string == None:
        return None

    # remove trailing null
    csv_string = csv_string.rstrip('\0')

    # grab each row and put it in a list
    result = list()
    reader_list = csv.DictReader(StringIO(csv_string), delimiter=';')
    for row in reader_list:
        result.append(row)
    return result


def convert_livsims_to_mpmas_herd_csv(list_of_livsims):

    sio = StringIO()
    writer = csv.writer(sio, delimiter=';')

    # write header row
    writer.writerow(['herd_id','id','breed','sex','age','bw','gestating','lactating','pregind','calvind','lactind','damid','removed','milk'])

    # for each livsim instance in the list, iterate through all animals
    for livsim in list_of_livsims:
        for animal in livsim.cows:
            row = list()
            
            row.append(livsim.herd_id)
            row.append(animal.id)
            row.append(animal.breed)
            row.append(animal.sex)
            row.append(animal.age)
            row.append(animal.bw)
            row.append(int(animal.gestating) if animal.sex == 1 else 0)
            row.append(int(animal.lactating) if animal.sex == 1 else 0)
            row.append(animal.preg_ind       if animal.sex == 1 else 0)
            row.append(animal.calv_ind       if animal.sex == 1 else 0)
            row.append(animal.lact_ind       if animal.sex == 1 else 0)
            row.append(animal.dam_id)
            row.append('1' if livsim.getAnimalReplaced(animal.id) else '0')
            row.append('0') # livsim doesn't have milk yet

            writer.writerow(row)

    writer = None
    csvstr = sio.getvalue()

    import re
    csvstr = re.sub(r'(\r\n|\r|\n)', '\n', csvstr)
    return csvstr




def getLIVSIM_herd_output_for_MPMAS(livsim_model, herd_id):
    list_of_ids = livsim_model.getAnimalIds()
    a_dict = {}
    
    for parameter in constant_global_exchange_parameter_LIVSIM_HERD:
        a_list = []
        for id in list_of_ids:
            try:
                if parameter[LIVSIM_INDEX] == 'removed':
                    value = livsim_model.getAnimalReplaced(id)
                else:
                    value = livsim_model.getAnimalParameter(id, parameter[LIVSIM_INDEX])
            except AttributeError:
                value = "0"
                the_sex = livsim_model.getAnimalParameter(id, sex_list[LIVSIM_INDEX])
                print "Attribute Error in getAnimalParameter: {} -- sex:{}".format(parameter[LIVSIM_INDEX], the_sex)
            finally:
                a_list.append(value)
                
        a_dict[parameter[MPMAS_INDEX]] = a_list
    
    a_dict["herd_id"] = [herd_id] * len(list_of_ids)
    
    
    with open(os.path.join(os.getcwd(), 'filename.pickle'), 'wb') as handle:
        pickle.dump(a_dict, handle, protocol=pickle.HIGHEST_PROTOCOL)
    
    return a_dict

    

#convert a livsim table {key: list_of_values} into the MPMAS csv format as string (values separated with ;
# line separated with \n
def convertLIVSIMtoMPMAS(_a_dict, presorted_parameters=constant_global_exchange_parameter_LIVSIM_MPMAS):
    a_dict = _a_dict
    a_list = []
    #get keys as list
    list_of_keys = a_dict.keys()
    
    #get values as lists
    new_list = a_dict.values()
    
    #transpose them and change them from numpy array to list
    trans = np.transpose(new_list)
        
    # this is the MPMAS given order how the columns are expected
    my_order_for_mpmas = [x[MPMAS_INDEX]  for x in presorted_parameters]#
    
    # I need a list with the index of each item from the MPMAS list in the livsim list
    # to reorder all values
    # for this i check the index of herd_id in my livsim list and put it inot a new list
    # this index_list_reordered is used to sort the 2D array
    # this algorithm is very very unstable I guess !!!!
    # for example MPMAS has "milk" in his table. Livsim is missing this for now ...
    # so if the table headers differs it will be hard to guess and catch those errors..
    index_list_reordered = []
    count = 0
    for item in my_order_for_mpmas:
        try:
            index = list_of_keys.index(item)
            index_list_reordered.append(index) 
        except ValueError:
            count +=1
    
    for c in range(count):
        index_list_reordered.append(len(index_list_reordered))
    
    index_list_reordered = np.array(index_list_reordered)
    
    a_list.append(list_of_keys)
    
    trans_lists = trans.tolist()
        
    a_list.extend(trans_lists)
    
    #need an np array to reorder all lists
    np_arra = np.array(a_list)
    
    
    a_list =  np_arra[:,index_list_reordered].tolist()
    
    the_string = ''
    for l in a_list:
        
        new_list = []
        for item in l:
            if "TRUE" in str(item).upper():
                item = '1'
            if 'FALSE' in str(item).upper():
                item = '0'
            
            new_list.append(item)

        the_string += ';'.join(map(str, new_list))
        the_string += '\n'

    return  the_string
    
def getParameterTypeFor(index, parameter):
    for l in constant_global_exchange_parameter_LIVSIM_MPMAS:
        if l[index] == parameter:
            return l[TYPE_INDEX]
    
    return None
    
    # this function takes a dict from convert_MPMAS_to_LIVSIM 
    # and extracts all different herd_ids and will return it as a list
def getHerdIds(dict_from_convert_MPMAS_to_LIVSIM):
    try:
        id_list = dict_from_convert_MPMAS_to_LIVSIM['herd_id']
    except KeyError:
        id_list = []
    return list(set(id_list))
    

# table header 
#"herd_id;feeding_group_id;feed_type;feed_id;jan;feb;mar;apr;may;jun;jul;aug;sep;oct;nov;dec
def convert_MPMAS_feeding_table_to_LIVSIM(cvs_string):
    buff = StringIO(cvs_string.rstrip('\0'))
    reader = csv.reader(buff)
    return_dict = {}
    try:
        header = reader.next()
        if len(header) > 0:
            
            header_list = header[0].split(";")
            for line in reader:
                if len(line) > 0:
                    line_list = line[0].split(";")
                    header_list.index("feed_type")
                    feed_type = line_list[header_list.index("feed_type")]
                    feed_id = line_list[header_list.index("feed_id")]
                    #feed_group_id = line_list[header_list.index("feeding_group_id")]
                    feed_group_id = 1
                    herd_id = line_list[header_list.index("herd_id")]
                    feed_values = line_list[header_list.index("jan"):header_list.index("dec") + 1]
                    return_dict[feed_type] = {feed_id: feed_values, "feeding_group_id":feed_group_id,"herd_id": herd_id}
    
    except StopIteration:
        pass
    
    return return_dict
    
#convert the MPMAS csv format into livsim {key: list_of_values} format
#the string must be separated by "new lines" (\n) for each row
# and semicolon separated string in the row ...
def convert_MPMAS_to_LIVSIM(cvs_string):
    if cvs_string == None:
        return None
    
    list_of_lists = [sublist.split(";") for sublist in cvs_string.split("\n")]
    final_dict = {}
    keys = list_of_lists[0]
    for index, key in enumerate(keys):
        value_list = []
        for a_list in list_of_lists[1:]:
            if len(a_list) == len(keys):
                value = a_list[index]
                my_type = getParameterTypeFor(MPMAS_INDEX, key)
                if my_type != None:
                    if my_type == bool:
                        value = bool(value)
                    elif my_type == long:
                        value = long(value)
                    elif my_type == float:
                        value = float(value)
                    elif my_type == str:
                        value = str(value)
                            
                value_list.append(value)
            else:
                # the last list in the lists is often an empty list because
                # we received a table with a ending \n and this makes an empty list
                # we can just ignore this and pass this...
                pass
        
        final_dict[key] = value_list
        
    return final_dict


def test_grazing_table(a_table):
    d = convert_MPMAS_to_LIVSIM(a_table)

    all_herd_ids = list(set(d["herd_id"]))
    all_feeding_gr = list(set(d["feeding_group_id"]))
    all_seasons = list(set(d["season"]))

    for herd_id in all_herd_ids:
        for feeding_gr in all_feeding_gr:
            for season in all_seasons:
                index_feed_gr_ids = indexList_from_list(d["feeding_group_id"], feeding_gr)
                index_herd_ids = indexList_from_list(d["herd_id"], herd_id)
                index_seasons = indexList_from_list(d["season"], season)
                s1 = set(index_herd_ids).intersection(index_seasons).intersection(index_feed_gr_ids)
                if len(s1) != 0:
                    print "Herd ID {}\nSeason {}\nFeedingGroup {}".format(herd_id, season, feeding_gr)
                    print "{:3} {:3} {:3}".format('X', 'Y', 'Pro')
                    for line in list(s1):
                        print "{:3} {:3} {:3}".format(d["pixel_x"][line], d["pixel_y"][line], d["priority"][line])
                    print "#############"

    print ""
    # set(a).intersection(b)


def indexList_from_list(l, value):
    return [index for index, v in enumerate(l) if v == value]


def fill_prio_param_vals_for_livsim_old(herd_table, in_arr):

    print("DEBUG: HERD TABLE -------------")
    print(herd_table)

    print("DEBUG: IN_ARR -----------------")
    print(in_arr)

    # feeding_group_id is going to be removed; for now fill it out with
    # dummy values to get the coupling up and running again
    herd_table["feeding_group_id"] = [1L] * len(herd_table["herd_id"])

    '''Taking Jesko's function
    '''

    all_herd_ids = list(set(herd_table["herd_id"]))
    all_feeding_gr = list(set(herd_table["feeding_group_id"]))
    all_seasons = list(set(herd_table["season"]))

    param_dict = {}
    for herd_id in all_herd_ids:
        param_dict[herd_id] = {}
        curr_fg_dict = param_dict[herd_id]
        for feeding_gr in all_feeding_gr:
            curr_fg_dict[feeding_gr] = {}
            curr_ssn_dict = curr_fg_dict[feeding_gr]
            for season in all_seasons:
                curr_ssn_dict[season] = {}
                curr_prios_dict = curr_ssn_dict[season]

                index_feed_gr_ids = indexList_from_list(herd_table["feeding_group_id"], feeding_gr)
                index_herd_ids = indexList_from_list(herd_table["herd_id"], herd_id)
                index_seasons = indexList_from_list(herd_table["season"], season)
                s1 = set(index_herd_ids).intersection(index_seasons).intersection(index_feed_gr_ids)
                if s1:
                    prio_arr = []
                    for line in s1:
                        prio_arr.append(herd_table["priority"][line])
                    prios_arr = np.array(prio_arr)

                    uni_vals, uni_cts = np.unique(prios_arr, return_counts=True)

                    s1_s = list(s1)
                    for i in range(uni_vals.shape[0]):
                        if uni_cts[i] == 1:
                            idx = np.where(prios_arr == uni_vals[i])[0][0]
                            line = s1_s[idx]
                            _row = int(herd_table["pixel_y"][line])
                            _col = int(herd_table["pixel_x"][line])
                            max_val_coords = in_arr[_row, _col], _row, _col
                        else:
                            idxs = np.where(prios_arr == uni_vals[i])[0]
                            assert idxs.shape[0] > 1
                            max_val = 0
                            max_val_coords = max_val, 0, 0
                            for idx in idxs:
                                line = s1_s[idx]
                                _row = int(herd_table["pixel_y"][line])
                                _col = int(herd_table["pixel_x"][line])
                                curr_val = in_arr[_row, _col]
                                
                                if not np.isnan(curr_val):
                                    if curr_val > max_val:
                                        max_val = curr_val
                                        max_val_coords = curr_val, _row, _col

                        curr_prios_dict[herd_table["priority"][line]] = list(max_val_coords)
                        # print curr_prios_dict[herd_table["priority"][line]]
                else:
                    del curr_ssn_dict[season]

    assert param_dict
    return param_dict








def fill_prio_param_vals_for_livsim(herd_table, in_arr):

    print("DEBUG: HERD TABLE -------------")
    print(herd_table)

    print("DEBUG: IN_ARR -----------------")
    print(in_arr)

    all_herd_ids = list(set(herd_table["herd_id"]))
    param_dict = {}
    for herd_id in all_herd_ids:
        param_dict[herd_id] = {}
        curr_prios_dict = param_dict[herd_id]

        index_herd_ids = indexList_from_list(herd_table["herd_id"], herd_id)
        s1 = set(index_herd_ids)
        if s1:
            prio_arr = []
            for line in s1:
                prio_arr.append(herd_table["priority"][line])
            prios_arr = np.array(prio_arr)

            uni_vals, uni_cts = np.unique(prios_arr, return_counts=True)

            s1_s = list(s1)
            for i in range(uni_vals.shape[0]):
                if uni_cts[i] == 1:
                    idx = np.where(prios_arr == uni_vals[i])[0][0]
                    line = s1_s[idx]
                    _row = int(herd_table["pixel_y"][line])
                    _col = int(herd_table["pixel_x"][line])
                    max_val_coords = in_arr[_row, _col], _row, _col
                else:
                    idxs = np.where(prios_arr == uni_vals[i])[0]
                    assert idxs.shape[0] > 1
                    max_val = 0
                    max_val_coords = max_val, 0, 0
                    for idx in idxs:
                        line = s1_s[idx]
                        _row = int(herd_table["pixel_y"][line])
                        _col = int(herd_table["pixel_x"][line])
                        curr_val = in_arr[_row, _col]
                        
                        if not np.isnan(curr_val):
                            if curr_val > max_val:
                                max_val = curr_val
                                max_val_coords = curr_val, _row, _col

                curr_prios_dict[herd_table["priority"][line]] = list(max_val_coords)

    assert param_dict
    return param_dict








from pcraster import (pcr2numpy, numpy2pcr, Scalar, scalar, max, min, 
                      ifthenelse, cellarea, report)
import numpy as np



def fix_floats_in_ASCII_to_mapy(path, map_file_ascii):
    print "convertASCII2Map {}".format(map_file_ascii)
    map_path = os.path.join(path , map_file_ascii)
    a_header = []
    if os.path.exists(map_path):
        with open(map_path, 'r') as a_map:
            lines = a_map.readlines()
            for index, line in enumerate(lines):
                a_header.append(line.replace('\n', ''))
                if index >= 5:
                    
                    break;
                
                 
        tmp_map = np.genfromtxt(map_path, dtype=int, skip_header=6, skip_footer=1)
        
        np.savetxt(map_path, tmp_map, header="\n".join(a_header), comments='', footer='\x00', fmt='%i')
    
from sample_exchange_tables import * 



if __name__ == '__main__':
    a_path = r'P:\Savanna_CaseStudy_BanTat\Baseline\maps'
    #mpmas_feeding_table
    #mpmas_herd_table
    #mpmas_herdmanagement_table
    #mpmas_small_grazing_table
    #mpmas_grazing_table
    d = convert_MPMAS_feeding_table_to_LIVSIM(mpmas_feeding_table_ex)
    for k, v in d.iteritems(): print k, v



    for k, v in convert_MPMAS_to_LIVSIM(mpmas_feeding_table).iteritems(): print k, v
#     for k, v in convert_MPMAS_to_LIVSIM(mpmas_herd_table).iteritems(): print k, v
#     for k, v in convert_MPMAS_to_LIVSIM(mpmas_herdmanagement_table).iteritems(): print k, v
#     for k, v in convert_MPMAS_to_LIVSIM(mpmas_small_grazing_table).iteritems(): print k, v
#     for k, v in convert_MPMAS_to_LIVSIM(mpmas_grazing_table).iteritems(): print k, v

    with open(os.path.join(a_path, 'filename.pickle'), 'rb') as handle:
        b = pickle.load(handle)


    final_string = convertLIVSIMtoMPMAS(b, presorted_parameters=constant_global_exchange_parameter_LIVSIM_HERD )
    print final_string
