"""Assemble des images en planche (Pillow du Python de Blender)."""
import subprocess
PY = r'C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe'
CODE = '''
import sys, os
from PIL import Image
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
o = Image.new('RGB', (cols * 960, (len(files) + cols - 1) // cols * 540))
for i, f in enumerate(files):
    if os.path.exists(f): o.paste(Image.open(f).convert('RGB').resize((960, 540), Image.LANCZOS), (i % cols * 960, i // cols * 540))
o.save(out)
'''


def sheet(files, cols, out): subprocess.run([PY, '-c', CODE, str(out), str(cols), *map(str, files)], check=True)
