
def maint_me(breed, sex, age, bw):
    if breed == "Friesian":
        if sex == 1:
            if age > 1.4 and age <= 3:     ### maybe I should add a line for calf nutrition. Please see later
                me_req = 0.53*(bw**0.75)
                
            elif age > 3:
                me_req = 0.49*(bw**0.75)

        else:
            me_req = 0.53*(bw**0.75)
            
    elif breed == "FriesianxZebu":
            if sex == 1:
                if age > 1.4 and age <= 3:
                    me_req = 0.48*(bw**0.75)
                
                elif age > 3:
                    me_req = 0.53*(bw**0.75)

            else:
                me_req = 0.48*(bw**0.75)

    elif breed == "Zebu":
            if sex == 1:
                if age > 1.4 and age <= 3:
                    me_req = 0.504*(bw**0.75)
                
                elif age > 3:
                    me_req = 0.53*(bw**0.75)

            else:
                me_req = 0.49*(bw**0.75)
        
        else:
            if breed == "Boran":
            if sex == 1:
                if age > 1.4 and age <= 3:
                    me_req = 0.504*(bw**0.75)
                
                elif age > 3:
                    me_req = 0.53*(bw**0.75)

            else:
                me_req = 0.49*(bw**0.75)
        
        return me_req

    def activity_me(bw):
        mov_h = 6        # distance travelleed horizontally in km, can be defined as per displacement in LUCIA pixels
        mov_v = 0.1       # distance travelleed vertically in km, can be defined as per displacement in LUCIA pixels
        return mea_req = (((2.01*bw*mov_h)/1000) + ((28*bw*mov_v)/1000))/0.7
        
    
def tot_me(id, breed, sex, age, bw):
    return maint_me(breed, sex, age, bw) + activity_me(bw)

        




def lact_me(id)

    actual_milk_fat = self.interpolate(self.param['milk_fat_lp'], self.param['milk_fat'], self.lact_ind)
    

    # Potential milk yield as determined by the lactation curve and lactation index (kg per year)
    milk_yield = self.interpolate(self.param['milk_rate_lp'], self.param['milk_rate'], self.lact_ind)
    milk_yield_new = self.interpolate(self.param['milk_rate_lp'], self.param['milk_rate'], self.lact_ind + timer['month_step'])
    
    # Depending on the value of the pregnancy index and the calving index we distinguish
    # three scenario's:
    # 1. The cow is lactating and within a user-defined period from parturition and is dried off.
    # 2. The cow is within the first two months of lactation, where milk yield is at its peak.
    # 3. The lactation curve is on its downward slope and milk yield is calculated as the
    #    average between this month and the next one.
    if self.preg_ind > self.param['wo_dry_period']:
        self.end_lactation()    # Call method to end lactation
        self.dry = True
    elif self.calv_ind <= 2 * timer['month_step']:
        self.milk_yield = timer['month_step'] * milk_yield * effect_age * condition_effect
    else:
        self.milk_yield = mean([milk_yield_new, milk_yield]) * timer['month_step'] * effect_age * condition_effect
    



    return (0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp'])) * self.milk_yield