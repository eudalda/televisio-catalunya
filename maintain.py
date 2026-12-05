import concurrent.futures as cf
import datetime as dt
import gzip, json, pathlib, re, subprocess, time, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter

ROOT=pathlib.Path(__file__).parent
NOW=dt.datetime.now(dt.timezone.utc)
BASE="https://raw.githubusercontent.com/eudalda/televisio-catalunya/main/"
EPG=["https://www.tdtchannels.com/epg/TV.xml.gz","https://i.mjh.nz/PlutoTV/es.xml.gz"]
def read_json(name, default):
    try: return json.loads((ROOT/name).read_text())
    except (OSError,ValueError): return default
def save(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
def download(url,limit=40000000):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as r:
        return r.read(limit+1),r.headers.get_content_type()
def probe(url):
    start=time.monotonic()
    try:
        p=subprocess.run(["ffprobe","-v","error","-rw_timeout","12000000","-show_streams","-show_format","-of","json",url],capture_output=True,text=True,timeout=30)
        data=json.loads(p.stdout or "{}")
        streams=data.get("streams",[])
        videos=[x for x in streams if x.get("codec_type")=="video"]
        v=max(videos,key=lambda x:x.get("height") or 0,default={})
        a=next((x for x in streams if x.get("codec_type")=="audio"),{})
        elapsed=round(time.monotonic()-start,1)
        if p.returncode or not v or not a: return {"ok":False,"reason":"no s'ha detectat vídeo i àudio","detail":p.stderr[-1200:]}
        p=subprocess.run(["ffmpeg","-nostdin","-v","error","-rw_timeout","12000000","-i",url,"-t","5","-map","0:v:0","-map","0:a:0","-f","null","-"],capture_output=True,timeout=35)
        return {"ok":p.returncode==0,"height":v.get("height"),"width":v.get("width"),"video_codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),"fps":v.get("avg_frame_rate"),"available_heights":sorted({x.get("height") for x in videos if x.get("height")}),"bitrate":data.get("format",{}).get("bit_rate"),"probe_seconds":elapsed,"reason":"" if p.returncode==0 else "error de descodificació","detail":p.stderr.decode(errors="replace")[-1200:]}
    except Exception as e: return {"ok":False,"reason":type(e).__name__}
def logo_ok(url):
    if not url: return False
    try:
        b,t=download(url,2000000)
        return len(b)>100 and t.startswith("image/")
    except Exception: return False
channels=read_json("channels.json",[])
assert channels and len({c["key"] for c in channels})==len(channels)
assert [c["key"] for c in channels[:11]]==["ch1","ch3","ch5","ch7","ch9","ch11","ch13","ch15","ch17","ch19","ch21"], "Cal preservar els canals catalans en primera posició"
previous=read_json("status.json",{})
old={r.get("key"):r for r in previous.get("results",[])}
changes=[]
def check(c):
    prior=old.get(c["key"],{})
    current=c["sources"][0]
    result=probe(current)
    streak=0 if result["ok"] else prior.get("failure_streak",0)+1
    change=None
    # Geo-blocking is indistinguishable from outage on a cloud runner.
    # Only explicitly approved same-channel sources may replace a failing source.
    alternative_tests=[]
    if not result["ok"]:
        for alt in c.get("approved_alternatives",[]):
            if alt==current: continue
            test=probe(alt)
            alternative_tests.append({"url":alt,**test})
            if test["ok"] and streak>=2:
                change={"key":c["key"],"name":c["name"],"from":current,"to":alt}
                c["sources"]=[alt]+[u for u in c["sources"] if u!=alt]
                result=test
                streak=0
                break
    return dict(result,key=c["key"],channel=c["name"],group=c["group"],failure_streak=streak,alternative_tests=alternative_tests,logo_ok=logo_ok(c["logo"]),change=change)
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    results=list(pool.map(check,channels))
changes=[r["change"] for r in results if r["change"]]
# Merge only exact known XMLTV identifiers; never invent programme listings.
wanted={c["epg_id"] for c in channels if c["epg_id"]}
tv=ET.Element("tv",{"generator-info-name":"Televisió Catalunya"})
defs={}; programmes={}; epg_errors=[]
def parse_time(value):
    try: return dt.datetime.strptime(value,"%Y%m%d%H%M%S %z")
    except (ValueError,TypeError): return None
for url in EPG:
    try:
        raw,_=download(url)
        if raw[:2]==b"\x1f\x8b": raw=gzip.decompress(raw)
        tree=ET.fromstring(raw)
        for node in tree.findall("channel"):
            if node.get("id") in wanted: defs.setdefault(node.get("id"),node)
        for p in tree.findall("programme"):
            start=parse_time(p.get("start")); stop=parse_time(p.get("stop"))
            if p.get("channel") in wanted and start and stop and stop>NOW and start<NOW+dt.timedelta(days=7):
                programmes.setdefault((p.get("channel"),start.isoformat()),p)
    except Exception as e: epg_errors.append({"source":url,"error":type(e).__name__})
counts=Counter(k[0] for k in programmes)
for c in channels:
    if c["epg_id"] in defs: continue
    if c["epg_id"] and counts[c["epg_id"]]:
        node=ET.Element("channel",id=c["epg_id"]); ET.SubElement(node,"display-name").text=c["name"]; defs[c["epg_id"]]=node
for node in defs.values(): tv.append(node)
for p in programmes.values(): tv.append(p)
# If every source fails, keep the last published EPG and report stale data.
if programmes:
    (ROOT/"epg.xml.gz").write_bytes(gzip.compress(ET.tostring(tv,encoding="utf-8",xml_declaration=True),mtime=0))
for c,r in zip(channels,results): r["epg_programmes"]=counts[c["epg_id"]]
# Preserve URL and order. Only change EPG header after successful consolidation.
if changes or programmes:
    old_header=(ROOT/"tv.m3u").read_text().splitlines()[0]
    header='#EXTM3U url-tvg="'+BASE+'epg.xml.gz"' if programmes else old_header
    lines=[header]
    for c in channels:
        lines += ['#EXTINF:-1 tvg-id="'+c["epg_id"]+'" tvg-name="'+c["name"]+'" tvg-logo="'+c["logo"]+'" group-title="'+c["group"]+'",'+c["name"],c["sources"][0]]
    (ROOT/"tv.m3u").write_text("\n".join(lines)+"\n")
save("channels.json",channels)
summary={"checked_at":NOW.isoformat(),"total":len(results),"operational":sum(r["ok"] for r in results),"full_hd":sum(r["ok"] and (r.get("height") or 0)>=1080 for r in results),"epg_covered":sum(r["epg_programmes"]>0 for r in results),"logos":sum(r["logo_ok"] for r in results),"epg_errors":epg_errors,"results":results}
save("status.json",summary)
history=read_json("history.json",[])
history.append({k:v for k,v in summary.items() if k!="results"}|{"changes":changes})
save("history.json",history[-90:])
print(json.dumps({k:v for k,v in summary.items() if k!="results"},ensure_ascii=False))
