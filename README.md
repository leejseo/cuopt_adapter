# cuopt_adapter

A wrapper for robustly integrating PuLP with cuOpt.

Simplifies solving PuLP-formatted linear programs using NVIDIA cuOpt.

Designed to be used as a black-box interface for LP solving regardless of CUDA version, cuOpt version, etc.

Addresses fragility in direct PuLP-cuOpt integration (which exists as of now).

## Example

See examples/example.py

```
❯ python example.py
2025-08-20 17:44:04.455 cuopt_sh_client.cuopt_self_host_client INFO Optimal
[cuOpt] reqId=d3e1b13d-5a84-4279-b03d-233dc3130dfb status=optimal obj=3.2 vars=2
1 3.2 {'x': 2.4000000000000004, 'y': 0.7999999999999999} d3e1b13d-5a84-4279-b03d-233dc3130dfb
x = 2.4000000000000004
y = 0.7999999999999999
fired 1
fired 2
2025-08-20 17:44:05.465 cuopt_sh_client.cuopt_self_host_client INFO Optimal
[cuOpt] reqId=162dca83-e571-47a5-9964-64a0c11db49f status=optimal obj=3.2 vars=2
2025-08-20 17:44:05.466 cuopt_sh_client.cuopt_self_host_client INFO Optimal
got result of 1
[cuOpt] reqId=de42688d-dab1-4141-a1fd-381e4db50974 status=optimal obj=3.0 vars=2
got result of 2
(1, 3.2, {'x': 2.4000000000000004, 'y': 0.7999999999999999}, '162dca83-e571-47a5-9964-64a0c11db49f')
(1, 3.0, {'a': 0.0, 'b': 3.0}, 'de42688d-dab1-4141-a1fd-381e4db50974')
```
