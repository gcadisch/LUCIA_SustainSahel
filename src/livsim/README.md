# LIVSIM - a ruminant livestock model

The LIVSIM is a dynamic model developed to assess the impacts of resource allocation on animal performance (i.e., productive and reproductive) amongst smallholder farmers in Sub-Saharan Africa (Rufino et al., 2009).

Using a monthly time-step (i.e., 30.4 days), LIVSIM simulates ruminant livestock performance based on their genetic potential (i.e., breed specific simulation) and the availability and nutritional quality of various feed resources. The energy and protein requirements of cattle in the LIVSIM are estimated according to the Agricultural and Food Research Council (AFRC, 1993) recommendations for dairy cattle.

Lastly, the LIVSIM can also simulate manure production and green-house-gas emissions for different ruminant livestock production systems (e.g., confined dairy cows and/or free-ranging cattle).

# Installation

Before you install and run LIVSIM, you must have Python 2.x or 3.x installed on your system. Windows, Linux, and Mac platforms are supported.

Next, unzip the LIVSIM archive file into its own directory.  In this directory, you'll want to create an *outputs* to store run results.   To do this, execute the following command inside your LIVSIM folder:

    mkdir outputs

Several additional modules are required to get LIVSIM running fully.  Please install them with the following commands:

    pip3 install openpyxl==2.5.1
    pip3 install numpy

In the case that you are using Python 2.x, run the above commands with "pip" and not "pip3".


# Configuration

LIVSIM uses a Microsoft Excel spreadsheet file to store and specify input parameters for the simulation. This file is always named *input_pyLivSim.xlsx* and must be in the same directory as the *.py* files that make up the LIVSIM software. 

To configure LIVSIM, first open the *input_pyLivSim.xlsx* file in Microsoft Excel.

At the bottom you will see the following tabs:

* *One or more breed definition tabs, such as Boran or FriesianxZebu*
* Herd
* Herd Management
* Feed Quantity
* Concentrate Quality
* Forage Quality
* Pasture Quality

**Breed Definition** - The first tabs in the spreadsheet contain breed definitions. This specifies the attributes of that particular breed of animal.

**Herd** - The Herd Tab contains a list of animal definitions that will be used at the start of the simulation. The list is represented *horizontally.*  Animal ids must be unique, and usually are sequential.  To add new animals to the simulation, simply create a new column at the very right of the cells and fill out the values.

**Herd Management** - The Herd Manangement describes rules concerning the herd, such as the maximum age of cows, the maximum number of bulls, etc.

**Feed Quantity** - The Feed Quantity tab describes the amount of feed that the animals are given. It is the main overview of the feed configuration for the simulation.  The first column (A) contains the animal classes: *Calves, Gestating and/or Lactating, and Default.* The next column (B) contains the feed name. Next (C), a numeric feed type is specified: 1 for concentrate, 2 for forage, and 3 for pasture.  The next column (D) specifies the feed id *within that feed type.* So, if three concentrates are specified, they would have feed ids 1, 2 and 3.  Finally a list of months can be specifed starting in column (E), with one column for each month.  The unit for the amount is kilograms per animal per month.

**Concentrate Quality** - Describes quality aspects of the concentrate, such as DM, ME, CP, etc.   The quality attributes can be specified per-month.  *TODO: add units*

**Forage Quality** - Describes quality aspects of the concentrate, such as DM, ME, CP, etc.   The quality attributes can be specified per-month.  *TODO: add units*

**Pasture Quality** - Describes quality aspects of the concentrate, such as DM, ME, CP, etc.   The quality attributes can be specified per-month.  *TODO: add units*

# Running

LIVSIM can be invoked with the following command:

    python3 LivSim.py

For python 2.x, simply run "python" instead of "python3".

After invoking the above command, LIVSIM will run the simulation.  The parameters will be read in from the *input_pyLivSim.xlsx* file.

While running, LIVSIM will print out a log recording intermediate runtime information, which can be useful for debugging. This intermediate log information can be saved to a file by redirecting the output:

    python3 LivSim.py > log.txt

Once the simulation has finished, an output xlsx file will be created and placed into the output folder.
