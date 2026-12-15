"""Empaqueta el corte sin repetir nombres de campo ni geometrías."""
import json
import sys
from regional import HERE, read, build


def compact(cfg):
    rows = build(cfg)
    fields = sorted(next(iter(rows.values())))
    return {"campos": fields, "filas": {k: [r[f] for f in fields] for k, r in sorted(rows.items())}}


if __name__ == "__main__":
    cfg = read(HERE / (sys.argv[1] + ".json"))
    print(json.dumps(compact(cfg), ensure_ascii=False, separators=(",", ":")))
