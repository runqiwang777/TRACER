# Run the proof-repair example in PowerShell

This walkthrough uses the existing equality-chain example and a supplied proof
candidate. The mock provider runs without a model account or API key. The first
setup can download Python packages and the Lean version pinned in
[`lean-toolchain`](../lean-toolchain).

## Set up the environment

Install Python 3.11 or later and follow the [Lean installation guide](https://lean-lang.org/install/)
to install Lean and Lake through Elan. Open PowerShell in the root of your TRACER
checkout, where `requirements.txt` and `lean-toolchain` are located.

```powershell
python --version
lake --version
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
lake build
```

## Run one proof repair

```powershell
& .\.venv\Scripts\python.exe src/agent.py solve --file docs/examples/equality_chain.lean --theorem equality_chain --condition B --provider mock --mock-candidate 'by exact hxy.trans hyz' --max-rounds 1 --timeout 120
```

A successful run exits with code 0 and prints this JSON on the last line:

```json
{"compile_ok": true, "round": 1, "condition": "B", "provider": "mock"}
```

Open the saved Lean proof and inspect the run record:

```powershell
Get-Content .\results\solutions\B\equality_chain__equality_chain.lean
Get-Content .\results\agent_runs.jsonl -Tail 1
```

The solution contains `by exact hxy.trans hyz` in the proof body. The two
files are written under `results`; the original
[`equality_chain.lean`](examples/equality_chain.lean) is still the input exercise.
This smoke check verifies Lean compilation and artifact creation with the supplied
candidate.

## Run the automated check

From the repository root after setup, run:

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_equality_chain_cli.py
```

The test runs the same CLI with a temporary cache, log and solution directory.
It compares the exercise byte for byte and invokes Lean again on the saved proof.
The existing CI test runner discovers this test automatically.
