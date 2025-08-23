import sys


# # Breed parameters
# # The breed parameters are organized as follows:
# #   [breed]
# #       [afrc]
# #           [all]
# #           [female]
# #           [male]
# #       [param]
# #           [all]
# #           [female]
# #           [male]
# self.breed_parameters = init_livsim.breed_parameters


class AnimalFactory(object):

    @staticmethod
    def create_animal(breed=None, sex=None, animal_data=None):
        model_settings, param = AnimalFactory.get_breed_values(sex=sex, breed=breed)
        if self.model == 'afrc':
            return CattleAfrc(cow_data=animal_data, afrc=model_settings, param=param)
        elif self.model == 'gfe':
            return CattleGfe(cow_data=animal_data, model=model_settings, param=param)

    @staticmethod
    def get_breed_values(sex=None, breed=None):

        """
        Select the right sets of parameters, model-specific and general, for the
        breed and sex of the current animal.
        """

        if breed not in self.breed_parameters:
            print("Breed " + str(breed) + "and cannot be found in the input parameter file")
            sys.exit(0)

        breed_data = self.breed_parameters[breed]

        if self.model not in breed_data:
            # model settings are not specified in input spreadsheet - use empty dictionary
            model_settings = dict()
        else:
            model_settings = dict(breed_data[self.model]['all'])
            if sex == 1:
                model_settings.update(breed_data[self.model]['female'])
            else:
                model_settings.update(breed_data[self.model]['male'])

        if 'param' not in breed_data:
            # breed parameters are not specified in input spreadsheet - use empty dictionary
            param = dict()
        else:
            param = dict(breed_data['param']['all'])        
            if sex == 1:
                param.update(breed_data['param']['female'])
            elif sex == 0:
                param.update(breed_data['param']['male'])
        
        return model_settings, param

