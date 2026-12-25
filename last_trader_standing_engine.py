#!/usr/bin/env python3
"""LTS-001 six-seat offline research replay. No live trading authority."""
import argparse,csv,json,random,secrets
from dataclasses import asdict,dataclass,field
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
SYMS=("SPY","QQQ","IWM","DIA","EFA","TLT","GLD","XLE");N=1200;CAP=100000.;WARM=200;QEND=900
META={"T1":("Trend","Close>SMA50>SMA200"),"T2":("Breakout","Close>prior20High; price-only"),"T3":("Reversal","Low<prior10Low and Close>prior10Low"),"T4":("Momentum","Ret10>0 and Ret3>0"),"T5":("Mean Reversion","Close<.97*SMA20 and Close>SMA200"),"T6":("Relative Strength","Exclude SPY; Ret20>0 and Ret20>SPY Ret20")}
@dataclass
class Trade:
 symbol:str;entry_date:str;exit_date:str;entry_session:int;exit_session:int;entry_price:float;exit_price:float;shares:int;fees:float;net_pnl:float
@dataclass
class Seat:
 seat:str;name:str;formula:str;status:str="PENDING";fired_reasons:list=field(default_factory=list)
 qual_net_profit:float=0.;largest_winner:float=0.;adjusted_qual_profit:float=0.;qual_max_dd_pct:float=0.;qual_trade_count:int=0
 holdout_net_profit:float=0.;holdout_max_dd_pct:float=0.;holdout_trade_count:int=0;stressed_holdout_profit:float=0.;stressed_max_dd_pct:float=0.
 qual_trades:list=field(default_factory=list);holdout_trades:list=field(default_factory=list);qual_equity_curve:list=field(default_factory=list);holdout_equity_curve:list=field(default_factory=list)
def synth(path):
 r=random.Random(808);days=[];d=date(2021,1,4)
 while len(days)<N:
  if d.weekday()<5:days.append(d.isoformat())
  d+=timedelta(days=1)
 base=dict(SPY=380.,QQQ=310.,IWM=185.,DIA=325.,EFA=68.,TLT=115.,GLD=175.,XLE=72.);out={s:[] for s in SYMS};path.parent.mkdir(parents=True,exist_ok=True)
 with path.open("w",newline="",encoding="utf-8") as f:
  w=csv.writer(f);w.writerow(["date","symbol","open","high","low","close"])
  for s in SYMS:
   px=base[s]
   for i,day in enumerate(days):
    o=round(px,4);c=round(max(10,o*(1+r.gauss(.00035 if s in ("SPY","QQQ","XLE") else .00015,.0115))),4);h=round(max(o,c)*(1+abs(r.gauss(0,.005))),4);l=round(min(o,c)*(1-abs(r.gauss(0,.005))),4)
    b=dict(session=i+1,date=day,symbol=s,open=o,high=h,low=l,close=c);out[s].append(b);w.writerow([day,s,o,h,l,c]);px=c
 return out
def load(path):
 g={s:[] for s in SYMS};seen=set();req={"date","symbol","open","high","low","close"}
 with path.open(newline="",encoding="utf-8") as f:
  rd=csv.DictReader(f)
  if not rd.fieldnames or not req.issubset(rd.fieldnames):raise ValueError("DATA INVALID: missing required columns")
  for n,row in enumerate(rd,2):
   s=row["symbol"].strip().upper();day=row["date"].strip()
   if s not in g:raise ValueError("DATA INVALID: unexpected symbol at line "+str(n))
   try:
    if date.fromisoformat(day).isoformat()!=day:raise ValueError()
    o,h,l,c=[float(row[k]) for k in ("open","high","low","close")]
   except (ValueError,TypeError):raise ValueError("DATA INVALID: bad ISO date/OHLC at line "+str(n))
   if (s,day) in seen:raise ValueError("DATA INVALID: duplicate symbol/date at line "+str(n))
   seen.add((s,day))
   if min(o,h,l,c)<=0 or h<max(o,c) or l>min(o,c) or l>h:raise ValueError("DATA INVALID: OHLC invariant at line "+str(n))
   if g[s] and day<=g[s][-1]["date"]:raise ValueError("DATA INVALID: non-ascending dates for "+s)
   g[s].append(dict(session=len(g[s])+1,date=day,symbol=s,open=o,high=h,low=l,close=c))
 dates=[x["date"] for x in g["SPY"]]
 for s in SYMS:
  if len(g[s])!=N or [x["date"] for x in g[s]]!=dates:raise ValueError("DATA INVALID: "+s+" needs exactly 1200 aligned sessions")
 return g
