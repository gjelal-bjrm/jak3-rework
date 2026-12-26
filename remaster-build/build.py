"""Construction des niveaux du remaster : geometrie refaite + textures HD, dans TOUS les niveaux concernes.

  python remaster-build/build.py            niveaux dont une entree a change
  python remaster-build/build.py --all      tout reconstruire
  python remaster-build/build.py wascitya   seulement ces niveaux

Pour chaque niveau (fichier .fr3) :
  - base : copie d'avant nos modifications de ce chantier (bases/<niveau>.fr3, prise une seule fois : version
    remaster deja validee si elle existe, sinon le jeu d'origine), ou la base propre au lieu (arene) ;
  - modifications de geometrie du lieu (GEOMETRY), combinees en UNE passe (les indices natifs changent apres
    un patch : ne jamais enchainer) ;
  - toutes les textures HD dont le nom existe dans le niveau (inventaire textures-by-level.json : un meme
    nom peut exister en copie dans plusieurs niveaux, et c'est souvent la copie que le jeu affiche) ;
  - installation dans data/ et la variante remaster (sync_variant), copie d'origine ajoutee aux variantes
    original / remaster-v1 pour que le lanceur puisse toujours comparer.
Controle : le bridge compte les textures remplacees ; le script verifie que ce compte est celui attendu.
"""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORIGINAL = ROOT.parents[1] / 'active/jak3/data/out/jak3/fr3'
BRIDGE = ROOT / 'engine-build/bin/Release/palace_mesh_bridge.exe'
DATA = ROOT / 'data/out/jak3/fr3'

TEXTURE_SETS = [ROOT / 'jardins/textures.json',                            # pelouses de Haven
                ROOT / 'plants-v4/textures.json',                           # feuillages hors du desert (feuille par feuille)
                ROOT / 'city-remaster/environment/plants-v3/textures.json',   # plantes refaites
                ROOT / 'arena-remaster/textures/textures-genshin.json',   # arene (76, style Genshin choisi)
                ROOT / 'textures-remaster/textures.json']                   # tout le decor (kit Codex)
AO = ROOT / 'arena-remaster/objects'
GEOMETRY = {
    # 'first' : grosses retouches stables (rochers, braseros...) appliquees une fois, niveau garde dans bases/ ;
    # 'patches' : ce qui change souvent, retrouve par position dans ce niveau intermediaire
    'wasstada': {'base': AO / 'wasstada-before-objects.fr3',
                 'first': [AO / 'braziers-patch.json', AO / 'spikes-patch.json',
                             ROOT / 'arena-remaster/rocks/rocks-patch.json'],
                 'patches': [ROOT / 'arena-remaster/stands/uv-rest.json', ROOT / 'arena-remaster/stands/stands-patch.json']},
    'wasstadb': {'base': AO / 'wasstadb-before-textures.fr3', 'patches': [ROOT / 'arena-remaster/scaffolds/uv-rest.json', ROOT / 'arena-remaster/scaffolds/scaffolds-patch.json']},
    'wasstadc': {'base': AO / 'wasstadc-before-textures.fr3', 'patches': []},
}
# niveaux ou les textures neuves de la geometrie comptent dans l'empreinte (redessinees souvent)
OWN_TEXTURES = {'ctysluma', 'ctyfarma', 'ctyfarmb', 'ctyslumb', 'ctyslumc', 'minec', 'mhcitya', 'slumbset', 'wascitya', 'wascityb', 'wasdoors'} | {f'desert{c}' for c in 'abcdefgh'}
# patchs de geometrie ajoutes par les chantiers suivants (ville, desert...) : fichier registre
REGISTRY = HERE / 'geometry.json'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''): h.update(block)
    return h.hexdigest()


def stamp_of(path):
    st = Path(path).stat(); return f'{Path(path).name}:{st.st_size}:{int(st.st_mtime)}'


def geometry():
    g = dict(GEOMETRY)
    if REGISTRY.exists():
        for level, spec in json.loads(REGISTRY.read_text()).items():
            g[level] = {'base': ROOT / spec['base'], 'patches': [ROOT / p for p in spec['patches']]}
    return g


