from __future__ import division

from csv import reader
from os.path import abspath, dirname, join#, abspath
from os import pardir
from glob import glob
#from Cattle import Cow, Bull


class InitLivSim(object):
    """
    This class defines methods to read input data and initialize the model.

    The following methods are defined in this class:

    - compose_herd:

    - assign_breed_values

    - read_breed_data / read_feed_data / read_herd_data

    - select_breed_values
        All breed specific information is read in one big chunk from the csv-files. After the
        data has been read breed-specific dictionaries are defined containing the parameter
        values for cows and bulls separately. These separate dictionaries are passed to the
        constructor for the cows and bulls when they are called.

    """
    def __init__(self, path):
        # Get path of the input-data
#        path = abspath(join(dirname(__file__), pardir))
#        path = "temp\\"
        self.path = path

        # System and management variables

        # feed + concentrate quantity
        for name in glob(join(path, "feed_quantity_*.csv")):
            file_path = abspath(name)
            forage_data, concentrate_data, pasture_data = self.read_feed_data(file_path)
            name = name.replace(abspath(path) + '\\', "")
            name = name.replace('.csv', "")
            name = name.replace(' ', "_")
            name1 = name.replace('feed_quantity', 'forage_quantity')
            setattr(self, name1, forage_data)
            name2 = name.replace('feed_quantity', 'concentrate_quantity')
            setattr(self, name2, concentrate_data)
            name3 = name.replace('feed_quantity', 'pasture_quantity')
            setattr(self, name3, pasture_data)

        # feed quality
        file_path = abspath(join(path, 'forage_quality.csv'))
        self.forage_quality = self.read_feed_quality_data(file_path)

        # concentrate quality
        file_path = abspath(join(path, 'concentrate_quality.csv'))
        self.concentrate_quality = self.read_feed_quality_data(file_path)

        # pasture quality
        file_path = abspath(join(path, 'pasture_quality.csv'))
        self.pasture_quality = self.read_feed_quality_data(file_path)

        # Read all afrc-related parameters for all breeds
        for name in glob(join(path, "*_afrc.csv")):
            file_path = abspath(name)
            breed_afrc = self.read_breed_data(file_path)
            name = name.replace(abspath(path) + '\\', "")
            name = name.replace('.csv', "")
            setattr(self, name, breed_afrc)
        # Read all other parameters for all breeds
        for name in glob(join(path, "*_param.csv")):
            file_path = abspath(name)
            breed_param = self.read_breed_data(file_path)
            name = name.replace(abspath(path) + '\\', "")
            name = name.replace('.csv', "")
            setattr(self, name, breed_param)

        # initial herd composition
        file_path = abspath(join(path, 'cow_data.csv'))
        self.herd_data = self.read_herd_data(file_path)

        # read herd management variables from the data
        file_path = abspath(join(path, 'HerdManagement.csv'))
        self.herd_vars = self.read_herd_management(file_path)

    @ staticmethod
    def read_breed_data(file_name=None):
        with open(file_name) as csvfile:
            data = reader(csvfile)
            breed_data = {}
            for row in data:
                header = row[0]
                values = row[1:len(row)]
                try:
                    values = [float(i) for i in values if len(i) > 0]
                except ValueError:
                    continue
                if len(values) == 1:
                    values = values[0]
                breed_data[header] = values
        return breed_data

    @ staticmethod
    def read_feed_quality_data(file_name=None):
        with open(file_name) as csvfile:
            data = reader(csvfile)
            temp_data = []
            # Read in the raw data from the .csv-file
            for row in data:
                temp_data.append(row)
            # Remove the header line from the data
            temp_data = temp_data[1:len(temp_data)]
            index = 0
            # Convert the numerical data to floats
            for row in temp_data:
                row_new = []
                for value in row:
                    try:
                        value = float(value)
                    except ValueError:
                        value = value
                    row_new.append(value)
                temp_data[index] = row_new
                index += 1
            max_feed = int(max([i[1] for i in temp_data]))
            # Select sets of data belonging to a specific feed type and store these data in a dictionary
            feed_quality_data = {}
            for feed in range(1, max_feed+1):
                temp_dict = {}
                temp_feed = [i for i in temp_data if i[1] == feed]
                for row in temp_feed:
                    header = row[0]
                    values = row[2:len(row)]
                    temp_dict[header] = values
                feed_quality_data[str(feed)] = temp_dict

        return feed_quality_data

    @ staticmethod
    # dict: roughage --> dict: feed_ids
    # dict: concentrate --> dict: feed_ids
    def read_feed_data(file_name=None):
        with open(file_name) as csvfile:

#            import pdb
#            pdb.set_trace()

            data = reader(csvfile)
            temp_data = {}
            # Read in the raw data from the .csv-file
            for row in data:
                header = row[0]
                values = row[1:len(row)]
                values = [float(i) for i in values]
                temp_data[header] = values
            # Pasture grasses
            temp_pasture = [temp_data[i][1:] for i in temp_data if temp_data[i][0] == 1]
#            pdb.set_trace()
            pasture_data = {}
            for row in temp_pasture:
                header = str(int(row[0]))
                values = row[1:]
                pasture_data[header] = values
            # Concentrates
            temp_concentrate = [temp_data[i][1:] for i in temp_data if temp_data[i][0] == 2]
            concentrate_data = {}
            for row in temp_concentrate:
                header = str(int(row[0]))
                values = row[1:]
                concentrate_data[header] = values
            # Forages
            temp_forage = [temp_data[i][1:] for i in temp_data if temp_data[i][0] == 3]
            forage_data = {}
            for row in temp_forage:
                header = str(int(row[0]))
                values = row[1:]
                forage_data[header] = values

        return forage_data, concentrate_data, pasture_data

    @ staticmethod
    def read_herd_data(file_name=None):
        with open(file_name) as csvfile:
            data = reader(csvfile)
            herd = {}
            for row in data:
                header = row[0]
                values = row[1:len(row)]
                values_new = []
                for value in values:
                    try:
                        value = int(value)
                    except ValueError:
                        try:
                            value = float(value)
                        except ValueError:
                            value = value
                            if value.lower() == 'true':
                                value = True
                            elif value.lower() == 'false':
                                value = False
                            elif value == '-':
                                value = 0
                    values_new.append(value)
                herd[header] = values_new
        return herd

    @ staticmethod
    def read_herd_management(file_name=None):
        with open(file_name) as csvfile:
            data = reader(csvfile)
            herd_management = {}
            for row in data:
                header = row[0]
                values = row[1:len(row)]
                try:
                    values = [int(i) for i in values]
                except ValueError:
                    try:
                        values = [float(i) for i in values]
                    except ValueError:
                        continue
                if len(values) == 1:
                    values = values[0]
                herd_management[header] = values
        return herd_management

if __name__ == '__main__':
    init = InitLivSim()
