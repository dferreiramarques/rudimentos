#!/usr/bin/env python3
"""Constrói os kits: descarrega amostras (CC0 / CC-BY-SA), mistura microfones, apara, normaliza e codifica mp3 mono."""
import subprocess, json, os, sys, concurrent.futures as cf, urllib.parse, hashlib

ROOT = '/home/claude'
OUT = '/home/claude/app/kits'
CACHE = '/home/claude/cache'
os.makedirs(CACHE, exist_ok=True)

def ls(repo):
    return set(subprocess.check_output(['git', '-C', f'{ROOT}/{repo}', 'ls-tree', '-r', '--name-only', 'HEAD'], text=True).split('\n'))
TREES = {'frank': ls('karoryfer.frankensnare'), 'vcsl': ls('vcsl'), 'virtuosity_drums': ls('virtuosity_drums'), 'karoryfer.big-rusty-drums': ls('karoryfer.big-rusty-drums'), 'sampled': ls('sampled')}
RAW = {'frank': 'sfzinstruments/karoryfer.frankensnare/main', 'vcsl': 'sgossner/VCSL/master', 'virtuosity_drums': 'sfzinstruments/virtuosity_drums/master',
       'karoryfer.big-rusty-drums': 'sfzinstruments/karoryfer.big-rusty-drums/main',
       'sampled': 'oramics/sampled/master'}

def chk(repo, path):
    if path not in TREES[repo]:
        raise SystemExit(f'falta: {repo}/{path}')
    return (repo, path)

# ---- construtores de amostras: cada amostra = lista de (repo,path,peso)
VMIX = {'kick': [('kickmic', 1.0), ('oh', 0.6), ('room', 0.45)],
        'snare': [('snaremic', 1.0), ('oh', 0.6), ('room', 0.45)],
        'other': [('oh', 1.0), ('room', 0.5)]}
def V(inst, art, vls, rrs=(1, 2), mix='other', mics=None):
    mics = mics or VMIX[mix]
    layers = []
    for v in vls:
        rr = []
        vs = v if isinstance(v, (list, tuple)) else [v]
        for vv in vs:
            for r in (rrs or [None]):
                smp = []
                for mic, w in mics:
                    p = f'Samples/{mic}/{inst}/{mic}_{art}_vl{vv}' + (f'_rr{r}' if r else '') + '.flac'
                    smp.append((*chk('virtuosity_drums', p), w))
                rr.append(smp)
        layers.append(rr)
    return layers

def R(inst, art, prefix, vls, mics=(('cl', 1.0), ('oh', 0.65)), rrs=(1, 2), key='vl', ext='flac'):
    layers = []
    for v in vls:
        rr = []
        for r in rrs:
            rr.append([(*chk('karoryfer.big-rusty-drums', f'Samples/{inst}/{art}/{m}/{prefix}_{key}{v}_rr{r}.{ext}'), w) for m, w in mics])
        layers.append(rr)
    return layers

def A(name, vls):
    return [[[(*chk('sampled', f'DRUMS/avl-drumkits-1.1/{name}-{v}.wav'), 1.0)]] for v in vls]


def S(folder, layers):
    """VCSL: layers = [[ficheiro, ...], ...] (cada ficheiro = um round-robin)"""
    return [[[(*chk('vcsl', f'{folder}/{f}'), 1.0)] for f in layer] for layer in layers]
M='Membranophones/Struck Membranophones'; I='Idiophones/Struck Idiophones'

def VC(files):  # VCSL já processado localmente
    return [[[('local', f, 1.0)] for f in layer] for layer in files]

