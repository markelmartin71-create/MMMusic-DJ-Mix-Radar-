import os,json,re,datetime,urllib.request,urllib.parse
from pathlib import Path
key=os.environ.get("YOUTUBE_API_KEY")
if not key: raise SystemExit("Missing YOUTUBE_API_KEY repository secret")
def api(endpoint,**params):
    params["key"]=key
    try:
        with urllib.request.urlopen("https://www.googleapis.com/youtube/v3/"+endpoint+"?"+urllib.parse.urlencode(params),timeout=30) as r:
            return json.load(r)["items"]
    except urllib.error.HTTPError as e:
        raise SystemExit("YouTube API HTTP "+str(e.code)) from None
p=Path("data/mixes.json")
mixes=json.loads(p.read_text())
seen={m["id"] for m in mixes}
cutoff=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(days=7)).isoformat()
queries=["Cercle DJ set","Boiler Room DJ set","Mixmag Lab DJ set","Tomorrowland DJ set","DJ Mag live set","house DJ set","techno DJ set","trance DJ set","drum and bass DJ set","megamix DJ"]
ids={}
for q in queries:
    for v in api("search",part="snippet",type="video",videoDuration="long",publishedAfter=cutoff,maxResults=25,q=q):
        i=v["id"]["videoId"]
        if i not in seen: ids[i]=q
added=[]
for start in range(0,len(ids),50):
    for v in api("videos",part="snippet,contentDetails,status",id=",".join(list(ids)[start:start+50])):
        s=v["snippet"]; title=s["title"]; channel=s["channelTitle"]; t=title.lower()
        if s.get("liveBroadcastContent")!="none" or not v["status"].get("embeddable") or s.get("categoryId")!="10": continue
        if re.search(r"\b(ai generated|ai music|suno|udio|reaction|tutorial|teaser|shorts|playlist)\b",t+" "+s.get("description","").lower()[:500]): continue
        if not re.search(r"\b(dj set|live set|full set|megamix|mix|boiler room|cercle|tomorrowland|mixmag|b2b)\b",t): continue
        d=re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",v["contentDetails"]["duration"])
        if not d or sum(int(x or 0)*f for x,f in zip(d.groups(),[3600,60,1]))<1200: continue
        if s["publishedAt"][:10]<cutoff[:10]: continue
        genre=next((g for term,g in [("trance","Trance"),("drum and bass","Drum and Bass"),("techno","Techno"),("house","House")] if term in t),"Other")
        added.append(dict(id=v["id"],title=title,dj=channel,genre=genre,url="https://www.youtube.com/watch?v="+v["id"],publishedAt=s["publishedAt"][:10],categories=["megamix"] if "megamix" in t else [],source=channel,selection="Automatic scanner"))
added.sort(key=lambda m:m["publishedAt"],reverse=True)
if added: p.write_text(json.dumps(mixes+added[:50],ensure_ascii=False,indent=2)+"\n")
print("Candidates:",len(ids),"Added:",min(len(added),50))
