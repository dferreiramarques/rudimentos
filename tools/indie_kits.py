#!/usr/bin/env python3
"""Kits indie: reprocessa amostras CC0 que já estão nos kits (Virtuosity, Big Rusty) com cadeias do ffmpeg.

Cada kit novo diz, por peça, de que kit vem a amostra e que cadeia de filtros leva
(abafar com toalha, gate, slapback de garagem, reverb com gate, cassete...).
As camadas de velocidade e os round-robins mantêm-se; o ganho é normalizado por peça
(o mesmo fator para todas as camadas, para não achatar a dinâmica).

Correr a partir da raiz do repositório:  python3 tools/indie_kits.py
Precisa de ffmpeg (com libmp3lame) e numpy.
"""
import base64, json, os, subprocess, tempfile, concurrent.futures as cf
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KITS = os.path.join(ROOT, 'kits')
SR = 32000
CREDIT = 'Virtuosity Drums + Big Rusty (Karoryfer), reprocessados aqui · CC0'
URL = 'https://github.com/sfzinstruments/virtuosity_drums'

CYMS = ('ride', 'bell', 'crash', 'hho')
ALL = ('kick', 'snare', 'snare_z', 'snare_f', 'rim', 'hhc', 'hho', 'hhp', 'ride', 'bell', 'crash', 'tomh', 'toml', 'tomf')


def cut(st, d, total=None):
    """Abafa: corta a cauda com um fade a partir de st durante d."""
    return f'afade=t=out:st={st}:d={d},atrim=0:{total or st + d + 0.01}'


def gated(st, d, taps='11|17|23|31|41|53|67', decays='0.6|0.55|0.5|0.45|0.4|0.35|0.3'):
    """Reverb com gate à anos 80: eco denso que pára de repente."""
    return f'apad=pad_dur=0.8,aecho=0.8:0.85:{taps}:{decays},' + cut(st, d)


def wash(pad, st, d):
    """Cauda enorme (shoegaze): ecos longos e espaçados que se misturam."""
    return (f'apad=pad_dur={pad},aecho=0.8:0.75:73|131|197|263|353|449:0.55|0.5|0.45|0.4|0.33|0.27,'
            'aphaser=in_gain=0.8:out_gain=0.9:delay=3:decay=0.5:speed=0.25,' + cut(st, d))


GARAGE = 'acompressor=threshold=0.06:ratio=8:attack=2:release=120:makeup=4,volume=4dB,asoftclip=type=atan,'
SLAP = 'apad=pad_dur=0.25,aecho=0.8:0.55:19|33:0.32|0.2,'
TAPE = 'acrusher=bits=11:mode=log:aa=1:samples=1,vibrato=f=0.8:d=0.04,'

# kit -> {peça: (kit de origem, cadeia)}
SPEC = {
    'motorik': {
        'name': 'Indie · motorik (krautrock)',
        'desc': 'Seco e apertado como numa gravação de 1972: caixa com toalha por cima, hi-hat curto, timbalões mortos e bombo sem cauda. Feito para colcheias direitas durante dez minutos.',
        'lanes': {
            'kick': ('rusty', 'highpass=f=35,equalizer=f=60:t=q:w=1:g=3,equalizer=f=380:t=q:w=1.4:g=-6,lowpass=f=5000,' + cut(0.12, 0.2)),
            'snare': ('clube', 'highpass=f=90,equalizer=f=210:t=q:w=1:g=3,lowpass=f=5200,' + cut(0.07, 0.15)),
            'snare_f': ('clube', 'highpass=f=90,equalizer=f=210:t=q:w=1:g=3,lowpass=f=5200,' + cut(0.09, 0.15)),
            'rim': ('clube', 'lowpass=f=6000,' + cut(0.05, 0.1)),
            'hhc': ('clube', 'highpass=f=500,lowpass=f=10000,' + cut(0.03, 0.07)),
            'hho': ('clube', 'highpass=f=400,lowpass=f=10000,' + cut(0.15, 0.35)),
            'hhp': ('clube', 'highpass=f=400,' + cut(0.03, 0.08)),
            'ride': ('clube', 'lowpass=f=8000,' + cut(0.4, 1.0)),
            'bell': ('clube', 'lowpass=f=9000,' + cut(0.4, 0.9)),
            'crash': ('clube', 'lowpass=f=8000,' + cut(0.5, 1.2)),
            'tomh': ('rusty', 'lowpass=f=4000,equalizer=f=2500:t=q:w=1:g=-4,' + cut(0.15, 0.3)),
            'toml': ('rusty', 'lowpass=f=3800,equalizer=f=2500:t=q:w=1:g=-4,' + cut(0.18, 0.3)),
            'tomf': ('rusty', 'lowpass=f=3500,equalizer=f=2500:t=q:w=1:g=-4,' + cut(0.2, 0.35)),
        }},
    'garagem': {
        'name': 'Indie · garagem',
        'desc': 'Kit grande numa garagem de betão, com o microfone a saturar: pratos lavados, caixa com muito bordão e o eco curto das paredes.',
        'lanes': {l: ('rusty', ('highpass=f=60,equalizer=f=3500:t=q:w=1:g=4,' if l == 'kick' else
                                'highpass=f=250,lowpass=f=7500,' if l in CYMS + ('hhc', 'hhp') else
                                'highpass=f=80,lowpass=f=8500,') + GARAGE + SLAP + 'alimiter=limit=0.9')
                  for l in ALL},
    },
    'pospunk': {
        'name': 'Indie · pós-punk',
        'desc': 'Frio e enorme: caixa e timbalões com reverb que corta de repente (gate), hi-hat fino e brilhante, bombo curto com clique.',
        'lanes': {
            'kick': ('rusty', 'highpass=f=40,equalizer=f=4000:t=q:w=1:g=5,equalizer=f=400:t=q:w=1:g=-6,' + cut(0.15, 0.15)),
            'snare': ('clube', 'highpass=f=150,highshelf=f=4000:g=4,' + gated(0.28, 0.06)),
            'snare_f': ('clube', 'highpass=f=150,highshelf=f=4000:g=4,' + gated(0.3, 0.06)),
            'snare_z': ('clube', 'highpass=f=150,highshelf=f=4000:g=3,' + gated(0.4, 0.08)),
            'rim': ('clube', 'highpass=f=300,' + gated(0.18, 0.05)),
            'hhc': ('clube', 'highpass=f=700,highshelf=f=6000:g=3'),
            'hho': ('clube', 'highpass=f=600,highshelf=f=6000:g=3'),
            'hhp': ('clube', 'highpass=f=600'),
            'ride': ('clube', 'highpass=f=400,highshelf=f=7000:g=2'),
            'bell': ('clube', 'highpass=f=400,highshelf=f=7000:g=2'),
            'crash': ('clube', 'highpass=f=400,highshelf=f=7000:g=2'),
            'tomh': ('rusty', 'lowpass=f=6000,' + gated(0.33, 0.07)),
            'toml': ('rusty', 'lowpass=f=6000,' + gated(0.36, 0.07)),
            'tomf': ('rusty', 'lowpass=f=6000,' + gated(0.4, 0.08)),
        }},
    'shoegaze': {
        'name': 'Indie · shoegaze',
        'desc': 'Pratos que nunca acabam, caixa enterrada num mar de ecos e bombo macio. Para tocar debaixo de uma parede de guitarras.',
        'lanes': {l: ('rusty', ('lowpass=f=2500,' + cut(0.3, 0.3)) if l == 'kick' else
                                ('lowpass=f=9000,' + wash(3.0, 2.2, 1.6)) if l in CYMS else
                                ('lowpass=f=7000,apad=pad_dur=0.6,aecho=0.8:0.5:83|137:0.3|0.2,' + cut(0.25, 0.3)) if l in ('hhc', 'hhp') else
                                ('lowpass=f=3500,' + wash(1.6, 0.9, 0.8)))
                  for l in ALL},
    },
    'quarto': {
        'name': 'Indie · quarto (escovas em cassete)',
        'desc': 'Escovas gravadas num gravador de 4 pistas no quarto: abafado, com "wow" da fita e grão. O buzz roll vira varrimento de escova.',
        'lanes': {l: ('escovas', 'highpass=f=110,lowpass=f=3800,' + TAPE +
                      'acompressor=threshold=0.1:ratio=4:attack=5:release=150:makeup=2')
                  for l in ALL},
    },
}
SPEC['motorik']['tune'] = {}
SPEC['pospunk']['tune'] = {}