RK = (('kick', 1.0), ('oh', 0.6))
RS = (('top', 1.0), ('btm', 0.35), ('oh', 0.6))
KITS = [
 {'id': 'clube', 'name': 'Clube de jazz', 'desc': 'Kit da casa da Virtuosity (Boston), tocado com baquetas por Austin McMahon. Close + overheads + sala.',
  'credit': 'Virtuosity Drums · CC0', 'url': 'https://github.com/sfzinstruments/virtuosity_drums', 'tune': {'tomf': -4},
  'map': {
   'kick': V('kick', 'kick_snon', [2, 3, 4], mix='kick'),
   'snare': V('snare', 'snare_center', [[9, 11], [20, 22], [30, 32], [35, 36]], rrs=None, mix='snare'),
   'snare_z': V('snare', 'snare_buzz', [[4], [8], [12]], rrs=None, mix='snare'),
   'snare_f': V('snare', 'snare_flam', [[6], [12]], rrs=None, mix='snare'),
   'rim': V('snare', 'snare_crossstick', [[6, 7], [14, 15]], rrs=None, mix='snare'),
   'hhc': V('hh', 'hh_closed', [2, 3, 4]), 'hho': V('hh', 'hh_open', [2, 4]), 'hhp': V('hh', 'hh_pedal', [2, 3]),
   'ride': V('ride', 'ride_ride', [1, 2, 3]), 'bell': V('ride', 'ride_bell', [2, 3]), 'crash': V('crash', 'crash_crash', [2, 3]),
   'tomh': V('htom', 'htom_center', [[5, 6], [10, 11], [15, 16]], rrs=None), 'toml': V('ltom', 'ltom_center', [[5, 6], [10, 11], [15, 16]], rrs=None), 'tomf': V('ltom', 'ltom_center', [[4, 7], [9, 12], [13, 14]], rrs=None)}},
 {'id': 'clube-lofi', 'name': 'Clube de jazz · micro lo-fi', 'desc': 'O mesmo kit captado pelo microfone lo-fi: fino, comprimido, com cor de cassete.',
  'credit': 'Virtuosity Drums · CC0', 'url': 'https://github.com/sfzinstruments/virtuosity_drums', 'tune': {'tomf': -4},
  'map': {}},
 {'id': 'rusty', 'name': 'Big Rusty · baquetas', 'desc': 'Kit enorme dos anos 80, da Polónia: bombo de 24", timbalões de 14/18/22". Som de sala grande.',
  'credit': 'Big Rusty Drums, Karoryfer Samples · CC0', 'url': 'https://github.com/sfzinstruments/karoryfer.big-rusty-drums', 'tune': {},
  'map': {
   'kick': R('kick_24', 'kick', 'k', [5, 9, 12, 14], mics=RK),
   'snare': R('snare_14', 'center', 'sn_center', [3, 6, 8, 10], mics=RS),
   'rim': R('snare_14', 'sidestick', 'sn_ss', [2, 4], mics=RS),
   'hhc': R('hihat_14', 'tc', 'ht_tc', [3, 6, 8]), 'hho': R('hihat_14', 'open', 'ht_open', [3, 6]), 'hhp': R('hihat_14', 'chik', 'ht_chik', [3, 5]),
   'ride': R('ride_22', 'rd', 'rd', [3, 6, 9]), 'bell': R('ride_22', 'bl', 'rd_bl', [2, 4]), 'crash': R('crash_17', 'cr', 'cr', [3, 5]),
   'tomh': R('tom_14', 'center', 't14', [2, 4, 6]), 'toml': R('tom_18', 'center', 't18', [3, 6, 8]), 'tomf': R('tom_22', 'center', 't22', [3, 5, 7])}},
 {'id': 'escovas', 'name': 'Big Rusty · escovas', 'desc': 'O mesmo kit tocado com escovas. O buzz roll vira varrimento circular de escova na caixa.',
  'credit': 'Big Rusty Drums, Karoryfer Samples · CC0', 'url': 'https://github.com/sfzinstruments/karoryfer.big-rusty-drums', 'tune': {},
  'map': {
   'kick': R('kick_24', 'kick', 'k', [3, 6, 9, 11], mics=RK),
   'snare': R('snare_14', 'brush', 'sn_b', [2, 4, 6, 8], mics=RS),
   'snare_z': R('snare_14', 'bstir', 'sn_stir', [1, 2, 3, 4], mics=RS, key='dl', ext='wav'),
   'rim': R('snare_14', 'sidestick', 'sn_ss', [1, 3], mics=RS),
   'hhc': R('hihat_14', 'tc_brush', 'ht_tc_b', [2, 4, 5]), 'hho': R('hihat_14', 'open_brush', 'ht_open_b', [2, 4]), 'hhp': R('hihat_14', 'chik', 'ht_chik', [2, 4]),
   'ride': R('ride_22', 'brush', 'rd_b', [2, 3, 4]), 'bell': R('ride_22', 'bl', 'rd_bl', [1, 3]), 'crash': R('crash_17', 'brush', 'cr_b', [2, 4]),
   'tomh': R('tom_14', 'brush', 't14_b', [2, 4, 5]), 'toml': R('tom_18', 'brush', 't18_b', [2, 4, 5]), 'tomf': R('tom_22', 'brush', 't22_b', [2, 4, 5])}},
 {'id': 'pearl', 'name': 'Black Pearl · rock', 'desc': 'Pearl de 5 peças com pratos Sabian. Seco e direto, bom para rock e pop.',
  'credit': 'AVL Drumkits, Glen MacArthur · CC-BY-SA 4.0', 'url': 'https://github.com/oramics/sampled/tree/master/DRUMS/avl-drumkits-1.1', 'tune': {},
  'map': {
   'kick': A('36-Pearl22Kick', [2, 3, 4, 5]), 'snare': A('38-PearlSnare2', [2, 3, 4, 5]), 'rim': A('37-Sidestick2', [3, 5]),
   'hhc': A('42-SabianRockHatClosed', [2, 3, 4, 5]), 'hho': A('46-SabianRockHatSemiOpen', [3, 5]), 'hhp': A('44-SabianRockHatPedal', [3, 5]),
   'ride': A('51-SabianAAX20Ride', [2, 4, 5]), 'bell': A('53-SabianAAX20RideBell', [3, 5]), 'crash': A('49-SabianAA16Crash', [3, 5]),
   'tomh': A('45-Pearl12Tom', [2, 4, 5]), 'toml': A('47-Pearl13Tom2', [2, 4, 5]), 'tomf': A('41-Pearl16FloorTom', [2, 4, 5])}},
 {'id': 'zeppelin', 'name': 'Red Zeppelin · rock pesado', 'desc': 'Ludwig com bombo de 26" e caixa Porkpie, pratos Zildjian. Grande e grave.',
  'credit': 'AVL Drumkits, Glen MacArthur · CC-BY-SA 4.0', 'url': 'https://github.com/oramics/sampled/tree/master/DRUMS/avl-drumkits-1.1', 'tune': {},
  'map': {
   'kick': A('36-Ludwig26Kick', [2, 3, 4, 5]), 'snare': A('38-PorkpieSnare', [2, 3, 4, 5]), 'rim': A('37-Sidestick2', [3, 5]),
   'hhc': A('42-SabianRockHatClosed', [2, 3, 4, 5]), 'hho': A('46-SabianRockHatSemiOpen', [3, 5]), 'hhp': A('44-SabianRockHatPedal', [3, 5]),
   'ride': A('51-ZildjianA24Ride', [2, 4, 5]), 'bell': A('53-ZildjianA24RideBell', [3, 5]), 'crash': A('49-ZildjianA20Crash', [3, 5]),
   'tomh': A('45-Ludwig14Tom', [2, 4, 5]), 'toml': A('43-Ludwig18FloorTom', [2, 4, 5]), 'tomf': A('41-Ludwig16FloorTom', [2, 4, 5])}},
 {'id': 'orquestral', 'name': 'Orquestral', 'desc': 'Percussão de orquestra: bombo de concerto, caixa moderna, pratos suspensos. Pede o corpo sintético do bombo.',
  'credit': 'VCSL, Versilian Studios · CC0', 'url': 'https://github.com/sgossner/VCSL', 'tune': {'tomf': -4},
  'map': {
   'kick': VC([['kick_1'], ['kick_2']]), 'snare': VC([['snare_1'], ['snare_2'], ['snare_3', 'snare_4']]), 'rim': VC([['rim_1']]),
   'hhc': VC([['hhc_2'], ['hhc_3', 'hhc_4']]), 'hho': VC([['hho_1']]), 'hhp': VC([['hhp_1']]), 'ride': VC([['ride_1']]), 'bell': VC([['bell_1']]),
   'crash': VC([['crash_1']]), 'tomh': VC([['tomh_1'], ['tomh_2']]), 'toml': VC([['toml_1'], ['toml_2']]), 'tomf': VC([['toml_1'], ['toml_2']])}},
]
# lo-fi: mesmo mapa da Virtuosity com o micro lofi
lofi = {('lofi', 1.0)}
def V_lofi(inst, art, vls, rrs=(1, 2), mix=None):
    return V(inst, art, vls, rrs=rrs, mics=[('lofi', 1.0)])
