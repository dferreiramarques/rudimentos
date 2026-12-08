#!/usr/bin/env python3
"""Kits sintetizados de raiz (originais, sem licença de terceiros): analógica, house, chip 8-bit, circuito."""
import numpy as np, os, json, subprocess
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
OUT = '/home/claude/app/kits'

def t(d): return np.arange(int(SR * d)) / SR
def env_exp(d, tau, a=0.001):
    x = t(d); e = np.exp(-x / tau); n = int(SR * a)
    if n: e[:n] *= np.linspace(0, 1, n)
    return e
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'highpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'lowpass', fs=SR, output='sos'), x)
def sweep_sine(d, f0, f1, k, phase=0.0):
    x = t(d); f = f1 + (f0 - f1) * np.exp(-x / k)
    return np.sin(2 * np.pi * np.cumsum(f) / SR + phase)
def sq(f, d, duty=0.5):
    x = t(d); return np.where((x * f) % 1 < duty, 1.0, -1.0)
def metal(d, scale=1.0, rng=None):
    fr = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0]) * scale
    if rng is not None: fr *= 1 + rng.uniform(-0.004, 0.004, 6)
    return sum(sq(f, d) for f in fr) / 6
def sat(x, k): return np.tanh(k * x) / np.tanh(k)
def norm(x): m = np.max(np.abs(x)) or 1; return x / m

# ---------- analógica (bombo longo, caixa com tom, palmas, metais quadrados)
def a_kick(v, rng, d=1.4, tune=1.0):
    x = sweep_sine(d, 160 * tune, 46 * tune, 0.035) * env_exp(d, 0.38 + 0.1 * v)
    click = hp(rng.standard_normal(len(x)), 2000) * env_exp(d, 0.002) * 0.25 * v
    return sat(x + click, 1 + 1.5 * v)
def a_snare(v, rng, d=0.45):
    tone = (np.sin(2*np.pi*185*t(d)) * 0.6 + np.sin(2*np.pi*330*t(d)) * 0.4) * env_exp(d, 0.05)
    nz = bp(rng.standard_normal(len(tone)), 1500, 9000) * env_exp(d, 0.11 + 0.04 * v)
    return tone * 0.7 + nz * (0.6 + 0.6 * v)
def a_clap(v, rng, d=0.5):
    n = rng.standard_normal(int(SR * d)); e = np.zeros_like(n)
    for k, off in enumerate([0, 0.011, 0.022, 0.031]):
        i = int(off * SR); seg = env_exp(d - off, 0.006 if k < 3 else 0.14); e[i:i+len(seg)] += seg[:len(e)-i]
    return bp(n, 800, 3200) * e * (0.6 + 0.5 * v)
def a_hat(v, rng, d=0.18, tau=0.035):
    x = hp(bp(metal(d, 1.0, rng), 6000, 14000), 7000) * env_exp(d, tau)
    return x + hp(rng.standard_normal(len(x)), 9000) * env_exp(d, tau * 0.7) * 0.2 * v
def a_cym(v, rng, d=2.6, tau=0.7, lo=3500):
    x = bp(metal(d, 1.0, rng), lo, 14000) * env_exp(d, tau)
    return x + bp(rng.standard_normal(len(x)), 5000, 15000) * env_exp(d, tau * 0.8) * 0.35
def a_cowbell(v, rng, d=0.5):
    x = (sq(540, d) + sq(800, d)) * 0.5
    return bp(x, 500, 4000) * (env_exp(d, 0.02) * 0.7 + env_exp(d, 0.18) * 0.3)
def a_tom(f, v, rng, d=0.9):
    return sweep_sine(d, f * 1.6, f, 0.04) * env_exp(d, 0.22) + bp(rng.standard_normal(int(SR*d)), 300, 3000) * env_exp(d, 0.008) * 0.1
def a_rim(v, rng, d=0.12):
    x = np.sin(2*np.pi*1650*t(d)) * env_exp(d, 0.012) + np.sin(2*np.pi*520*t(d)) * env_exp(d, 0.01) * 0.6
    return x + hp(rng.standard_normal(len(x)), 3000) * env_exp(d, 0.004) * 0.3

