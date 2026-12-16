import json, urllib.request, urllib.parse, time
B="https://api.fda.gov/device/"
def get(ep, **p):
    url=B+ep+".json?"+urllib.parse.urlencode(p, safe=':+"[]')
    try:
        with urllib.request.urlopen(url, timeout=90) as r: return json.load(r)
    except urllib.error.HTTPError as e: return {"error":e.code}
def cnt(ep, s, field, n=12):
    d=get(ep, search=s, count=field); time.sleep(0.4)
    return d["results"][:n] if isinstance(d.get("results"),list) else [{"term":"ERR","count":d}]
for c in []:
    ev=get("event", search=f"device.device_report_product_code:{c}", limit=1); rc=get("recall", search=f"product_code:{c}", limit=1)
    print(c,"MAUDE",ev.get("meta",{}).get("results",{}).get("total",ev.get("error")),"recall",rc.get("meta",{}).get("results",{}).get("total",rc.get("error")))
for c in ["NAY","OJP","PHL"]:
    s=f"device.device_report_product_code:{c}"
    yrs={}
    for r in get("event",search=s,count="date_received").get("results",[]):
        y=r["time"][:4]; yrs[y]=yrs.get(y,0)+r["count"]
    print("##",c,"by year(date_received):",dict(sorted(yrs.items())))
    print("  event_type:",[(r['term'],r['count']) for r in cnt("event",s,"event_type.exact")])
    print("  brand:",[(r['term'],r['count']) for r in cnt("event",s,"device.brand_name.exact",8)])
    print("  mfr:",[(r['term'],r['count']) for r in cnt("event",s,"device.manufacturer_d_name.exact",6)])
    time.sleep(0.4)
# sample record keys
e=get("event",search="device.device_report_product_code:NAY",limit=1)["results"][0]
print("EVENT top keys:",sorted(e.keys()))
print("  device keys:",sorted(e["device"][0].keys()))
print("  mdr_text keys:",[sorted(t.keys()) for t in e.get("mdr_text",[])][:1], "n_texts",len(e.get("mdr_text",[])))
r=get("recall",search="product_code:NAY",limit=1)["results"][0]
print("RECALL keys:",sorted(r.keys()))
for y in ["2023","2024","2025","2026"]:
    print("NAY mfr",y,[(r['term'],r['count']) for r in cnt("event",f"device.device_report_product_code:NAY+AND+date_received:[{y}0101+TO+{y}1231]","device.manufacturer_d_name.exact",4)])
    print("   report_source",y,[(r['term'],r['count']) for r in cnt("event",f"device.device_report_product_code:NAY+AND+date_received:[{y}0101+TO+{y}1231]","type_of_report.exact",4)])
print("  recall class dist NAY:",cnt("recall","product_code:NAY","root_cause_description.exact",8))
d=json.load(urllib.request.urlopen("https://api.fda.gov/download.json",timeout=60))
ev=d["results"]["device"]["event"]; print("bulk event partitions:",len(ev["partitions"]), "export",ev.get("export_date"))
print("bulk recall:",[(p["display_name"],p["size_mb"]) for p in d["results"]["device"]["recall"]["partitions"]])
