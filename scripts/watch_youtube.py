#!/usr/bin/env python3
"""Read-only YouTube upload watch. Emits candidate JSON, never writes gallery or publishes.
Use --baseline file.json to snapshot existing feed IDs and opt out of historical backlog.
"""
import argparse,json,re,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
NS={'a':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015'}
def parse_feed(raw,channel):
    tree=ET.fromstring(raw)
    if tree.findtext('yt:channelId',namespaces=NS)!=channel: raise ValueError('Feed channel mismatch')
    rows=[]
    for item in tree.findall('a:entry',NS):
        i=item.findtext('yt:videoId',namespaces=NS)
        if not i or not re.fullmatch(r'[A-Za-z0-9_-]{11}',i): raise ValueError('Bad feed video ID')
        if item.findtext('yt:channelId',namespaces=NS)!=channel: raise ValueError('Entry channel mismatch')
        rows.append({'platform':'youtube','id':i,'title':item.findtext('a:title',namespaces=NS),'published':item.findtext('a:published',namespaces=NS),'url':f'https://youtu.be/{i}','status':'requires public/embed/orientation/poster/rights review'})
    return rows
def candidates(rows,known,baseline=()):
    seen=set(known)|set(baseline); result=[]
    for row in rows:
        if row['id'] not in seen:
            result.append(row)
            seen.add(row['id'])
    return result
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('channel',help='Verified YouTube channel ID, not a handle')
    ap.add_argument('--feed-file',type=Path,help='Use an offline test fixture instead of the live feed')
    ap.add_argument('--baseline',type=Path,help='Optional JSON list of previously seen IDs; read-only')
    ap.add_argument('--snapshot',action='store_true',help='Print all current feed IDs for baseline review')
    args=ap.parse_args()
    if not re.fullmatch(r'UC[A-Za-z0-9_-]{22}',args.channel): ap.error('Need verified channel ID')
    if args.feed_file: raw=args.feed_file.read_bytes()
    else:
        request=urllib.request.Request('https://www.youtube.com/xml/feeds/videos.xml?channel_id='+args.channel,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(request,timeout=20) as response: raw=response.read(2_000_000)
    rows=parse_feed(raw,args.channel)
    known=[v['id'] for v in json.loads((ROOT/'videos.json').read_text()) if v['platform']=='youtube']
    baseline=json.loads(args.baseline.read_text()) if args.baseline else []
    print(json.dumps([r['id'] for r in rows] if args.snapshot else candidates(rows,known,baseline),indent=2))
if __name__=='__main__': main()