def first_stage(level, spec):
    """Niveau de depart + retouches stables, garde tant que ces fichiers ne changent pas."""
    out = HERE / 'bases' / f'{level}-first.fr3'; mark = out.with_suffix('.stamp')
    stamp = '|'.join(map(stamp_of, [spec['base'], *spec['first']]))
    if out.exists() and mark.exists() and mark.read_text() == stamp: return out
    patch = {'description': f'{level} : base', 'remove': [], 'add': []}
    for p in spec['first']:
        part = json.loads(Path(p).read_text()); patch['remove'] += part['remove']; patch['add'] += part['add']
        assert not part.get('new_textures') and not part.get('add_bin') and not part.get('textures'), p
        del part
    file = HERE / 'patches' / f'{level}-first.json'; file.parent.mkdir(exist_ok=True); out.parent.mkdir(exist_ok=True)
    with file.open('w') as f: json.dump(patch, f, separators=(',', ':'))
    del patch
    run = subprocess.run([str(BRIDGE), str(spec['base']), str(file), str(out)], capture_output=True, text=True, errors='replace')
    if run.returncode: sys.exit(f'ECHEC base {level} code {run.returncode} {run.stdout[-1500:]} {run.stderr[-1500:]}')
    mark.write_text(stamp); print(f'{level:12s} base refaite', flush=True); return out


def base_of(level, geo):
    if level in geo and geo[level].get('first'): return first_stage(level, geo[level])
    if level in geo: return geo[level]['base']
    base = HERE / 'bases' / f'{level}.fr3'
    if not base.exists():
        base.parent.mkdir(parents=True, exist_ok=True)
        remaster = ROOT / 'variants/remaster/out/jak3/fr3' / f'{level}.fr3'
        shutil.copy2(remaster if remaster.exists() else ORIGINAL / f'{level}.fr3', base)
    return base


def rel_of(level):
    """Chemin du fichier dans les variantes, avec la casse deja enregistree (GAME.fr3 / game.fr3)."""
    files = json.loads((ROOT / 'variant-files.json').read_text(encoding='utf-8'))
    rel = f'out/jak3/fr3/{level}.fr3'
    for f in files:
        if f.lower() == rel.lower(): return f
    return rel


def ensure_variants(level):
    """Le lanceur verifie chaque fichier de variante : la version d'origine doit exister partout."""
    rel = rel_of(level)
    hashes = json.loads((ROOT / 'variant-hashes.json').read_text(encoding='utf-8'))
    changed = False
    for variant in ('original', 'remaster-v1'):
        if rel in hashes.get(variant, {}): continue
        target = ROOT / 'variants' / variant / rel; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ORIGINAL / f'{level}.fr3', target)
        hashes[variant][rel] = sha(target); changed = True
    if changed: (ROOT / 'variant-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')


def run_bridge(base, patch_file, out):
    """Un echec au hasard (2 sur 19 le 25/12, avec la meme entree) est retente une fois."""
    for attempt in range(2):
        run = subprocess.run([str(BRIDGE), str(base), str(patch_file), str(out)], capture_output=True, text=True, errors='replace')
        if run.returncode == 0: break
        print(f'essai {attempt + 1} echoue ({Path(patch_file).name}, code {run.returncode & 0xffffffff:#x}) {run.stderr[-200:]}', flush=True)
    return run


