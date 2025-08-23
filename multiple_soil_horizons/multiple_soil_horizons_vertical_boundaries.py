# Multiple soil horizon concept
# GUI inputs: Horizon thicknesses
def initial():
    upper_bound = {}
    lower_bound = {}
    thickness = {}
    c_org = {}
    # add all soil parameters here, they will come from lut
    total_H = # number of horizons, numpy count rows in soil.lut)
    for H in range(total_H):
# Note: lut need to be restructured as rows can be either soil units or horizons
        thickness[H] = lookupscalar(self.SoilLUT, 1, self.SoilUnit)  # [cm]
# Note: how to treat different numbers of horizons between pixels? Restrict to equal number for all soils!

def dynamic():
    H = 0   # horizon
    for H in range(total_H):
        space[H] = tpv[H] - theta[H]    # from LUCIA
        latflow_out_pot_upstr[H] = min(theta[H], K_theta[H])   # [m³ / timestep]    # from LUCIA
        # must be a downstream function as upstream can include > 1 source pixels
        latflow_out_pot_dstr[H] = downstream(latflow_out_pot_upstr[H])
        latflow_in_pot_upstr[H] = min(space[H], K_theta[H])
        latflow_in_pot_dstr[H] = downstream(latflow_in_pot_upstr[H])
        
        # Update horizon boundaries and thickness only if there has been a change (+ or -) in topsoil thickness somewhere
        # Could be limited to some threshold abs(areatotal(soilloss)) > 0
        if areatotal(soilloss) != 0:
            # Update topsoil horizon thickness depending on soil loss
            if H == 0:
                thickness[H] = thickness[H] - soilloss
                upper_bound[H] = 0
                lower_bound[H] = thickness[H]
# Note: if topsoil is completely eroded, index needs to shift; or (better) a different query is needed for topsoil (e.g. total thickness of upper H == 0)
            else:
                upper_bound[H] = upper_bound[H - 1] + thickness[H]
                lower_bound[H] = lower_bound[H - 1] + thickness[H]
        # Calculate vertical overlap of horizons between pixels
            # Define bounds of downstrean neighbour for each pixel
            thickness_dstr[H] = downstream(thickness[H])
            upper_bound_dstr[H] = downstream(upper_bound[H])
            lower_bound_dstr[H] = downstream(lower_bound[H])
        
        # Determine how much water can flow out from each horizon into its downstream neighbours
        # Inner loop
        latflow_act[H] = 0
        for H_upstr in range(total_H):
            # Determine overlap between horizons
 # Note: How to iterate over nested loop indices?
            overlap[H][H_upstr] = max(0, min(lower_bound_upstr[H_upstr], lower_bound_dstr[H]) - max(upper_bound_upstr[H_upstr], upper_bound_dstr[H]))
            # Add up flows between overlaps for each sink. No more in or out, because this is accuflux
            latflow_act[H] = latflow_act[H] + accuflux(LDD, overlap[H][H_upstr] / thickness_dstr[H]  * min(latflow_in_pot_dstr[H], latflow_out_pot_upstr[H_upstr]))
            H_upstr += 1
        latflow_act[H] = latflow_act[H]
        H += 1

# Note: Next: Water that cannot flow out is moved into the next higher horizon, if hydraulic pressure is sufficient
# Note: Account for water in lowest horizons between pixels in case profile depths differ.
