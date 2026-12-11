import os,json,re,datetime,urllib.request,urllib.parse,urllib.error,time
from pathlib import Path
key=os.environ.get("YOUTUBE_API_KEY")
if not key: raise SystemExit("Missing YOUTUBE_API_KEY repository secret")
def api(endpoint,**params):
    params["key"]=key
    for attempt in range(3):
        try:
            time.sleep(0.3)
            with urllib.request.urlopen("https://www.googleapis.com/youtube/v3/"+endpoint+"?"+urllib.parse.urlencode(params),timeout=30) as r:
                return json.load(r)["items"]
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt == 2:
                raise SystemExit("YouTube API HTTP "+str(e.code)) from None
            time.sleep(15 * (2 ** attempt))
p=Path("data/mixes.json")
mixes=json.loads(p.read_text())
blocked=set(json.loads(Path("blacklist.json").read_text()))
blocked_names=set(["tomorrowlandultramainstage","harmonytomorrowland","mystictomorrow","djjarecki","advhitmusic","melodicplaces","melayurockreborn","visasoundcreations","divineafrohouse","afrohouseclub","koffienoir","sunsetafro","afroparadise","afrodeepvanta","dodgesoundz","technoaddict","djwingboy","bassasf","nightshiftloungemelodictechnohouse","luxenzatomorrowland","dannybhollywoodmusic","festivalenergy","zynoviatomorrowland","futurepulse","afronesia","voltrx","deepmelodictechno","deepmelodictechnoj4u","afrosouls01","alexosbp","noiraofficialmk","afrosouls","noiraofficial"])
def norm_block(v): return re.sub(r"[^a-z0-9]", "", str(v or "").lower())
seen={m["id"] for m in mixes} | blocked
cutoff=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(days=7)).isoformat()
queries=["Cercle DJ set","Boiler Room DJ set","Mixmag Lab DJ set","Tomorrowland DJ set","DJ Mag live set","house DJ set","techno DJ set","trance DJ set","drum and bass DJ set","megamix DJ"]
hip_queries=["hip hop DJ set old school","90s 2000s hip hop megamix boom bap","R&B DJ mix","CZ SK rap DJ mix","DJ Jazzy Jeff DJ Premier DMC turntablism scratch DJ set","Boiler Room hip hop DJ set"]
# Alternate search groups across the four daily runs to limit shared API usage.
slot=datetime.datetime.now(datetime.timezone.utc).hour//6
star_queries=["Anyma Tale Of Us ARTBAT DJ set","Boris Brejcha Ann Clue DJ set","Carl Cox UMEK Adam Beyer DJ set","Black Coffee Keinemusik DJ set","Solomun Marco Carola DJ set","Charlotte de Witte Amelie Lens DJ set","Sasha John Digweed Hernan Cattaneo DJ set","Richie Hawtin Sven Vath Tiesto DJ set"]
queries=(queries+hip_queries)[slot%4::4]+star_queries[slot%4::4]
ids={}
for q in queries:
    for v in api("search",part="snippet",type="video",videoDuration="long",publishedAfter=cutoff,maxResults=25,q=q):
        i=v["id"]["videoId"]
        if i not in seen: ids.setdefault(i,q)
added=[]
for start in range(0,len(ids),50):
    for v in api("videos",part="snippet,contentDetails,status",id=",".join(list(ids)[start:start+50])):
        s=v["snippet"]; title=s["title"]; channel=s["channelTitle"]; t=title.lower()
        if v["id"] in blocked or s.get("channelId") in blocked or norm_block(channel) in blocked_names: continue
        if v["id"] in {"5tx1Q21aPzg", "C52q6_w4mSQ"} or v["status"].get("containsSyntheticMedia") or re.search(r"melayu rock reborn|visa sound creations|afronesia|voltrx|deep melodic techno|deepmelodictechno-j4u",channel,re.I): continue
        if s.get("liveBroadcastContent")!="none" or not v["status"].get("embeddable") or s.get("categoryId")!="10": continue
        if re.search(r"\b(ai generated|ai music|suno|udio|reaction|tutorial|teaser|shorts|playlist)\b",t+" "+s.get("description","").lower()[:500]): continue
        if not re.search(r"\b(dj set|live set|full set|megamix|mix|boiler room|cercle|tomorrowland|mixmag|b2b)\b",t): continue
        d=re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",v["contentDetails"]["duration"])
        if not d or sum(int(x or 0)*f for x,f in zip(d.groups(),[3600,60,1]))<1200: continue
        if s["publishedAt"][:10]<cutoff[:10]: continue
        genre=next((g for pattern,g in [(r"\b(?:hip[ -]?hop|rap|boom bap|turntablism|scratch|dmc)\b","Hip Hop"),(r"\b(?:r\s*&\s*b|rnb|rhythm and blues)\b","R&B"),(r"\btrance\b","Trance"),(r"\b(?:drum\s*(?:and|&|n)\s*bass|dnb)\b","Drum & Bass"),(r"\btechno\b","Techno"),(r"\bhouse\b","House")] if re.search(pattern,t+" "+channel.lower())),"Other")
        if genre=="Other" and ids[v["id"]] in hip_queries and re.search(r"\b(?:jazzy jeff|dj premier)\b",t+" "+channel.lower()): genre="Hip Hop"
        added.append(dict(id=v["id"],title=title,dj=channel,genre=genre,url="https://www.youtube.com/watch?v="+v["id"],publishedAt=s["publishedAt"][:10],categories=["megamix"] if "megamix" in t else [],source=channel,channelId=s.get("channelId"),selection="Automatic scanner"))
added.sort(key=lambda m:m["publishedAt"],reverse=True)
hip=[m for m in added if m["genre"] in ("Hip Hop","R&B")][:15]
chosen=hip+[m for m in added if m not in hip][:50-len(hip)]
if chosen: p.write_text(json.dumps(mixes+chosen,ensure_ascii=False,indent=2)+"\n")
print("Candidates:",len(ids),"Added:",min(len(added),50))
