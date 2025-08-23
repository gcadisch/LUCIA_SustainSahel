# -*- coding: utf-8 -*-
"""
Created on Thu May 11 11:21:32 2017

@author: Zijls004
"""
from re import search
from openpyxl import load_workbook
import sys

def is_str_or_unicode(val):
    # compatible with both python 2 and 3
    if isinstance(val, str):
        return True
    if sys.version_info[0] < 3:
        if isinstance(val, unicode):
            return True
    return False


class InitLivSim(object):
    def __init__(self, filename):
        # Read input data from Excel        
        self.input_data = load_workbook(filename)
        self.sheet_names = self.input_data.sheetnames

        # Call method to construct data structures from the data in the workbook
        self.assign_data()

    def assign_data(self):
        herd = [i for i in self.sheet_names if search("Herd", i)]
        feed_quantity = [i for i in self.sheet_names if search("Quantity", i)]
        feed_quality = [i for i in self.sheet_names if search("Quality", i)]

        # The value of cell A1 in the worksheets containing breed data should be 'afrc' or 'gfe',
        # depending on the desired model. this fact is used to make a list containing all
        # user defined sets of breed parameters.
        breeds = [ws.title for ws in self.input_data.worksheets if ws['A1'].value in ['afrc','gfe','param'] ]

        # Create empty dictionary to store the sets of breed parameters.
        self.breed_parameters = {}
        for breed in breeds:
            self.breed_parameters[breed] = {}
            ws = self.input_data[breed]
            self.read_breed_data(ws, breed)
        
        for h in herd:
            ws = self.input_data[h]
            self.read_herd_data(ws)

        for f in feed_quantity:
            ws = self.input_data[f]
            self.read_feed_quantity(ws)

        # Create empty dictionary to store the sets of feed quality parameters.
        self.feed_quality = {}
        for i in [1, 2, 3]:
            self.feed_quality[str(i)] = {}
        for f in feed_quality:
            ws = self.input_data[f]
            self.read_feed_quality(ws)
        
    def read_breed_data(self, ws, breed):
        breed_dict = self.breed_parameters[breed]
        for row in ws.rows:
            row_data = [i.value for i in row]            
            if row_data[0] is not None:
                var = row_data[0]
                breed_dict[var] = {}
                super_dict = breed_dict[var]
            if row_data[1] is not None:
                var = row_data[1]
                super_dict[var] = {}
                sub_dict = super_dict[var]
            values = [i for i in row_data[3:] if i is not None]
            if len(values) > 1:
                sub_dict[row_data[2]] = values
            else:
                sub_dict[row_data[2]] = values[0]
    
    def read_herd_data(self, ws):
        name = ws.title.lower().replace(" ", "_")
        setattr(self, name, {})
        herd_dict = getattr(self, name)
        for row in ws.rows:
            row_data = [i.value for i in row]
            key = row_data[0]
            values = [i for i in row_data[1:] if i is not None]
            if len(values) > 1:
                herd_dict[key] = values
            else:
                herd_dict[key] = values[0]

    def read_feed_quantity(self, ws):
        setattr(self, "feed_quantity", {})
        feed_dict = getattr(self, "feed_quantity")
        
        for row in ws.rows:
            row_data = [i.value for i in row]
            # Skip the first row, since these only contain headers
            if is_str_or_unicode(row_data[2]):
                continue
            if row_data[0] is not None:
                # If a cell in the first column contains a variable name
                # convert it to lower case and replace spaces by underscores.
                var = row_data[0].lower().replace(" ", "_")
                feed_dict[var] = {}
                # Create reference to the dictionary of feed data for the current
                # animal class.
                animal_class = feed_dict[var]
            
            # Get feed type id from the third column on the worksheet
            feed_type = str(row_data[2])
            # If this feed type is not yet part of the current animal class'
            # dictionary, add it.
            if feed_type not in animal_class.keys():
                animal_class[feed_type] = {}
                type_dict = animal_class[feed_type]
            
            feed_id = str(row_data[3])
            feed_data = [i for i in row_data[4:] if i is not None]
            type_dict[feed_id] = feed_data

    def read_feed_quality(self, ws):
        # Get a reference to the right dictionary, depending on
        # feed type.
        if search("concentrate", ws.title.lower()):
            feed_dict = self.feed_quality[str(1)]
        elif search("forage", ws.title.lower()):
            feed_dict = self.feed_quality[str(2)]
        elif search("pasture", ws.title.lower()):
            feed_dict = self.feed_quality[str(3)]       
            
        for row in ws.rows:
            row_data = [i.value for i in row]
            if isinstance(row_data[0], str):
                continue

            feed_id = str(row_data[0])
            if feed_id not in feed_dict.keys():
                feed_dict[feed_id] = {}
                id_dict = feed_dict[feed_id]

            var = row_data[1]
            data = [i for i in row_data[2:]]
            id_dict[var] = data


if __name__ == '__main__':

    #init = InitLivSim("C:\\src\\uh\\Savanna_CaseStudy_BanTat_Large_pixels\\Baseline\\maps\\input_pyLivSim.xlsx")
    pass

