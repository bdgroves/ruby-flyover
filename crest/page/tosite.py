"""Copy the packed page to a folder for brooksgroves.com/ruby-flyover/: adds the share card, canonical address and analytics. tosite.py from to"""
import re, shutil, sys
from pathlib import Path
A, B = Path(sys.argv[1]), Path(sys.argv[2]); URL = 'https://brooksgroves.com/ruby-flyover/'
for f in A.rglob('*'):
    if f.is_file(): (B / f.relative_to(A)).parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, B / f.relative_to(A))
s = (B / 'index.html').read_text(encoding='utf-8'); d = re.search(r'<meta name="description" content="([^"]+)">', s).group(1); s = re.sub(r'<meta name="claude:search"[^>]*>\n', '', s)
og = f'''<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Brooks Groves">
<meta property="og:title" content="The Ruby Crest: fly Nevada’s best trail with the record holder">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}og-1.jpg">
<meta property="og:image:width" content="1600">
<meta property="og:image:height" content="900">
<meta property="og:image:alt" content="Overland Lake in the Ruby Mountains, Nevada, below pale stone slabs, with the trail drawn in orange">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{URL}og-1.jpg">
'''
assert s.count('<meta name="theme-color"') == 1; s = s.replace('<meta name="theme-color"', og + '<meta name="theme-color"')
import hashlib; v = hashlib.sha1((B / 'app.js').read_bytes()).hexdigest()[:8]; assert s.count('src="app.js"') == 1; s = s.replace('src="app.js"', f'src="app.js?v={v}"')   # so nobody keeps an old copy
an = """<!-- ANALYTICS:START --><script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "6735f78105644b35a5b026c6e3c2b72a"}'></script><!-- ANALYTICS:END -->\n"""
assert s.count('</body>') == 1; s = s.replace('</body>', an + '</body>'); (B / 'index.html').write_text(s, encoding='utf-8'); (B / '.nojekyll').write_text(''); print('site copy', sum(f.stat().st_size for f in B.rglob('*') if f.is_file() and '.git' not in f.parts) // 1048576, 'MiB')
