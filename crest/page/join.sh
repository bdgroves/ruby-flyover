#!/bin/sh
cd "$(dirname "$0")" && cat 1-shaders.js 2-world.js 2b-close.js 3-sky.js 4-flight.js 5-ui.js > ../site/app.js && node --check ../site/app.js && python3 - <<'P'
import os
s=open('index.src.html',encoding='utf-8').read(); a=open('about.html',encoding='utf-8').read() if os.path.exists('about.html') else '<dialog id="about" aria-labelledby="ab"><h2 id="ab" tabindex="-1">About</h2><button type="button" class="btn" id="ab-x">Close</button></dialog>'
open('../site/index.html','w',encoding='utf-8').write(s.replace('<!--ABOUT-->',a))
P