K2 = KITS[1]['map']
K2.update({
   'kick': V_lofi('kick', 'kick_snon', [2, 3, 4]),
   'snare': V_lofi('snare', 'snare_center', [[9, 11], [20, 22], [30, 32], [35, 36]], rrs=None),
   'snare_z': V_lofi('snare', 'snare_buzz', [[4], [8], [12]], rrs=None),
   'snare_f': V_lofi('snare', 'snare_flam', [[6], [12]], rrs=None),
   'rim': V_lofi('snare', 'snare_crossstick', [[6, 7], [14, 15]], rrs=None),
   'hhc': V_lofi('hh', 'hh_closed', [2, 3, 4]), 'hho': V_lofi('hh', 'hh_open', [2, 4]), 'hhp': V_lofi('hh', 'hh_pedal', [2, 3]),
   'ride': V_lofi('ride', 'ride_ride', [1, 2, 3]), 'bell': V_lofi('ride', 'ride_bell', [2, 3]), 'crash': V_lofi('crash', 'crash_crash', [2, 3]),
   'tomh': V_lofi('htom', 'htom_center', [[5, 6], [10, 11], [15, 16]], rrs=None), 'toml': V_lofi('ltom', 'ltom_center', [[5, 6], [10, 11], [15, 16]], rrs=None), 'tomf': V_lofi('ltom', 'ltom_center', [[4, 7], [9, 12], [13, 14]], rrs=None)})