# ---------- house (bombo curto com clique, caixa ruidosa)
def h_kick(v, rng, d=0.5):
    x = sweep_sine(d, 260, 52, 0.022) * env_exp(d, 0.17)
    click = bp(rng.standard_normal(len(x)), 1500, 8000) * env_exp(d, 0.003) * 0.5
    return sat(x * (0.8 + 0.2 * v) + click * v, 2.2)
def h_snare(v, rng, d=0.35):
    tone = sweep_sine(d, 260, 190, 0.02) * env_exp(d, 0.04)
    nz = hp(rng.standard_normal(len(tone)), 2500) * env_exp(d, 0.08 + 0.03 * v)
    return tone * 0.55 + nz * (0.7 + 0.5 * v)
def h_hat(v, rng, d=0.15, tau=0.03):
    x = hp(rng.standard_normal(int(SR * d)), 8000, 4) * env_exp(d, tau)
    return x + hp(metal(d, 1.3, rng), 8000) * env_exp(d, tau) * 0.5

# ---------- chip 8-bit (quadradas e ruído LFSR, quantizado a 4 bits)
def lfsr(n, short=False, rate=1):
    s = 1; out = np.empty(n); tap = 6 if short else 1
    for i in range(n):
        if i % rate == 0:
            b = (s ^ (s >> tap)) & 1; s = (s >> 1) | (b << 14)
        out[i] = 1.0 if s & 1 else -1.0
    return out
def crush(x, bits=4, down=3):
    y = np.repeat(x[::down], down)[:len(x)]; q = 2 ** (bits - 1)
    return np.round(y * q) / q
def c_kick(v, rng, d=0.35):
    x = t(d); f = 40 + 160 * np.exp(-x / 0.03)
    tri = 2 * np.abs(2 * ((np.cumsum(f) / SR) % 1) - 1) - 1
    return crush(tri * env_exp(d, 0.12), 4, 2)
def c_snare(v, rng, d=0.3):
    return crush(lfsr(int(SR*d), False, 3) * env_exp(d, 0.07) * (0.7 + 0.3 * v) + sq(220, d) * env_exp(d, 0.02) * 0.3, 4, 3)
def c_hat(v, rng, d=0.12, tau=0.025, short=True):
    return crush(lfsr(int(SR*d), short, 1) * env_exp(d, tau), 4, 2)
def c_tom(f, v, rng, d=0.4):
    x = t(d); ff = f + f * 1.5 * np.exp(-x / 0.05)
    return crush(np.where((np.cumsum(ff) / SR) % 1 < 0.5, 1.0, -1.0) * env_exp(d, 0.12) * 0.7, 4, 3)
def c_blip(f, v, rng, d=0.25, duty=0.25):
    return crush(sq(f, d, duty) * env_exp(d, 0.06) * 0.7, 4, 2)
def c_crash(v, rng, d=1.6):
    return crush(lfsr(int(SR*d), False, 2) * env_exp(d, 0.45), 4, 2)

# ---------- circuito (abstrato: FM, ring-mod, grãos)
def fm(fc, ratio, idx, d, tau, itau):
    x = t(d); m = np.sin(2*np.pi*fc*ratio*x) * idx * np.exp(-x / itau)
    return np.sin(2*np.pi*fc*x + m) * env_exp(d, tau)
def x_kick(v, rng, d=0.7):
    return sat(sweep_sine(d, 400, 38, 0.012) * env_exp(d, 0.2) + fm(55, 3.5, 4 * v, d, 0.05, 0.02) * 0.4, 2.5)
def x_snare(v, rng, d=0.4):
    n = rng.standard_normal(int(SR * d)); grains = np.zeros_like(n)
    for k in range(6):
        i = int(rng.uniform(0, 0.12) * SR); L = int(SR * 0.012); grains[i:i+L] += np.hanning(L)[:len(grains)-i]
    return bp(n, 1200, 7000) * (grains * 0.8 + env_exp(d, 0.05)) * (0.7 + 0.3 * v)
