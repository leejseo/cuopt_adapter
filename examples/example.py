import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from cuopt_adapter import solve_with_cuopt, solve_with_cuopt_async
import pulp
import asyncio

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

# test async version - solve multiple LP

async def solve_multiple():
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

    # Create another LP problem
    prob2 = pulp.LpProblem("SimpleLP2", pulp.LpMinimize)
    a = pulp.LpVariable("a", lowBound=0)
    b = pulp.LpVariable("b", lowBound=0)
    prob2 += 2 * a + b
    prob2 += a + b >= 3
    prob2 += 2 * a + 3 * b >= 6
    
    async def simulate_fire_and_forget(p, idx):
        print(f'fired {idx}')
        res = await solve_with_cuopt_async(p)
        print(f'got result of {idx}')
        return res

    # Run both problems asynchronously
    tasks = [
        simulate_fire_and_forget(prob, 1),
        simulate_fire_and_forget(prob2, 2)
    ]
    results = await asyncio.gather(*tasks)
    for res in results:
        print(res)

# Run the async function
asyncio.run(solve_multiple())
