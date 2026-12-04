from pathlib import Path
import re,subprocess,collections,json
p=Path(__file__).resolve().parent
html=list(p.glob('*.html'));js=list(p.glob('*.js'));css=list(p.glob('*.css'))
missing=[];dups=[];bad_js=[]
for f in html:
 s=f.read_text(encoding='utf-8',errors='replace')
 for tag,attr in [('script','src'),('link','href'),('a','href'),('img','src')]:
  for v in re.findall(r'<'+tag+r'\b[^>]*\b'+attr+r'\s*=\s*["\']([^"\']+)',s,re.I):
   v=v.split('?')[0].split('#')[0]
   if v and not v.startswith(('http:','https:','data:','mailto:','tel:','javascript:','//','pgh-media:')) and not (p/v).exists():missing.append([f.name,v])
 ids=re.findall(r'\bid\s*=\s*["\']([^"\']+)',s)
 dups += [[f.name,k] for k,n in collections.Counter(ids).items() if n>1]
for f in js:
 r=subprocess.run(['node','--check',str(f)],capture_output=True,text=True)
 if r.returncode:bad_js.append(f.name)
print(json.dumps(dict(html=len(html),js=len(js),css=len(css),missing_links=missing,duplicate_ids=dups,js_syntax_errors=bad_js),ensure_ascii=False,indent=2))