def x_rim(v, rng, d=0.2): return fm(1230, 1.41, 6, d, 0.03, 0.01)
def x_hat(v, rng, d=0.12, tau=0.02):
    x = t(d); rm = np.sin(2*np.pi*3170*x) * np.sin(2*np.pi*4580*x)
    return hp(rm + rng.standard_normal(len(x)) * 0.3, 5000) * env_exp(d, tau)
def x_hho(v, rng, d=0.8):
    x = t(d); f = 2400 + 1800 * np.sin(2*np.pi*7*x)
    return hp(np.sin(2*np.pi*np.cumsum(f)/SR) * np.sign(np.sin(2*np.pi*31*x)) + rng.standard_normal(len(x)) * 0.4, 3000) * env_exp(d, 0.25)
def x_pedal(v, rng, d=0.1):
    return bp(rng.standard_normal(int(SR*d)), 2000, 6000) * env_exp(d, 0.01)
def x_ride(v, rng, d=2.2): return fm(523, 2.76, 5, d, 0.6, 0.15) * 0.6 + fm(1046, 1.41, 2, d, 0.35, 0.1) * 0.3
def x_bell(v, rng, d=1.6): return fm(1318, 3.5, 3, d, 0.4, 0.05)
def x_crash(v, rng, d=2.8):
    n = rng.standard_normal(int(SR*d)); x = t(d)
    rev = np.linspace(0, 1, len(n)) ** 3  # inchaço invertido + cauda
    return bp(n, 1500, 12000) * (env_exp(d, 0.5) * 0.6 + rev * np.exp(-((x - d*0.85) / 0.15) ** 2) * 0.0) * 1.0 + fm(197, 7.1, 9, d, 0.9, 0.4) * 0.25
def x_tom(f, v, rng, d=0.7): return fm(f, 1.5, 3 * v + 1, d, 0.16, 0.05) + sweep_sine(d, f * 2, f, 0.03) * env_exp(d, 0.12) * 0.5

def vary(fn):
    """2 camadas de velocidade x 2 round-robins"""
    return [[fn(v, np.random.default_rng(int(v * 100) * 7 + r)) for r in range(2)] for v in (0.55, 1.0)]