PERC = [
 {'id': 'maos', 'name': 'Percussão · cajón e congas', 'desc': 'Cajón no lugar do bombo e da caixa, congas nos timbalões, shaker, pandeireta e cowbell.',
  'credit': 'VCSL, Versilian Studios · CC0', 'url': 'https://github.com/sgossner/VCSL', 'tune': {}, 'cym': 'none',
  'labels': {'kick': 'Cajón grave', 'snare': 'Cajón slap', 'rim': 'Cajón médio', 'hhc': 'Shaker', 'hho': 'Pandeireta', 'hhp': 'Cabasa',
             'ride': 'Cowbell', 'bell': 'Agogô', 'crash': 'Guizos', 'tomh': 'Quinto', 'toml': 'Conga', 'tomf': 'Tumba'},
  'map': {
   'kick': S(f'{I}/Cajon', [['Cajon_hit1_mp_rr1.wav', 'Cajon_hit1_mp_rr2.wav'], ['Cajon_hit1_f_rr1.wav', 'Cajon_hit1_f_rr2.wav'], ['Cajon_hit1_fff_rr1.wav', 'Cajon_hit1_fff_rr2.wav']]),
   'snare': S(f'{I}/Cajon', [['Cajon_hit3_p_rr1.wav', 'Cajon_hit3_p_rr2.wav'], ['Cajon_hit3_mp_rr1.wav', 'Cajon_hit3_mp_rr2.wav'], ['Cajon_hit3_f_rr1.wav', 'Cajon_hit3_f_rr2.wav']]),
   'rim': S(f'{I}/Cajon', [['Cajon_hit2_pp_rr1.wav', 'Cajon_hit2_pp_rr2.wav'], ['Cajon_hit2_mp_rr1.wav', 'Cajon_hit2_mp_rr2.wav'], ['Cajon_hit2_f_rr1.wav', 'Cajon_hit2_f_rr2.wav']]),
   'hhc': S(f'{I}/Shaker, Small', [['Mid_ShakerDouble_Up_rr1.wav', 'Mid_ShakerDouble_Up_rr2.wav'], ['Mid_ShakerDouble_Down_rr1.wav', 'Mid_ShakerDouble_Down_rr2.wav']]),
   'hho': S(f'{I}/Tambourine 1', [['Tamb1_Hit_v1_rr1_Mid.wav'], ['Tamb1_Hit_v2_rr1_Mid.wav']]),
   'hhp': S(f'{I}/Cabasa', [['Cabasa1_Hit_rr1_Mid.wav', 'Cabasa1_Hit_rr2_Mid.wav']]),
   'ride': S(f'{I}/Cowbells', [['Cowbell1_Normal_v2_rr1_Mid.wav'], ['Cowbell1_Normal_v3_rr1_Mid.wav']]),
   'bell': S(f'{I}/Agogo Bells', [['Agogo_High_v1_rr1_Mid.wav'], ['Agogo_High_v2_rr1_Mid.wav'], ['Agogo_High_v3_rr1_Mid.wav']]),
   'crash': S(f'{I}/Sleigh Bells', [['Sleighbells_Hit_rr1_Mid.wav', 'Sleighbells_Hit_rr2_Mid.wav']]),
   'tomh': S(f'{M}/Conga', [['Quinto_HitN_v1_rr1_Sum.wav', 'Quinto_HitN_v1_rr2_Sum.wav'], ['Quinto_HitN_v2_rr1_Sum.wav', 'Quinto_HitN_v2_rr2_Sum.wav'], ['Quinto_HitN_v3_rr1_Sum.wav', 'Quinto_HitN_v3_rr2_Sum.wav']]),
   'toml': S(f'{M}/Conga', [['Conga_HitN_v1_rr1_Sum.wav', 'Conga_HitN_v1_rr2_Sum.wav'], ['Conga_HitN_v2_rr1_Sum.wav', 'Conga_HitN_v2_rr2_Sum.wav'], ['Conga_HitN_v3_rr1_Sum.wav', 'Conga_HitN_v3_rr2_Sum.wav']]),
   'tomf': S(f'{M}/Conga', [['Tumba_HitN_v2_rr1_Sum.wav', 'Tumba_HitN_v2_rr2_Sum.wav'], ['Tumba_HitN_v3_rr1_Sum.wav', 'Tumba_HitN_v3_rr2_Sum.wav'], ['Tumba_HitN_v4_rr1_Sum.wav', 'Tumba_HitN_v4_rr2_Sum.wav']])}},
 {'id': 'mundo', 'name': 'Percussão · do mundo', 'desc': 'Bendir, darbuka, bongôs, claves, triângulo e gongo. Bom para 6/8 e grooves sem bateria.',
  'credit': 'VCSL, Versilian Studios · CC0', 'url': 'https://github.com/sgossner/VCSL', 'tune': {}, 'cym': 'none',
  'labels': {'kick': 'Bendir grave', 'snare': 'Darbuka', 'rim': 'Darbuka seco', 'hhc': 'Claves', 'hho': 'Shaker grande', 'hhp': 'Bloco de madeira',
             'ride': 'Agogô grave', 'bell': 'Triângulo', 'crash': 'Gongo', 'tomh': 'Bongô agudo', 'toml': 'Bongô grave', 'tomf': 'Bendir agudo'},
  'map': {
   'kick': S(f'{M}/Frame Drum', [['HDrumL_Hit_v2_rr1_Sum.wav', 'HDrumL_Hit_v2_rr2_Sum.wav'], ['HDrumL_Hit_v3_rr1_Sum.wav', 'HDrumL_Hit_v3_rr2_Sum.wav']]),
   'snare': S(f'{M}/Darbuka', [['Darbuka_1_hit_vl1_rr1.wav', 'Darbuka_1_hit_vl1_rr2.wav'], ['Darbuka_1_hit_vl2_rr1.wav', 'Darbuka_1_hit_vl2_rr2.wav']]),
   'rim': S(f'{M}/Darbuka', [['Darbuka_4_hit_vl1_rr1.wav', 'Darbuka_4_hit_vl1_rr2.wav'], ['Darbuka_4_hit_vl2_rr1.wav', 'Darbuka_4_hit_vl2_rr2.wav']]),
   'hhc': S(f'{I}/Claves', [['Claves1_Hit_v1_rr1_Mid.wav'], ['Claves1_Hit_v2_rr1_Mid.wav'], ['Claves1_Hit_v3_rr1_Mid.wav']]),
   'hho': S(f'{I}/Shaker, Large', [['LShaker_Shake1D_rr2_Mid.wav', 'LShaker_Shake1D_rr3_Mid.wav']]),
   'hhp': S(f'{I}/Woodblock', [['wood_click_pp_rr1.wav', 'wood_click_pp_rr2.wav'], ['wood_click_f_rr1.wav', 'wood_click_f_rr2.wav']]),
   'ride': S(f'{I}/Agogo Bells', [['Agogo_Low_v1_rr1_Mid.wav'], ['Agogo_Low_v2_rr1_Mid.wav']]),
   'bell': S(f'{I}/Triangles', [['Triangle1_Hit_v1_rr1_Mid.wav', 'Triangle1_Hit_v1_rr2_Mid.wav'], ['Triangle1_Hit_v2_rr1_Mid.wav', 'Triangle1_Hit_v2_rr2_Mid.wav']]),
   'crash': S('Idiophones/Struck Idiophones/Gong 1', [['gong_mf.wav'], ['gong_f.wav']]),
   'tomh': S(f'{M}/Bongos', [['BongoH_Hit1_v1_rr1_Mid.wav', 'BongoH_Hit1_v1_rr2_Mid.wav'], ['BongoH_Hit1_v2_rr1_Mid.wav', 'BongoH_Hit1_v2_rr2_Mid.wav'], ['BongoH_Hit1_v3_rr1_Mid.wav', 'BongoH_Hit1_v3_rr2_Mid.wav']]),
   'toml': S(f'{M}/Bongos', [['BongoL_Hit1_v1_rr1_Mid.wav', 'BongoL_Hit1_v1_rr2_Mid.wav'], ['BongoL_Hit1_v2_rr1_Mid.wav', 'BongoL_Hit1_v2_rr2_Mid.wav'], ['BongoL_Hit1_v3_rr1_Mid.wav', 'BongoL_Hit1_v3_rr2_Mid.wav']]),
   'tomf': S(f'{M}/Frame Drum', [['HDrumS_Hit_v2_rr1_Sum.wav', 'HDrumS_Hit_v2_rr2_Sum.wav'], ['HDrumS_Hit_v3_rr1_Sum.wav', 'HDrumS_Hit_v3_rr2_Sum.wav']])}},
 {'id': 'sucata', 'name': 'Abstrato · sucata', 'desc': 'Objetos encontrados: travão de carro, bigorna, chicote, tambor de fenda, flexatone, guiro e vibraslap.',
  'credit': 'VCSL, Versilian Studios · CC0', 'url': 'https://github.com/sgossner/VCSL', 'tune': {}, 'cym': 'none',
  'labels': {'kick': 'Bombo de concerto', 'snare': 'Chicote', 'rim': 'Bigorna', 'hhc': 'Madeira', 'hho': 'Guiro', 'hhp': 'Cabasa',
             'ride': 'Travão de carro', 'bell': 'Bigorna aguda', 'crash': 'Flexatone', 'tomh': 'Fenda aguda', 'toml': 'Fenda grave', 'tomf': 'Vibraslap'},
  'map': {
   'kick': S(f'{M}/Bass Drum 2', [['bassdrum_hit_mp1.wav', 'bassdrum_hit_mp2.wav'], ['bassdrum_hit_f.wav', 'bassdrum_hit_ff.wav']]),
   'snare': S(f'{I}/Slapstick', [['slapstick_quiet_rr1.wav', 'slapstick_quiet_rr2.wav'], ['slapstick_rr1.wav', 'slapstick_rr2.wav']]),
   'rim': S(f'{I}/Anvil', [['Anvil_Hit1_v1_rr1_Mid.wav'], ['Anvil_Hit1_v2_rr1_Mid.wav'], ['Anvil_Hit1_v3_rr1_Mid.wav']]),
   'hhc': S(f'{I}/Woodblock', [['wood_click_pp_rr1.wav', 'wood_click_pp_rr3.wav'], ['wood_click_mp.wav', 'wood_click_ff.wav']]),
   'hho': S(f'{I}/Guiro', [['Guiro_Hit_rr1_Mid.wav', 'Guiro_Hit_rr2_Mid.wav']]),
   'hhp': S(f'{I}/Cabasa', [['Cabasa1_Hit_rr1_Mid.wav', 'Cabasa1_Hit_rr2_Mid.wav']]),
   'ride': S(f'{I}/Brake Drum', [['BrakeDrum1_Hammer_v1_rr1_Mid.wav'], ['BrakeDrum1_Hammer_v2_rr1_Mid.wav'], ['BrakeDrum1_Hammer_v3_rr1_Mid.wav']]),
   'bell': S(f'{I}/Anvil', [['Anvil_Hit3_v1_rr1_Mid.wav'], ['Anvil_Hit3_v2_rr1_Mid.wav'], ['Anvil_Hit3_v3_rr1_Mid.wav']]),
   'crash': S(f'{I}/Flexatone', [['flexatone_slap1.wav', 'flexatone_slap2.wav']]),
   'tomh': S(f'{I}/Slit Drum', [['LogDrumHi_MedM_v1_rr1_Sum.wav'], ['LogDrumHi_MedM_v2_rr1_Sum.wav'], ['LogDrumHi_MedM_v3_rr1_Sum.wav']]),
   'toml': S(f'{I}/Slit Drum', [['LogDrumLo_MedM_v1_rr1_Sum.wav'], ['LogDrumLo_MedM_v2_rr1_Sum.wav'], ['LogDrumLo_MedM_v3_rr1_Sum.wav']]),
   'tomf': S('Idiophones/Struck Idiophones/Vibraslap/Legacy', [['vibraslap_rr1.wav', 'vibraslap_rr2.wav']])}},
]
KITS += PERC