def avg(x):return sum(x)/len(x)
def choose(seat,i,m):
 spy=m["SPY"];sr=spy[i]["close"]/spy[i-20]["close"]-1;cand=[]
 for s in SYMS:
  if seat=="T6" and s=="SPY":continue
  b=m[s];cl=[x["close"] for x in b];c=cl[i];rank=None
  if seat=="T1":
   a=avg(cl[i-49:i+1]);z=avg(cl[i-199:i+1])
   if c>a>z:rank=a/z-1
  elif seat=="T2":
   z=max(x["high"] for x in b[i-20:i])
   if c>z:rank=c/z-1
  elif seat=="T3":
   z=min(x["low"] for x in b[i-10:i])
   if b[i]["low"]<z and c>z:rank=c/z-1
  elif seat=="T4":
   r10=c/cl[i-10]-1;r3=c/cl[i-3]-1
   if r10>0 and r3>0:rank=r10
  elif seat=="T5":
   a=avg(cl[i-19:i+1]);z=avg(cl[i-199:i+1])
   if c<.97*a and c>z:rank=1-c/a
  elif seat=="T6":
   z=c/cl[i-20]-1
   if z>0 and z>sr:rank=z-sr
  if rank is not None:cand.append((rank,s))
 return sorted(cand,key=lambda x:(-x[0],x[1]))[0][1] if cand else "CASH"
