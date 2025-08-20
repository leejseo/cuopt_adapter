import os, tempfile, msgpack
import pulp as pl
from cuopt_sh_client import CuOptServiceSelfHostClient, ThinClientSolverSettings
import asyncio

_NAME_KEYS = ("colnames","column_names","varnames","var_names","names","columns")

def _maybe_unpack_msgpack(b):
    if isinstance(b, (bytes, bytearray)):
        try:
            return msgpack.loads(b, raw=False)
        except Exception:
            return b
    return b

def _to_dict(obj):
    if hasattr(obj, "__dict__"):
        obj = obj.__dict__
    elif isinstance(obj, (bytes, bytearray)):
        obj = _maybe_unpack_msgpack(obj)
    if not isinstance(obj, dict):
        return {}

    def rec(x):
        x = _maybe_unpack_msgpack(x)
        if hasattr(x, "__dict__"):
            x = x.__dict__
        if isinstance(x, dict):
            return {k: rec(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [rec(v) for v in x]
        return x
    return rec(obj)

def _dfs_find_first(d: dict, keys: tuple[str, ...]):
    stack = [d]
    seen = set()
    while stack:
        cur = stack.pop()
        if id(cur) in seen: 
            continue
        seen.add(id(cur))
        if isinstance(cur, dict):
            for k in keys:
                if k in cur:
                    return cur[k]
            for v in cur.values():
                if isinstance(v, (dict, list, tuple)):
                    stack.append(v)
        elif isinstance(cur, (list, tuple)):
            for v in cur:
                if isinstance(v, (dict, list, tuple)):
                    stack.append(v)
    return None

def _extract_solution_any(d: dict):
    status = _dfs_find_first(d, ("termination_status","status")) or ""
    status = str(status).lower() if status is not None else ""
    objv   = _dfs_find_first(d, ("primal_objective","objective"))

    var_map = _dfs_find_first(d, ("vars","variables"))
    if not isinstance(var_map, dict):
        names = None
        for nk in _NAME_KEYS:
            cand = _dfs_find_first(d, (nk,))
            if isinstance(cand, (list, tuple)) and cand:
                names = list(cand); break
        values = None
        if isinstance(var_map, (list, tuple)):
            values = list(var_map)
        else:
            values = _dfs_find_first(d, ("var_values","values","solution_vector"))
            values = list(values) if isinstance(values, (list, tuple)) else None

        if names and values and len(names) == len(values):
            var_map = dict(zip(names, values))
        else:
            var_map = {}

    req_id = _dfs_find_first(d, ("reqId","request_id","requestId"))

    return status, objv, var_map, req_id

def solve_with_cuopt(
    pulp_problem: pl.LpProblem,
    ip="127.0.0.1",
    port=8000,
    verbose=True
):
    with tempfile.TemporaryDirectory() as td:
        mps_path = os.path.join(td, "model.mps")
        pulp_problem.writeMPS(mps_path)

        cli = CuOptServiceSelfHostClient(ip=ip, port=port)
        ss  = ThinClientSolverSettings()
        res = cli.get_LP_solve(mps_path, solver_config=ss, response_type="dict")
        d1  = _to_dict(res)
        status, objv, var_map, req_id = _extract_solution_any(d1)

        if not status and objv is None and not var_map:
            res = cli.get_LP_solve(mps_path, solver_config=ss, response_type="msgpack")
            d2  = _to_dict(res)
            status, objv, var_map, req_id = _extract_solution_any(d2)

        if not status and objv is None and not var_map:
            res = cli.get_LP_solve(mps_path, solver_config=ss)
            d3  = _to_dict(res)
            status, objv, var_map, req_id = _extract_solution_any(d3)

    if verbose:
        print(f"[cuOpt] reqId={req_id or '(unknown)'} status={status or '(empty)'} obj={objv} vars={len(var_map)}")

    if not status and objv is None and not var_map:
        try:
            with open("/tmp/cuopt_last_response.dump", "wb") as f:
                f.write(msgpack.dumps(res))
        except Exception:
            pass
        raise RuntimeError("cuOpt solve failed: empty status and no result")

    name_to_var = {v.name: v for v in pulp_problem.variables()}
    hit = 0
    for k, val in var_map.items():
        if k in name_to_var:
            name_to_var[k].varValue = float(val); hit += 1
    if hit < len(var_map):
        low_map = {n.lower(): n for n in name_to_var}
        for k, val in var_map.items():
            kl = k.lower()
            if kl in low_map and name_to_var[low_map[kl]].varValue is None:
                name_to_var[low_map[kl]].varValue = float(val)

    try:
        current_obj = pulp_problem.objective.value()
    except Exception:
        current_obj = None
    if current_obj is None and objv is not None:
        current_obj = float(objv)

    status_code = pl.LpStatusOptimal if "optimal" in (status or "") else pl.LpStatusNotSolved
    return status_code, current_obj, var_map, req_id


async def solve_with_cuopt_async(
    pulp_problem: pl.LpProblem,
    ip="127.0.0.1",
    port=8000,
    verbose=True
):
    with tempfile.TemporaryDirectory() as td:
        mps_path = os.path.join(td, "model.mps")
        pulp_problem.writeMPS(mps_path)

        cli = CuOptServiceSelfHostClient(ip=ip, port=port)
        ss  = ThinClientSolverSettings()

        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(None, lambda: cli.get_LP_solve(mps_path, solver_config=ss, response_type="dict"))
        d1  = _to_dict(res)
        status, objv, var_map, req_id = _extract_solution_any(d1)

        if not status and objv is None and not var_map:
            res = await loop.run_in_executor(None, lambda: cli.get_LP_solve(mps_path, solver_config=ss, response_type="msgpack"))
            d2  = _to_dict(res)
            status, objv, var_map, req_id = _extract_solution_any(d2)

        if not status and objv is None and not var_map:
            res = await loop.run_in_executor(None, lambda: cli.get_LP_solve(mps_path, solver_config=ss))
            d3  = _to_dict(res)
            status, objv, var_map, req_id = _extract_solution_any(d3)

    if verbose:
        print(f"[cuOpt] reqId={req_id or '(unknown)'} status={status or '(empty)'} obj={objv} vars={len(var_map)}")

    if not status and objv is None and not var_map:
        try:
            with open("/tmp/cuopt_last_response.dump", "wb") as f:
                f.write(msgpack.dumps(res))
        except Exception:
            pass
        raise RuntimeError("cuOpt solve failed: empty status and no result")

    name_to_var = {v.name: v for v in pulp_problem.variables()}
    hit = 0
    for k, val in var_map.items():
        if k in name_to_var:
            name_to_var[k].varValue = float(val); hit += 1
    if hit < len(var_map):
        low_map = {n.lower(): n for n in name_to_var}
        for k, val in var_map.items():
            kl = k.lower()
            if kl in low_map and name_to_var[low_map[kl]].varValue is None:
                name_to_var[low_map[kl]].varValue = float(val)

    try:
        current_obj = pulp_problem.objective.value()
    except Exception:
        current_obj = None
    if current_obj is None and objv is not None:
        current_obj = float(objv)

    status_code = pl.LpStatusOptimal if "optimal" in (status or "") else pl.LpStatusNotSolved
    return status_code, current_obj, var_map, req_id