def geometry_stage(level, spec, base):
    """Niveau avec sa geometrie refaite, garde dans geo/ : changer une texture ne refait pas la geometrie (3 min -> 20 s)."""
    if not spec['patches']: return base
    out = HERE / 'geo' / f'{level}.fr3'; mark = out.with_suffix('.stamp'); out.parent.mkdir(exist_ok=True)
    stamp = '|'.join(map(stamp_of, [base, BRIDGE, *spec['patches']]))
    drop_bridge = lambda t: [x for x in t.split('|') if not x.startswith(BRIDGE.name)]   # un moteur recompile ne refait pas tout
    if out.exists() and mark.exists() and drop_bridge(mark.read_text()) == drop_bridge(stamp): return out
    patch = {'description': f'Geometrie : {level}', 'remove': [], 'add': []}
    if spec.get('first'): patch.update(match_position=True, preserve_bvh=True)
    seen = set(); cle = lambda f: tuple(f.get(x) for x in ('tree_type', 'geom', 'tree', 'draw', 'stream_index'))
    # une refonte de forme (« priorite ») l'emporte sur les simples retouches face par face (« uv-patch » : une face retiree = une face remise)
    gagne = {cle(f) for p in spec['patches'] if '-terrasses-' in str(p) for f in json.loads(Path(p).read_text())['remove']}
    for p in spec['patches']:
        part = json.loads(Path(p).read_text())
        if gagne and 'uv-patch' in str(p):
            assert len(part['remove']) == len(part['add']); garde = [i for i, f in enumerate(part['remove']) if cle(f) not in gagne]
            part['remove'] = [part['remove'][i] for i in garde]; part['add'] = [part['add'][i] for i in garde]
        for face in part['remove']:
            k = tuple(face.get(x) for x in ('tree_type', 'geom', 'tree', 'draw', 'stream_index'))
            assert k not in seen, ('remplacements qui se chevauchent', level, p)
            seen.add(k)
        patch['remove'] += part['remove']; patch['add'] += part['add']
        patch.setdefault('add_bin', []).extend(part.get('add_bin', []))
        if part.get('drop'): patch.setdefault('drop', []).extend(part['drop'])
        for t in part.get('new_textures', []):             # textures neuves (ex. folioles des palmiers)
            if all(x['name'] != t['name'] for x in patch.setdefault('new_textures', [])): patch['new_textures'].append(t)
        if part.get('source_fr3'):                          # plantes au vent : l'outil exige l'empreinte du fichier dont vient la geometrie
            assert part['source_fr3']['sha256'] == sha(base), ('le fichier de depart a change', level, p); patch['source_fr3'] = part['source_fr3']
        del part
    file = HERE / 'patches' / f'{level}-geo.json'; file.parent.mkdir(exist_ok=True)
    file.write_text(json.dumps(patch, separators=(',', ':'))); del patch
    run = run_bridge(base, file, out)
    if run.returncode: raise RuntimeError(f'geometrie {level} code {run.returncode & 0xffffffff:#x} {run.stdout[-1500:]} {run.stderr[-1500:]}')
    mark.write_text(stamp); file.unlink(); return out


def build_level(job):
    """Un niveau, dans son propre processus : geometrie puis textures. Rend (niveau, cle, nombre de textures, message)."""
    level, spec, base, key, tex, extra = job
    try:
        base = geometry_stage(level, spec, base)
        patch = {'description': f'Remaster : {level}', 'remove': [], 'add': [], 'textures': tex, 'textures_optional': True}
        # une texture de geometrie (brin d'herbe...) redessinee est remplacee aussi
        own = []
        for p in spec['patches']: own += tail_textures(p)
        patch['textures'] = tex + [t for t in own if all(t['name'] != x['name'] for x in tex)]
        if extra: patch['new_textures'] = [{k: t[k] for k in ('name', 'page', 'width', 'height', 'rgba_file')} for t in extra]
        file = HERE / 'patches' / f'{level}.json'; file.parent.mkdir(exist_ok=True); file.write_text(json.dumps(patch, separators=(',', ':')))
        out = HERE / 'out' / f'{level}.fr3'; out.parent.mkdir(exist_ok=True)
        run = run_bridge(base, file, out); replaced = None
        for line in run.stdout.splitlines():
            if line.startswith('Textures replaced in this level:'): replaced = int(line.split(':')[1])
        wanted = len(patch['textures'])
        if run.returncode or (replaced != wanted and wanted): return level, key, None, f'textures {replaced}/{wanted} code {run.returncode & 0xffffffff:#x} {run.stdout[-1500:]} {run.stderr[-1500:]}'
        return level, key, wanted, ''
    except Exception as e:
        return level, key, None, repr(e)[:3000]


