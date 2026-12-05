import json, pathlib, re, unicodedata, urllib.request, datetime
ROOT=pathlib.Path(__file__).parent
sources=["https://www.tdtchannels.com/lists/tv.m3u8","https://iptv-org.github.io/iptv/countries/es.m3u","https://iptv-org.github.io/iptv/languages/cat.m3u","https://iptv-org.github.io/iptv/subdivisions/es-ct.m3u"]
def norm(s): return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",s.lower()).encode("ascii","ignore").decode())
channels=json.loads((ROOT/"channels.json").read_text())
known={norm(c["name"]):c for c in channels}
seen=set(); candidates=[]; errors=[]
for source in sources:
    try:
        req=urllib.request.Request(source,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=25) as r: lines=r.read(8000000).decode("utf-8-sig").splitlines()
        for i,line in enumerate(lines[:-1]):
            if not line.startswith("#EXTINF:"): continue
            attrs=dict(re.findall(r'([\w-]+)="([^"]*)"',line))
            name=attrs.get("tvg-name") or line.rsplit(",",1)[-1]
            url=lines[i+1].strip()
            if not url.startswith(("https://","http://")) or url in seen: continue
            seen.add(url)
            match=known.get(norm(name))
            if match and url in match["sources"]+match.get("approved_alternatives",[]): continue
            candidates.append({"name":name,"url":url,"source":source,"existing_key":match["key"] if match else None,"logo":attrs.get("tvg-logo",""),"epg_id":attrs.get("tvg-id",""),"review":"pending; identity, rights, language and quality unverified"})
    except Exception as e: errors.append({"source":source,"error":type(e).__name__})
candidates.sort(key=lambda c:(c["existing_key"] is None,c["name"].casefold()))
(ROOT/"candidates.json").write_text(json.dumps({"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"errors":errors,"candidates":candidates},ensure_ascii=False,indent=2)+"\n")