KITS = {
 'analogica': {'name': 'Eletrónica · analógica', 'desc': 'Caixa de ritmos analógica sintetizada aqui: bombo comprido, palmas, metais quadrados, cowbell.',
   'labels': {'snare': 'Caixa', 'rim': 'Palmas', 'bell': 'Cowbell'},
   'gen': {'kick': vary(a_kick), 'snare': vary(a_snare), 'rim': vary(a_clap), 'hhc': vary(a_hat),
     'hho': vary(lambda v, r: a_hat(v, r, 0.9, 0.22)), 'hhp': vary(lambda v, r: a_hat(v, r, 0.1, 0.015) * 0.6),
     'ride': vary(lambda v, r: a_cym(v, r, 2.2, 0.55, 5000)), 'bell': vary(a_cowbell), 'crash': vary(a_cym),
     'tomh': vary(lambda v, r: a_tom(190, v, r)), 'toml': vary(lambda v, r: a_tom(135, v, r)), 'tomf': vary(lambda v, r: a_tom(95, v, r, 1.1))}},
 'house': {'name': 'Eletrónica · house', 'desc': 'Bombo curto e seco com clique, caixa ruidosa, hi-hats de ruído. Sintetizada aqui.',
   'labels': {'rim': 'Palmas'},
   'gen': {'kick': vary(h_kick), 'snare': vary(h_snare), 'rim': vary(a_clap), 'hhc': vary(h_hat),
     'hho': vary(lambda v, r: h_hat(v, r, 0.7, 0.16)), 'hhp': vary(lambda v, r: h_hat(v, r, 0.08, 0.012) * 0.6),
     'ride': vary(lambda v, r: a_cym(v, r, 2.0, 0.45, 6000)), 'bell': vary(a_cowbell), 'crash': vary(lambda v, r: a_cym(v, r, 2.6, 0.8, 3000)),
     'tomh': vary(lambda v, r: a_tom(220, v, r, 0.6)), 'toml': vary(lambda v, r: a_tom(160, v, r, 0.7)), 'tomf': vary(lambda v, r: a_tom(110, v, r, 0.8))}},
 'chip': {'name': 'Eletrónica · chip 8-bit', 'desc': 'Bateria de consola antiga: triângulo, ondas quadradas e ruído de registo, a 4 bits.',
   'labels': {'ride': 'Blip agudo', 'bell': 'Blip', 'tomh': 'Tom quadrado 1', 'toml': 'Tom quadrado 2', 'tomf': 'Tom quadrado 3'},
   'gen': {'kick': vary(c_kick), 'snare': vary(c_snare), 'rim': vary(lambda v, r: c_blip(880, v, r, 0.06, 0.125)), 'hhc': vary(c_hat),
     'hho': vary(lambda v, r: c_hat(v, r, 0.5, 0.14, False)), 'hhp': vary(lambda v, r: c_hat(v, r, 0.05, 0.01) * 0.6),
     'ride': vary(lambda v, r: c_blip(1568, v, r, 0.2)), 'bell': vary(lambda v, r: c_blip(1046, v, r, 0.3, 0.5)), 'crash': vary(c_crash),
     'tomh': vary(lambda v, r: c_tom(330, v, r)), 'toml': vary(lambda v, r: c_tom(220, v, r)), 'tomf': vary(lambda v, r: c_tom(147, v, r, 0.5))}},
 'circuito': {'name': 'Abstrato · circuito', 'desc': 'Sons de circuito: FM metálica, modulação em anel, grãos de ruído. Nada aqui soa a bateria, de propósito.',
   'labels': {'kick': 'Queda FM', 'snare': 'Grãos', 'rim': 'Gota FM', 'hhc': 'Anel', 'hho': 'Sirene', 'hhp': 'Faísca', 'ride': 'Sino FM',
              'bell': 'Sino agudo', 'crash': 'Nuvem', 'tomh': 'FM 1', 'toml': 'FM 2', 'tomf': 'FM 3'},
   'gen': {'kick': vary(x_kick), 'snare': vary(x_snare), 'rim': vary(x_rim), 'hhc': vary(x_hat), 'hho': vary(x_hho), 'hhp': vary(x_pedal),
     'ride': vary(x_ride), 'bell': vary(x_bell), 'crash': vary(x_crash),
     'tomh': vary(lambda v, r: x_tom(330, v, r)), 'toml': vary(lambda v, r: x_tom(220, v, r)), 'tomf': vary(lambda v, r: x_tom(147, v, r))}},
}

manifest_path = f'{OUT}/kits.json'
manifest = json.load(open(manifest_path))
manifest = [m for m in manifest if m['id'] not in KITS]
for kid, k in KITS.items():
    d = f'{OUT}/{kid}'; os.makedirs(d, exist_ok=True); kmap = {}
    for lane, layers in k['gen'].items():
        kmap[lane] = []
        for li, rr in enumerate(layers):
            names = []
            for ri, x in enumerate(rr):
                x = norm(np.nan_to_num(x)) * 0.89
                fade = int(SR * 0.01); x[-fade:] *= np.linspace(1, 0, fade)
                wav = f'/tmp/{kid}_{lane}.wav'; wavfile.write(wav, SR, (x * 32767).astype(np.int16))
                fn = f'{lane}_{li}_{ri}.mp3'
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ar', '32000', '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '96k', f'{d}/{fn}'], check=True)
                names.append(fn)
            kmap[lane].append(names)
    manifest.append({'id': kid, 'name': k['name'], 'desc': k['desc'], 'credit': 'Sintetizado nesta app · livre de direitos', 'url': '',
                     'tune': {}, 'map': kmap, 'cym': 'machine', 'labels': k['labels']})
    print(kid, sum(os.path.getsize(f'{d}/{f}') for f in os.listdir(d)) // 1024, 'KB')
json.dump(manifest, open(manifest_path, 'w'), ensure_ascii=False, indent=1)
print([m['id'] for m in manifest])
