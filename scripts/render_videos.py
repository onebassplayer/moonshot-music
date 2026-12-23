#!/usr/bin/env python3
"""Regenerate only the marked static gallery. No runtime fetch or third-party dependency."""
import json, re, html, argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
START='      <!-- BEGIN GENERATED VIDEO GALLERY -->\n'
END='      <!-- END GENERATED VIDEO GALLERY -->\n'
def render(videos, root=ROOT):
    assert isinstance(videos,list) and videos, "Video list must not be empty"
    seen=set()
    wide=[]; tall=[]
    for v in videos:
        p=v['platform']; i=v['id']; layout=v['layout']
        if p not in ('youtube','tiktok') or not re.fullmatch(r'[A-Za-z0-9_-]{11}' if p=='youtube' else r'[0-9]+',i): raise ValueError('Invalid video ID')
        if (p,i) in seen: raise ValueError('Duplicate video '+i)
        seen.add((p,i))
        if layout not in ('wide','tall'): raise ValueError('Invalid layout')
        url=v['url']
        expected=[f'https://youtu.be/{i}',f'https://youtube.com/shorts/{i}',f'https://www.youtube.com/shorts/{i}',f'https://www.youtube.com/watch?v={i}'] if p=='youtube' else [f'https://www.tiktok.com/@onebassplayer1/video/{i}']
        if url not in expected: raise ValueError('Invalid video URL')
        poster=v['poster']
        if not re.fullmatch(r'media/[\w.-]+\.(jpg|jpeg|png|webp)',poster,re.I) or not (root/poster).is_file(): raise ValueError('Missing or invalid poster: '+poster)
        if not all(isinstance(v[k],int) and v[k]>0 for k in ('width','height')): raise ValueError('Invalid poster dimensions')
        if 'srcset' in v:
            for pair in v['srcset'].split(','):
                path, size=pair.strip().split()
                if not re.fullmatch(r'media/[\w.-]+\.(jpg|jpeg|png|webp)',path,re.I) or not (root/path).is_file() or not re.fullmatch(r'\d+w',size): raise ValueError('Invalid srcset')
        esc=lambda s: html.escape(str(s),quote=True)
        src=f'https://www.youtube-nocookie.com/embed/{i}?rel=0' if p=='youtube' else f'https://www.tiktok.com/player/v1/{i}?autoplay=0&muted=0'
        platform='YouTube' if p=='youtube' else 'TikTok'
        spacing='        ' if layout=='wide' else '          '
        attrs=f' srcset="{esc(v["srcset"])}" sizes="{esc(v["sizes"])}"' if 'srcset' in v else ''
        title=esc(v['title'])
        lines=[f'<article class="video video-{layout} reveal">',f'  <div class="video-frame ratio-{layout}">',f'    <button class="video-poster" type="button" data-src="{esc(src)}" data-title="{esc(v.get("playerTitle",v["title"]))}" aria-label="{esc(v.get("ariaLabel","Play video: "+v["title"]))}">',f'      <img src="{esc(poster)}"{attrs} width="{v["width"]}" height="{v["height"]}" loading="lazy" alt="">','      <span class="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></span>','    </button>','  </div>',f'  <div class="clip-meta"><span class="cat">{esc(v["category"]).replace("·","&middot;")}</span><h3>{title}</h3><p><a href="{esc(url)}" target="_blank" rel="noopener">Watch on {platform}</a></p></div>','</article>']
        (wide if layout=='wide' else tall).append(''.join(spacing+l+'\n' for l in lines))
    return '      <div class="video-layout">\n'+''.join(wide)+('        <div class="video-verticals">\n'+''.join(tall)+'        </div>\n' if tall else '')+'      </div>\n'
def build(root=ROOT, check=False):
    path=root/'index.html'
    before=path.read_text()
    if before.count(START)!=1 or before.count(END)!=1: raise ValueError('Gallery markers missing or repeated')
    a,b=before.split(START); _,c=b.split(END)
    output=a+START+render(json.loads((root/'videos.json').read_text()),root)+END+c
    if check:
        if before!=output: raise ValueError('Gallery is stale; run scripts/render_videos.py')
    elif output!=before: path.write_text(output)
    return output
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--check',action='store_true'); args=p.parse_args(); build(check=args.check)
