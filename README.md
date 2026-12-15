# Baterista de Rudimentos

Baterista virtual no navegador para esboçar partes de bateria com rudimentos e ouvi-las tocadas por um baterista acústico (ou indie, eletrónico, percussão, abstrato). Exporta WAV 24-bit + MIDI.

## O que faz

- **Padrão**: grelha de 12 peças com notas normais, acentos, ghost notes, flams, drags e buzz rolls; carimbo de 16 rudimentos com orquestração pelo kit.
- **Baterista**: 15 personagens em pixel art (um por estilo, incluindo motorik, garage rock, pós-punk e shoegaze) que escrevem o seu groove na grelha. Pad XY para o groove (caixa adiantada/atrasada × swing), escolhas por palavras para força, mãos, ghost notes e variação, 🎲 para outro take, botões rotativos para rufos e viradas.
- **Pedaleira**: cada efeito é um pedal com interruptor e botões (sala, microfone de sala esmagado, compressor, fita, lo-fi); salas geradas escolhidas em cartões; peles, pratos, sub do bombo e saída.
- **Kit**: 19 kits + biblioteca de bombos e tarolas. A mesa é uma bateria vista de cima: clicas numa peça, ouves e afinas só essa; cada peça pode ser trocada por outro som ou por uma amostra própria.
- **Setups** guardados por separador (no navegador, e dentro do JSON exportado).
- **Exportar**: .zip com WAV 44,1 kHz/24-bit, MIDI (mapa GM) e o projeto em JSON.

## Correr localmente

Os kits são carregados por `fetch`, por isso a página precisa de um servidor (abrir o `index.html` como ficheiro não carrega os sons):

```bash
python3 -m http.server 8000
# abrir http://localhost:8000
```

## GitHub Pages

Settings → Pages → Deploy from a branch → `main` / root. O ficheiro `.nojekyll` já está incluído.

## Estrutura

```
index.html        app completa (HTML + CSS + JS, sem dependências)
kits/kits.json    lista dos kits (mapa de peças, camadas de velocidade, créditos)
kits/<id>.json    amostras de cada kit (mp3 mono 32 kHz em base64)
kits/library.json biblioteca de sons avulsos (bombos e tarolas)
kits/biblioteca.json  amostras da biblioteca
tools/            scripts Python usados para construir os kits (caminhos locais a ajustar);
                  tools/indie_kits.py corre a partir da raiz e gera os kits indie
```

## Créditos e licenças das amostras

| Kit / sons | Fonte | Licença |
|---|---|---|
| Clube de jazz, Clube de jazz · micro lo-fi | [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) | CC0 |
| Big Rusty · baquetas, Big Rusty · escovas, bombos gigante/sem abafador | [Big Rusty Drums, Karoryfer Samples](https://github.com/sfzinstruments/karoryfer.big-rusty-drums) | CC0 |
| Tarolas da biblioteca (10×6 a 22×5) | [Frankensnare, Karoryfer Samples](https://github.com/sfzinstruments/karoryfer.frankensnare) | CC0 |
| Orquestral, Percussão · cajón e congas, Percussão · do mundo, Abstrato · sucata, gran cassa | [VCSL, Versilian Studios](https://github.com/sgossner/VCSL) | CC0 |
| Black Pearl · rock, Red Zeppelin · rock pesado | [AVL Drumkits, Glen MacArthur](https://github.com/oramics/sampled/tree/master/DRUMS/avl-drumkits-1.1) | CC-BY-SA 4.0 |
| Indie · motorik, garagem, pós-punk, shoegaze, quarto | Virtuosity Drums e Big Rusty reprocessados com ffmpeg (`tools/indie_kits.py`) | CC0 |
| Eletrónica · analógica, house, chip 8-bit, Abstrato · circuito | sintetizados nesta app (`tools/synth_kits.py`) | sem direitos de terceiros |

Os kits AVL exigem atribuição ("AVL Drumkits, Glen MacArthur") e partilha nos mesmos termos das próprias amostras.

## Privacidade

Nada do que crias é enviado para servidores: os dados ficam no teu browser. Política de privacidade: <https://dferreiramarques.github.io/rudimentos/privacy.html>