DUR = {'kick': 1.0, 'snare': 1.0, 'snare_z': 1.6, 'snare_f': 1.0, 'rim': 0.6, 'hhc': 0.6, 'hho': 2.0, 'hhp': 0.6,
       'ride': 2.8, 'bell': 2.4, 'crash': 3.5, 'tomh': 1.8, 'toml': 2.0, 'tomf': 2.2}

def cpath(repo, path):
    h = hashlib.md5(f'{repo}/{path}'.encode()).hexdigest()[:16]
    return f'{CACHE}/{h}{os.path.splitext(path)[1]}'

def fetch(item):
    repo, path = item
    dst = cpath(repo, path)
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return
    url = f'https://raw.githubusercontent.com/{RAW[repo]}/' + urllib.parse.quote(path)
    subprocess.run(['curl', '-sfL', '--retry', '3', url, '-o', dst], check=True)

def render(smp, lane, out, rate=1.0, dur=None):
    d = dur or DUR[lane]; fo = max(0.05, d * 0.35)
    if smp[0][0] == 'local':
        src = f'/home/claude/raw/{smp[0][1]}.wav'
        inputs = ['-i', src]; filt = '[0:a]aformat=channel_layouts=mono[m]'
    else:
        inputs = []; parts = []
        for i, (repo, path, w) in enumerate(smp):
            inputs += ['-i', cpath(repo, path)]
            parts.append(f'[{i}:a]aformat=sample_rates=44100:channel_layouts=mono,volume={w}[a{i}]')
        n = len(smp)
        filt = ';'.join(parts) + ';' + ''.join(f'[a{i}]' for i in range(n)) + (f'amix=inputs={n}:normalize=0:duration=longest[m]' if n > 1 else 'anull[m]')
    if rate != 1.0: filt += f';[m]asetrate={int(44100*rate)},aresample=44100[m2]'
    mm = '[m2]' if rate != 1.0 else '[m]'
    filt += f';{mm}silenceremove=start_periods=1:start_threshold=-55dB,atrim=0:{d},afade=t=out:st={d-fo}:d={fo}[o]'
    tmp = out + '.tmp.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', filt, '-map', '[o]', '-ar', '32000', tmp], check=True)
    r = subprocess.run(['ffmpeg', '-i', tmp, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    peak = float([l for l in r.split('\n') if 'max_volume' in l][0].split()[-2])
    mean = float([l for l in r.split('\n') if 'mean_volume' in l][0].split()[-2])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f'volume={-1-peak}dB', '-c:a', 'libmp3lame', '-b:a', '96k', out], check=True)
    os.remove(tmp)
    return peak

