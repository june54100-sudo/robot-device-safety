import json, urllib.request, urllib.parse, time
def tot(s):
    url="https://api.fda.gov/device/event.json?"+urllib.parse.urlencode({"search":s,"limit":1},safe=':+"[]_')
    try: return json.load(urllib.request.urlopen(url,timeout=90))["meta"]["results"]["total"]
    except urllib.error.HTTPError as e: return 0
for c in ["NAY","PHL"]:
    b=f"device.device_report_product_code:{c}"
    n=tot(b); time.sleep(.4)
    m=tot(b+"+AND+_missing_:date_of_event"); time.sleep(.4)
    p=tot(b+"+AND+_exists_:product_problems"); time.sleep(.4)
    print(c,"total",n,"date_of_event missing",m,f"({m/n:.1%})","product_problems exists",p,f"({p/n:.1%})")
d=json.load(urllib.request.urlopen("https://api.fda.gov/device/event.json?search=device.device_report_product_code:NAY&count=product_problems.exact",timeout=90))
print("NAY top problems:",[(r['term'],r['count']) for r in d['results'][:8]])
