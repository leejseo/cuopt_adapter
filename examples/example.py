import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from cuopt_adapter import solve_with_cuopt
import pulp

# Create a simple linear programming problem
prob = pulp.LpProblem("SimpleLP", pulp.LpMinimize)

# Define variables
x = pulp.LpVariable("x", lowBound=0)
y = pulp.LpVariable("y", lowBound=0)

# Objective function
prob += x + y

# Constraints
prob += x + 2 * y >= 4
prob += 4 * x + 3 * y >= 12

# Solve using cuopt_adapter
status_code, obj, var_map, req_id = solve_with_cuopt(prob)

print(status_code, obj, var_map, req_id)
print("x =", pulp.value(x))
print("y =", pulp.value(y))
