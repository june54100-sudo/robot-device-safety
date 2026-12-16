import json, sys, urllib.request, urllib.parse, time
B="https://api.fda.gov/device/"
def get(ep, **p):
    url=B+ep+".json?"+urllib.parse.urlencode(p, safe=':+"[]')
    try:
        with urllib.request.urlopen(url, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e: return {"error":e.code, "body":e.read()[:200].decode()}
# 1) classification: find robot / exoskeleton product codes
for term in ['device_name:robot*', 'device_name:exoskeleton', 'device_name:"computer controlled instrument"', 'device_name:"powered exoskeleton"']:
    d=get("classification", search=term, limit=20)
    print("##",term, d.get("meta",{}).get("results",{}).get("total"), d.get("error",""))
    for r in d.get("results",[]):
        print("  ",r.get("product_code"),r.get("device_class"),r.get("regulation_number"),r.get("device_name")[:80])
    time.sleep(0.5)
# 2) dataset totals + last updated
for ep in ["event","recall","enforcement","classification","510k"]:
    d=get(ep, limit=1); m=d.get("meta",{})
    print(ep, m.get("results",{}).get("total"), m.get("last_updated"))
    time.sleep(0.3)
