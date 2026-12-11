import json, re
from bs4 import BeautifulSoup
from pathlib import Path
for filename in ["nl-awards.html","nlhs-plan.html","nl-budget.html"]:
    p=Path("/private/tmp")/filename
    if not p.exists(): continue
    soup=BeautifulSoup(p.read_text(),"html.parser")
    main=soup.find("main") or soup
    print("SOURCE",filename)
    print(main.get_text(" ",strip=True)[-24000:])
    print([(a.get_text(" ",strip=True),a.get("href")) for a in main.find_all("a",href=True) if re.search(r"202[1-6]|pdf|strateg|plan|award",a.get("href",""),re.I)])
p=Path("/private/tmp/canadabuys-resource.json")
if p.exists(): print("CANADABUYS",json.load(p.open())["result"])
