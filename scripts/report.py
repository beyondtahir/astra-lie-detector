"""A portable, private review page. Contains only measurements, never source media."""
from pathlib import Path
import json


def render(summary, samples):
    template = (Path(__file__).resolve().parents[1]/"assets"/"review.html").read_text(encoding="utf-8")
    payload = json.dumps({"summary":summary,"rows":samples},ensure_ascii=True,allow_nan=False,
                         separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return template.replace("__ASTRA_DATA__",payload)
