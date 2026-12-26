"""Optional authorized vendor portal handoff. No patient identifiers, login, report files or API keys."""
import os, re
from urllib.parse import urlsplit

def portal_urls():
 result={}
 for name in ('report','booking'):
  prefix='PGH_'+name.upper()+'_PORTAL_'
  url=os.getenv(prefix+'URL','').strip()
  host=os.getenv(prefix+'HOST','').strip().lower()
  if not url and not host:
   result[name]=None
   continue
  # Operator supplies both an exact approved hostname and HTTPS entry path.
  # No embedded credentials, query tokens, fragments, ports or redirects from user input.
  try:
   u=urlsplit(url)
   valid=(bool(re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}',host))
          and u.scheme=='https' and u.netloc.lower()==host and u.hostname==host
          and not u.query and not u.fragment and not re.search(r'[\s\\\x00-\x1f]',url)
          and not u.path.startswith('//'))
  except ValueError:valid=False
  if not valid:raise RuntimeError(prefix+'URL and HOST must be an approved exact HTTPS portal, without credentials or query parameters')
  result[name]=url
 return result
