import concurrent.futures, json, pathlib, urllib.request, datetime
root = pathlib.Path(__file__).parent
lines = (root/'tv.m3u').read_text(encoding='utf-8-sig').splitlines()
channels = [(line.split('",',1)[-1], lines[i+1]) for i,line in enumerate(lines[:-1]) if line.startswith('#EXTINF:') and lines[i+1].startswith(('https://','http://'))]
def check(item):
    name,url=item
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=15) as r:
            data=r.read(4096)
            return {'channel':name,'status':'manifest accessible' if b'#EXTM3U' in data else 'response received; playback unverified','http':r.status}
    except Exception as e:
        return {'channel':name,'status':'check failed','detail':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    results=list(pool.map(check,channels))
(root/'status.json').write_text(json.dumps({'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'results':results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'Checked {len(results)} URLs; playback not verified.')