def main():
    only = sys.argv[1:]
    needed = set()
    for k in KITS:
        for layers in k['map'].values():
            for rr in layers:
                for smp in rr:
                    for repo, path, w in smp:
                        if repo != 'local': needed.add((repo, path))
    print('a descarregar', len(needed))
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(fetch, sorted(needed)))
    manifest = []
    for k in KITS:
        if only and k['id'] not in only: continue
        kd = f"{OUT}/{k['id']}"; os.makedirs(kd, exist_ok=True)
        jobs = []
        for lane, layers in k['map'].items():
            for li, rr in enumerate(layers):
                for ri, smp in enumerate(rr):
                    jobs.append((lane, li, ri, smp))
        def job(j):
            lane, li, ri, smp = j
            fn = f'{lane}_{li}_{ri}.mp3'
            pk = render(smp, lane, f'{kd}/{fn}')
            return lane, li, ri, fn, pk
        with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(job, jobs))
        # camadas ordenadas suave→forte pelo pico original
        m = {}
        for lane, li, ri, fn, pk in res:
            m.setdefault(lane, {}).setdefault(li, []).append((fn, pk))
        kmap = {}
        for lane, d in m.items():
            layers = sorted(d.values(), key=lambda rr: sum(p for _, p in rr) / len(rr))
            kmap[lane] = [[f for f, _ in rr] for rr in layers]
        manifest.append({x: k[x] for x in ('id', 'name', 'desc', 'credit', 'url', 'tune')} | {'map': kmap, 'cym': k.get('cym', 'acoustic'), 'labels': k.get('labels', {})})
        sz = sum(os.path.getsize(f'{kd}/{f}') for f in os.listdir(kd))
        print(k['id'], len(res), 'amostras', sz // 1024, 'KB')
    path=f'{OUT}/kits.json'
    old=json.load(open(path)) if os.path.exists(path) else []
    ids={m['id'] for m in manifest}
    order=[k['id'] for k in KITS]
    merged={m['id']:m for m in old if m['id'] not in ids}; merged.update({m['id']:m for m in manifest})
    out=[merged[i] for i in order if i in merged]+[m for i,m in merged.items() if i not in order]
    json.dump(out, open(path, 'w'), ensure_ascii=False, indent=1)

if __name__ == "__main__": main()
