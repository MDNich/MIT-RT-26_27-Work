"""Execute with ACP.exe -b 1. Runtime probe only; no engineering material model."""
import json
import os
import traceback

root = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(root, 'acp_runtime_receipt.json')
record = {'kind': 'ACP native scripting probe', 'engineering_solve': False}
try:
    record['database_type'] = str(type(db))
    model = db.create_model(name='carbon_runtime_probe')
    record['model_name'] = model.name
    record['model_type'] = str(type(model))
    record['model_methods'] = [x for x in dir(model) if any(k in x.lower() for k in ('import','export','save','material','fabric','rosette','selection','ply','solid')) and not x.startswith('_')]
    record['passed'] = True
except Exception:
    record['passed'] = False
    record['traceback'] = traceback.format_exc()
finally:
    with open(out,'w') as f:
        json.dump(record,f,indent=2)