def tail_textures(path):
    """« new_textures » d'un patch de geometrie, sans relire tout le fichier (note a cote, refaite si le patch change)."""
    note = HERE / 'geo' / (Path(path).parent.name + '-' + Path(path).stem + '.textures.json'); note.parent.mkdir(exist_ok=True); stamp = stamp_of(path)
    if note.exists():
        d = json.loads(note.read_text())
        if d['stamp'] == stamp: return d['textures']
    tex = json.loads(Path(path).read_text()).get('new_textures', [])
    note.write_text(json.dumps({'stamp': stamp, 'textures': tex})); return tex


def main(args):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    geo = geometry()
    inventory = json.loads((HERE / 'textures-by-level.json').read_text())
    textures = {}
    # matieres v2 (materials-v2/<famille>/materials.json) : la couleur recreee passe avant les textures Codex ; les
    # cartes de relief / matiere de chaque texture presente et les jeux du monde de la famille sont ajoutes au niveau
    families = [json.loads(p.read_text()) for p in sorted((ROOT / 'materials-v2').glob('*/materials.json'))]
    for path in TEXTURE_SETS:
        if path.exists():
            for t in json.loads(path.read_text())['textures']: textures.setdefault(t['name'], t)
    stamps_path = HERE / 'stamps.json'
    stamps = json.loads(stamps_path.read_text()) if stamps_path.exists() else {}
    force = '--all' in args
    wanted = [a for a in args if not a.startswith('--')]
    levels = sorted(set(inventory) | set(geo))
    report, jobs = [], []
    for level in levels:
        if wanted and level not in wanted: continue
        names = {n for n, w, h in inventory.get(level, [])}
        local = dict(textures)                       # couleurs : celles de la famille v2 du lieu d'abord
        mine = [fam for fam in families if level.startswith(tuple(fam.get('levels', [''])))]
        for fam in mine:
            for t in fam['albedo']: local[t['name']] = t
        tex = [local[n] for n in sorted(names & set(local))]
        spec = geo.get(level, {'patches': []})
        extra = []                                   # cartes v2 a ajouter a ce niveau
        for fam in mine:
            maps = [t for t in fam['maps'] if t['base'] in names]
            if maps or fam.get('always'): extra += maps + fam['world']
        if not tex and not spec['patches'] and level not in geo and not extra: continue
        base = base_of(level, geo)
        own = [t for p in spec['patches'] for t in tail_textures(p)]
        stamp = [stamp_of(base)] + [stamp_of(p) for p in spec['patches']] + \
                [f"{t['name']}:{Path(t['rgba_file']).stat().st_mtime:.0f}" for t in tex + extra + (own if '--own' in args or level in OWN_TEXTURES else [])]
        key = hashlib.sha256('|'.join(stamp).encode()).hexdigest()
        if not force and stamps.get(level) == key and (DATA / f'{level}.fr3').exists():
            continue
        jobs.append((level, spec, base, key, tex, extra))
    # deux niveaux a la fois : un patch de 2 Go demande une vingtaine de Go de memoire
    with ProcessPoolExecutor(2) as pool:
        for done in as_completed([pool.submit(build_level, j) for j in jobs]):
            level, key, count, message = done.result()
            print(f'{level:12s} {"OK, " + str(count) + " textures" if count is not None else "ECHEC " + message}', flush=True)
            if count is None: report.append((level, 'echec')); continue
            rel = rel_of(level)
            shutil.copy2(HERE / 'out' / f'{level}.fr3', ROOT / 'data' / rel)
            subprocess.run([sys.executable, str(ROOT / 'sync_variant.py'), rel], check=True, capture_output=True)
            ensure_variants(level)
            stamps[level] = key
            stamps_path.write_text(json.dumps(stamps, indent=1))
            report.append((level, count))
    print(f'{len(report)} niveau(x) reconstruit(s)')
    return report


if __name__ == '__main__':
    # une seule construction a la fois (deux constructions simultanees ecrasent les empreintes l'une de l'autre)
    import msvcrt
    lock = (HERE / 'build.lock').open('a+b')
    try:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        sys.exit('Une construction est deja en cours.')
    if any(r[1] == 'echec' for r in main(sys.argv[1:])): sys.exit(1)      # un echec ne passe plus pour une reussite
