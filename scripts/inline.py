from pathlib import Path
d=Path('demo')
s=(d/'index.html').read_text().replace('<link rel=stylesheet href="style.css">','<style>'+(d/'style.css').read_text()+'</style>')
for k in ['data','ui']:s=s.replace(f'<script src="{k}.js"></script>','<script>'+(d/(k+'.js')).read_text()+'</script>')
Path('scripts/guide.html').write_text(s)
