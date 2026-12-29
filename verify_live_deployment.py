#!/usr/bin/env python3
"""Bounded read-only HTTPS inventory; never self-certifies production LIVE."""
import argparse,hashlib,json,re,sys
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError,URLError
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,urlopen
BAD=[r"window\.ethereum",r"window\.solana",r"walletconnect",r"connectwallet",r"eth_sendtransaction",r"personal_sign",r"sendrawtransaction",r"private[_-]?key",r"seed[_-]?phrase",r"mnemonic",r"brokerage\.connect",r"place[_-]?order"]
MARKERS=["PROTOTYPE_REVIEW","HYPOTHETICAL","no live brokerage authority"]
class Parser(HTMLParser):
 def __init__(self): super().__init__();self.resources=[];self.inline=[];self.in_script=False
 def handle_starttag(self,t,a):
  a=dict(a)
  if t=="script":
   self.in_script=True
   if a.get("src"): self.resources.append((a["src"],"script"))
   else:self.inline.append("")
  elif t=="link" and a.get("href"):
   rel=set((a.get("rel") or "").lower().split())
   if rel&{"stylesheet","modulepreload","preload","icon"}:self.resources.append((a["href"],"style" if "stylesheet" in rel else "asset"))
 def handle_endtag(self,t):
  if t=="script":self.in_script=False
 def handle_data(self,d):
  if self.in_script and self.inline:self.inline[-1]+=d
def same_origin(a,b):
 x,y=urlsplit(a),urlsplit(b)
 return (x.scheme.lower(),(x.hostname or "").lower(),x.port)==(y.scheme.lower(),(y.hostname or "").lower(),y.port)
def fetch(url,timeout,limit):
 try:
  req=Request(url,headers={"User-Agent":"ScrollVerse-ReadOnly-Probe/1.0","Accept":"text/html,application/javascript,text/css,*/*"})
  with urlopen(req,timeout=timeout) as r:
   body=r.read(limit+1)
   if len(body)>limit:raise ValueError("Resource size limit exceeded: "+url)
   return {"status":r.status,"url":r.geturl(),"body":body,"sha256":hashlib.sha256(body).hexdigest()}
 except HTTPError as e:return {"status":e.code,"url":e.geturl(),"body":b"","sha256":None,"error":str(e)}
 except (URLError,TimeoutError,OSError) as e:return {"status":None,"url":url,"body":b"","sha256":None,"error":str(e)}
def scan(text):
 bad=[p for p in BAD if re.search(p,text,re.I)]
 return bad,{m:m.lower() in text.lower() for m in MARKERS}
def probe(base_url,routes,timeout=12,max_bytes=5000000,max_resources=250):
 base=base_url.rstrip("/")+"/"
 if urlsplit(base).scheme!="https" or not urlsplit(base).hostname:raise ValueError("An absolute HTTPS base URL is required")
 results=[]
 for route in routes:
  url=urljoin(base,route.lstrip("/"));page=fetch(url,timeout,max_bytes)
  item={"route":route,"url":url,"http_status":page["status"],"final_url":page["url"],"redirect_same_origin":same_origin(base,page["url"]),"html_sha256":page["sha256"],"resources":[],"findings":[],"guardrail_markers":{m:False for m in MARKERS}}
  if page["status"]!=200 or not same_origin(base,page["url"]):
   item["findings"].append("route_http_or_origin_failure");results.append(item);continue
  html=page["body"].decode("utf-8","replace");bad,marks=scan(html);item["guardrail_markers"].update(marks)
  if bad:item["findings"].append("forbidden_pattern_in_html:"+",".join(bad))
  parser=Parser();parser.feed(html)
  if len(parser.resources)>max_resources:item["findings"].append("resource_inventory_truncated")
  for raw,kind in parser.resources[:max_resources]:
   asset_url=urljoin(page["url"],raw);resource={"url":asset_url,"kind":kind}
   if not same_origin(base,asset_url):resource["status"]="external_not_fetched";item["resources"].append(resource);continue
   asset=fetch(asset_url,timeout,max_bytes);resource.update(status=asset["status"],sha256=asset["sha256"])
   if asset["status"]!=200 or not same_origin(base,asset["url"]):item["findings"].append("asset_http_or_origin_failure:"+asset_url)
   bad,found=scan(asset["body"].decode("utf-8","replace"))
   if bad:item["findings"].append("forbidden_pattern_in_asset:"+asset_url+":"+",".join(bad))
   for marker,present in found.items():
    if present:item["guardrail_markers"][marker]=True
   item["resources"].append(resource)
  bad,found=scan("\n".join(parser.inline))
  if bad:item["findings"].append("forbidden_pattern_in_inline_script:"+",".join(bad))
  for marker,present in found.items():
   if present:item["guardrail_markers"][marker]=True
  missing=[m for m,v in item["guardrail_markers"].items() if not v]
  if missing:item["findings"].append("missing_guardrail_markers:"+",".join(missing))
  if not item["resources"]:item["findings"].append("no_static_resources_discovered")
  results.append(item)
 ok=all(x["http_status"]==200 and x["redirect_same_origin"] for x in results)
 clean=all(not x["findings"] for x in results)
 return {"schema_version":1,"probed_at":datetime.now(timezone.utc).isoformat(),"base_url":base_url,"routes":results,"authority":{"live_execution_authority":"NONE","wallet_signing_authority":"NONE","transaction_execution":"DISABLED","production_live_status":"UNVERIFIED"},"coverage":{"same_origin_static_resources":True,"inline_scripts":True,"recursive_dynamic_chunks":False,"css_nested_assets":False,"browser_runtime":False,"workers_source_maps_fetch_xhr":False,"external_assets_scanned":False},"overall_pass":bool(ok and clean),"live_seal_eligible":False,"limitations":["Static HTTP inspection is not browser execution or proof of runtime behavior.","Dynamic imports/chunks, CSS nested URLs, workers, source maps, fetch/XHR destinations, and external assets are not exhaustively inspected.","Pattern absence is not proof that wallet, signing, or brokerage functionality is absent.","Probe output never creates LIVE status; human review and independent deployment evidence are required."]}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--url",required=True);p.add_argument("--routes",nargs="+",default=["/","/research/lts-001"]);p.add_argument("--timeout",type=int,default=12);p.add_argument("--max-bytes",type=int,default=5000000);p.add_argument("--max-resources",type=int,default=250);p.add_argument("--out",default="logs/live_deployment_probe.json");p.add_argument("--seal-live",action="store_true");a=p.parse_args()
 if a.seal_live:p.error("--seal-live is disabled: HTTP probe cannot authorize LIVE status")
 report=probe(a.url,a.routes,a.timeout,a.max_bytes,a.max_resources);out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
 print(json.dumps({"report":str(out),"overall_pass":report["overall_pass"],"live_seal_eligible":False},indent=2));return 0 if report["overall_pass"] else 2
if __name__=="__main__":sys.exit(main())
