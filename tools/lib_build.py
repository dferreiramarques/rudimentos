import sys, os, json, concurrent.futures as cf
sys.argv=[sys.argv[0]]
import build_kits as B
OUT='/home/claude/app/kits/biblioteca'; os.makedirs(OUT, exist_ok=True)
FS='https://github.com/sfzinstruments/karoryfer.frankensnare'
def F(folder, vls, rrs=(1,2)):
    return [[[(*B.chk('frank', f'Samples/{folder}/{m}/sn_vl{v}_rr{r}.flac'), w) for m, w in (('top',1.0),('btm',0.35),('oh',0.6))] for r in rrs] for v in vls]
FR='Frankensnare, Karoryfer Samples · CC0'
RK=(('kick',1.0),('oh',0.6))
LIB=[
 ('kick_gigante','kick','Bombo gigante (24" sem abafador, afinado em baixo)',B.R('kick_24_nodamp','kick','k_nodamp',[2,4,6],mics=RK),'Big Rusty Drums, Karoryfer · CC0',0.78,2.4),
 ('kick_aberto','kick','Bombo 24" sem abafador',B.R('kick_24_nodamp','kick','k_nodamp',[2,4,6],mics=RK),'Big Rusty Drums, Karoryfer · CC0',1.0,1.6),
 ('kick_grancassa','kick','Gran cassa de orquestra',B.S(f'{B.M}/Bass Drum 2',[['bassdrum_hit_mp1.wav','bassdrum_hit_mp2.wav'],['bassdrum_hit_f.wav'],['bassdrum_hit_ff.wav']]),'VCSL · CC0',1.0,2.4),
 ('sn_22x5','snare','Tarola 22×5 mogno (diâmetro grande)',F('22_basic',[2,4,6,8]),FR,1.0,1.4),
 ('sn_20x6','snare','Tarola 20×6 choupo (diâmetro grande)',F('20_basic',[2,4,6]),FR,1.0,1.3),
 ('sn_20x12','snare','Tarola 20×12 amieiro (grande e funda)',F('20m_basic',[2,4,7]),FR,1.0,1.4),
 ('sn_13x9','snare','Tarola 13×9 bétula (muito funda)',F('13b_basic',[2,4,6]),FR,1.0,1.1),
 ('sn_14x8al','snare','Tarola 14×8 alumínio (funda)',F('14a_basic',[3,6,9,11]),FR,1.0,1.1),
 ('sn_14x8bi','snare','Tarola 14×8 bétula (funda)',F('14s_basic',[3,6,9]),FR,1.0,1.1),
 ('sn_16x7','snare','Tarola 16×7 sapele',F('16_basic',[3,6,9,11]),FR,1.0,1.1),
 ('sn_14x65','snare','Tarola 14×6,5 ácer',F('14p_basic',[3,6,9,11]),FR,1.0,1.0),
 ('sn_14x5','snare','Tarola 14×5 ácer',F('14d_basic',[2,4,7]),FR,1.0,1.0),
 ('sn_12x5','snare','Tarola 12×5 aço',F('12_basic',[2,4,7]),FR,1.0,0.9),
 ('sn_10x6','snare','Tarola 10×6 freixo (piccolo)',F('10_basic',[2,4,6]),FR,1.0,0.8),
]
needed=set()
for _,_,_,layers,*_ in LIB:
    for rr in layers:
        for smp in rr:
            for repo,path,w in smp:
                if repo!='local': needed.add((repo,path))
print('a descarregar',len(needed))
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(B.fetch, sorted(needed)))
out=[]
for sid,typ,name,layers,credit,rate,dur in LIB:
    jobs=[(li,ri,smp) for li,rr in enumerate(layers) for ri,smp in enumerate(rr)]
    def job(j):
        li,ri,smp=j; fn=f'{sid}_{li}_{ri}.mp3'; pk=B.render(smp,'kick',f'{OUT}/{fn}',rate=rate,dur=dur); return li,fn,pk
    with cf.ThreadPoolExecutor(8) as ex: res=list(ex.map(job,jobs))
    m={}
    for li,fn,pk in res: m.setdefault(li,[]).append((fn,pk))
    lay=[[f for f,_ in rr] for rr in sorted(m.values(), key=lambda rr: sum(p for _,p in rr)/len(rr))]
    out.append({'id':sid,'type':typ,'name':name,'credit':credit,'pack':'biblioteca','layers':lay})
    print(sid,len(res))
json.dump(out,open('/home/claude/app/kits/library.json','w'),ensure_ascii=False,indent=1)
print(sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT))//1024,'KB')
