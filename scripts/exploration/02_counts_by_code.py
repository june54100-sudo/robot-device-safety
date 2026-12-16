import json, urllib.request, urllib.parse, time
B="https://api.fda.gov/device/"
def get(ep, **p):
    url=B+ep+".json?"+urllib.parse.urlencode(p, safe=':+"[]')
    try:
        with urllib.request.urlopen(url, timeout=90) as r: return json.load(r)
    except urllib.error.HTTPError as e: return {"error":e.code}
for reg in ["876.1500","882.4560","890.3480"]:
    d=get("classification", search=f'regulation_number:"{reg}"', limit=100)
    print("## reg",reg)
    for r in d.get("results",[]): print("  ",r["product_code"],r["device_name"][:70])
    time.sleep(0.4)
codes=["NAY","QSM","PHL","OLO","NEQ"]
for c in codes:
    ev=get("event", search=f"device.device_report_product_code:{c}", limit=1)
    rc=get("recall", search=f"product_code:{c}", limit=1)
    en=get("enforcement", search=f'product_code:"{c}"', limit=1)
    print(c,"MAUDE",ev.get("meta",{}).get("results",{}).get("total",ev.get("error")),
          "recall",rc.get("meta",{}).get("results",{}).get("total",rc.get("error")),
          "enforcement",en.get("meta",{}).get("results",{}).get("total",en.get("error")))
    time.sleep(0.5)