def replay(seat,start,end,m,slip=2.,fee=1.):
 cash=CAP;peak=CAP;dd=0.;holding=None;qty=0;entry=0.;entryday="";entrysess=0;trades=[];curve=[]
 for i in range(start,end-1):
  sig=choose(seat,i,m);j=i+1;day=m["SPY"][j]["date"]
  if holding and sig!=holding:
   px=m[holding][j]["open"]*(1-slip/10000);pro=qty*px-fee;pnl=pro-(qty*entry+fee);trades.append(Trade(holding,entryday,day,entrysess,j+1,round(entry,4),round(px,4),qty,2*fee,round(pnl,2)));cash+=pro;holding=None;qty=0
  if not holding and sig!="CASH":
   px=m[sig][j]["open"]*(1+slip/10000);n=int(max(0,cash-fee)//px)
   if n:cash-=n*px+fee;holding=sig;qty=n;entry=px;entryday=day;entrysess=j+1
  eq=cash+(qty*m[holding][j]["close"] if holding else 0);peak=max(peak,eq);dd=max(dd,(peak-eq)/peak*100);curve.append(dict(session=j+1,date=day,equity=round(eq,2)))
 if holding:
  j=end-1;day=m[holding][j]["date"];px=m[holding][j]["close"]*(1-slip/10000);pro=qty*px-fee;pnl=pro-(qty*entry+fee);trades.append(Trade(holding,entryday,day,entrysess,j+1,round(entry,4),round(px,4),qty,2*fee,round(pnl,2)));cash+=pro;peak=max(peak,cash);dd=max(dd,(peak-cash)/peak*100)
  if curve:curve[-1]["equity"]=round(cash,2)
 return round(cash-CAP,2),round(dd,2),trades,curve
def run(prices=None,seal=False,ledger_path=None):
 demo=prices is None;m=synth(Path("logs/lts_offline_synthetic_prices.csv")) if demo else load(prices);seats=[]
 for code,(name,formula) in META.items():
  e=Seat(code,"LTS "+name+" Trader",formula);p,d,t,c=replay(code,WARM,QEND,m);e.qual_net_profit=p;e.qual_max_dd_pct=d;e.qual_trade_count=len(t);e.qual_trades=[asdict(x) for x in t];e.qual_equity_curve=c;e.largest_winner=max([x.net_pnl for x in t if x.net_pnl>0] or [0]);e.adjusted_qual_profit=round(p-e.largest_winner,2)
  if len(t)<10:e.fired_reasons.append("QUAL_TRADES_LT_10")
  if d>10:e.fired_reasons.append("QUAL_DRAWDOWN_GT_10")
  if p<=0:e.fired_reasons.append("QUAL_PROFIT_NOT_POSITIVE")
  if e.adjusted_qual_profit<=0:e.fired_reasons.append("SINGLE_WIN_DEPENDENCE")
  if not e.fired_reasons:
   hp,hd,ht,hc=replay(code,QEND,N,m,2,1);sp,sd,_,_=replay(code,QEND,N,m,10,5);e.holdout_net_profit=hp;e.holdout_max_dd_pct=hd;e.holdout_trade_count=len(ht);e.holdout_trades=[asdict(x) for x in ht];e.holdout_equity_curve=hc;e.stressed_holdout_profit=sp;e.stressed_max_dd_pct=sd
   if len(ht)<5:e.fired_reasons.append("HOLDOUT_TRADES_LT_5")
   if hd>10:e.fired_reasons.append("HOLDOUT_DRAWDOWN_GT_10")
   if sd>10:e.fired_reasons.append("STRESSED_DRAWDOWN_GT_10")
   if hp<=0 or sp<=0:e.fired_reasons.append("HOLDOUT_PROFIT_NOT_POSITIVE")
  e.status="FIRED" if e.fired_reasons else "SURVIVOR";seats.append(e)
 survivors=sorted([e for e in seats if e.status=="SURVIVOR"],key=lambda e:(-e.stressed_holdout_profit,e.holdout_max_dd_pct,e.seat));win=survivors[0] if survivors else None;ts_part=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f");rid=f"LTS001-{ts_part}-{secrets.token_hex(3)}"
 report=dict(project_id="LTS-001",run_id=rid,is_demo_data=demo,data_source="OFFLINE_SYNTHETIC_PROTOTYPE_DATA" if demo else "HISTORICAL_CSV",starting_capital_per_seat=CAP,live_execution_authority="NONE",implementation_status="PROTOTYPE_REVIEW",hiring_decision=("RESEARCH CANDIDATE: "+win.seat if win else "NO HIRE"),leaderboard=[asdict(x) for x in seats])
 report_bytes=(json.dumps(report,indent=2)+"\n").encode("utf-8")
 runs_dir=Path("logs/lts_runs");runs_dir.mkdir(parents=True,exist_ok=True)
 immutable_report_path=runs_dir/(rid+".json")
 if immutable_report_path.exists():raise FileExistsError("Refusing to overwrite immutable LTS run artifact: "+str(immutable_report_path))
 immutable_report_path.write_bytes(report_bytes)
 latest_mirror_path=Path("logs/lts001_audit_report.json");latest_mirror_path.parent.mkdir(parents=True,exist_ok=True);latest_mirror_path.write_bytes(report_bytes)
 if seal:
  from scrollverse_continuity_engine import ContinuityEngine
  eng=ContinuityEngine(ledger_path=ledger_path) if ledger_path else ContinuityEngine()
  eng.record_event(event_id="SV-"+rid,domain="LTS-001",event_type="quantitative_replay",status_tag="PROTOTYPED" if demo else "TESTED",author="LTS-001 research engine",payload={"run_id":rid,"data_source":report["data_source"],"hiring_decision":report["hiring_decision"],"survivor_count":len(survivors)},artifact_path=immutable_report_path)
 return report
def main():
 p=argparse.ArgumentParser();p.add_argument("--prices",type=Path);p.add_argument("--seal",action="store_true");p.add_argument("--ledger",type=Path,help="Optional path to target continuity JSONL ledger");a=p.parse_args()
 try:r=run(a.prices,a.seal,a.ledger)
 except (ValueError,ImportError) as e:p.exit(2,"ERROR: "+str(e)+"\n")
 print(json.dumps({k:v for k,v in r.items() if k!="leaderboard"}|{"seats":[{"seat":x["seat"],"status":x["status"],"qual_net_profit":x["qual_net_profit"],"adjusted_qual_profit":x["adjusted_qual_profit"],"holdout_net_profit":x["holdout_net_profit"],"stressed_holdout_profit":x["stressed_holdout_profit"],"stressed_max_dd_pct":x["stressed_max_dd_pct"],"fired_reasons":x["fired_reasons"]} for x in r["leaderboard"]]},indent=2))
if __name__=="__main__":main()
