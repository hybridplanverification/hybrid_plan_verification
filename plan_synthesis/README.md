# Hybrid Plan Synthesis

This repository contains the implementation and resources for hybrid plan synthesis. It provides the necessary code and instructions to understand, execute, and reproduce the results of the project.


## Name
Plan Synthesis for hybrid system

## Description
The project provides the illustration of plan synthesization using Gurobi optimizer. 


## Requirements
* python 3
* Gurobi


## Installation
* project usage
```
git clone <https://github.com/hybridplanverification/hybrid_plan_verification>
cd <hybrid_plan_verification>
```
* Install python3
```
sudo apt update
sudo apt install python3 python3-pip python3-venv -y
```
* Install Gurobi 13.0.1
```
Please visit the official website of Gurobi: https://www.gurobi.com/
```
* verify python interface
``` 
python3 -c "import gurobipy as gp; print(gp.gurobi.version())"
```
## Execution
* For execution of plan synthesis
```
python3 plan_synthesis.py
```



## Outputs:
The output is displayed in terminal.

## Important Note:
The code is not generalized plan synthesizer for all PDDL+ domain problems. Cardomain PDDL+ benchmark domain problem in "domain" folder of the main project has mapped into STL formulas and hardcoded as MILP constraints in Gurobi framework. This project is for demonstration of the work, not for general usage.