def run(src_b64, chain, tmp):
    i = os.path.join(tmp, 'i.mp3'); o = os.path.join(tmp, 'o.f32')
    with open(i, 'wb') as f: f.write(base64.b64decode(src_b64))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', i, '-af', chain, '-ac', '1', '-ar', str(SR), '-f', 'f32le', o], check=True)
    return np.fromfile(o, dtype=np.float32)


def encode(x, tmp):
    w = os.path.join(tmp, 'w.f32'); o = os.path.join(tmp, 'w.mp3')
    x.astype(np.float32).tofile(w)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', w,
                    '-c:a', 'libmp3lame', '-b:a', '96k', o], check=True)
    return base64.b64encode(open(o, 'rb').read()).decode()


def build_lane(kid, lane, src, chain, kits, packs):
    sk = kits[src]
    if lane not in sk['map']: return lane, None, {}
    layers = sk['map'][lane]
    with tempfile.TemporaryDirectory() as tmp:
        proc = [[run(packs[src][f], chain, tmp) for f in rr] for rr in layers]
        peak = max(float(np.max(np.abs(x))) for rr in proc for x in rr) or 1.0
        g = 10 ** (-1 / 20) / peak
        files, out = {}, []
        for li, rr in enumerate(proc):
            names = []
            for ri, x in enumerate(rr):
                n = f'{lane}_{li}_{ri}.mp3'
                # fade de 5 ms no fim para não estalar onde a cauda foi cortada
                k = min(len(x), int(SR * 0.005)); x = x * g; x[len(x) - k:] *= np.linspace(1, 0, k)
                files[n] = encode(x, tmp); names.append(n)
            out.append(names)
    return lane, out, files


def main():
    kits = {k['id']: k for k in json.load(open(os.path.join(KITS, 'kits.json')))}
    packs = {s: json.load(open(os.path.join(KITS, s + '.json'))) for s in ('clube', 'rusty', 'escovas')}
    order = [k for k in kits if k not in SPEC]
    for kid, spec in SPEC.items():
        jobs = []
        with cf.ThreadPoolExecutor(os.cpu_count() or 4) as ex:
            for lane, (src, chain) in spec['lanes'].items():
                jobs.append(ex.submit(build_lane, kid, lane, src, chain, kits, packs))
            res = [j.result() for j in jobs]
        m, pack = {}, {}
        for lane, layers, files in res:
            if layers: m[lane] = layers; pack.update(files)
        json.dump(pack, open(os.path.join(KITS, kid + '.json'), 'w'), separators=(',', ':'))
        kits[kid] = {'id': kid, 'name': spec['name'], 'desc': spec['desc'], 'credit': CREDIT, 'url': URL,
                     'tune': spec.get('tune', {}), 'map': m}
        print(kid, len(pack), 'amostras', round(os.path.getsize(os.path.join(KITS, kid + '.json')) / 1e6, 2), 'MB')
    json.dump([kits[k] for k in order + list(SPEC)], open(os.path.join(KITS, 'kits.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
