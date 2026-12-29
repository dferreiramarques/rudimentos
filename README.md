# Rudimentos

Baterista virtual no navegador para esboçar partes de bateria com rudimentos e ouvi-las tocadas por um baterista acústico (ou indie, eletrónico, percussão, abstrato). Exporta WAV 24-bit + MIDI.

## O que faz

O fluxo está organizado em quatro passos — **Ritmo**, **Tocar**, **Som** e **Exportar** — com uma barra de estado sempre visível no cabeçalho. Cada chips mostra o estado atual dessa parte (métrica, BPM, kit, duração do take, humanização) e clica para saltar para o sítio certo.

- **Cabeçalho e transporte**: escolhe-se **Ouvir: Padrão** (repete só a grelha escrita, em passos direitos, sem camadas geradas nem humanização) ou **Take** (a canção completa, com interpretação, viradas, pratos, humanização e pedais). O modo fica guardado. Desfazer/Refazer (botões ou Ctrl+Z / Ctrl+Y / Ctrl+Shift+Z) é global para o Ritmo. O separador ativo fica no URL (`#ritmo`, `#tocar`, `#som`, `#exportar`).
- **Ritmo**: grelha persistente de 12 peças com notas normais, acentos, ghost notes, flams, drags e buzz rolls; carimbo de 16 rudimentos com orquestração pelo kit; ferramentas de pintar/accentuar/ghost/flam/drag/buzz/rudimento/apagar; `Limpar`; botão `Ouvir padrão`. Em ecrã largo a grelha fica à esquerda e as gavetas à direita; no telemóvel a grelha parte-se em linhas para nunca fazer scroll horizontal, seja qual for a métrica e o número de compassos.
  - **Gaveta Euclidiano**: portefólio de formas típicas (tresillo, cinquillo, bossa nova, sétima em 16, cinco em 4, 6/8, 7/8, aksak, 11/8, sino da África Ocidental, Columbia) geradas por E(k,n), agrupadas por compasso. Com a gaveta aberta, a forma escolhida aparece como pré-visualização tracejada sobre a peça-alvo na grelha. Podes rodar o padrão e aplicar de duas maneiras: **Substituir padrão** (limpa a grelha e adota a métrica da forma) ou **Aplicar só a esta peça** (mantém o resto da grelha e os stickings, adota a métrica). Ambas são reversíveis. Enquanto não editares essa peça à mão (ou mudares a métrica, limpar a grelha, aplicares um groove), fica um chip de gerador para rodar ou largar a forma.
  - **Gaveta Grooves do baterista**: modelos de groove (15, um por estilo) que escrevem a métrica e a grelha; não mudam o personagem, o BPM nem o swing (isso vive em Tocar).
- **Tocar**: cartão **Take** com o resumo do que vais ouvir (métrica, padrão, take, tempo, humanização, kit), linha do tempo por compasso (laranja = virada, dourado = prato final) e avisos de coerência; botão `Ouvir take`. Depois: **Baterista** (15 personagens em pixel art — um por estilo, incluindo motorik, garage rock, pós-punk e shoegaze; trocar de personagem só muda o estilo, nunca a grelha, a métrica ou o BPM), **Sente** (pad XY: caixa adiantada/atrasada × swing), **Toca** (força, mãos, ghost notes, variação, mão direita, outro take), **Rufos e viradas** (rufos, timing, crescendo) e **Forma** (duração do take, viradas, prato de ataque, final, contagem).
- **Humanização GrooVAE**: cartão contextual em Tocar. Só está disponível em **4/4 com semicolcheias**; nas outras métricas os controlos ficam desativados. Mostra sempre o estado: desligada, ativa (com percentagem), desatualizada (quando a grelha, o tempo, a interpretação ou a forma mudam depois de humanizar — o take volta ao original até humanizares outra vez) ou 0%. O slider de quantidade (`humMix`, 70% por defeito) aplica o micro-tempo e a dinâmica do modelo aos eventos já existentes, sem trocar notas e mantendo flams, rufos e prato final. A humanização calculada fica em memória e não é guardada no `localStorage` (sobrevive em projetos e presets exportados/importados); a quantidade fica guardada. O Magenta.js e o checkpoint do GrooVAE são carregados da internet apenas quando se pede a humanização.
- **Som**: **Kit** (19 kits + biblioteca de bombos e tarolas), **Mesa** (bateria vista de cima: clicas numa peça, ouves e afinas só essa; cada peça pode ser trocada por outro som ou por uma amostra própria) e **Pedaleira** (cada efeito é um pedal com interruptor e botões — sala, microfone de sala esmagado, compressor, fita, lo-fi — salas em cartões, peles, pratos, sub do bombo e saída) num só separador.
- **Exportar**: resumo do take com avisos (grelha vazia, humanização desatualizada ou a 0%, ou tudo coerente), exportação `.zip` com WAV 44,1 kHz/24-bit, MIDI (mapa GM), projeto em JSON e ficheiros Magenta, e o cartão **Projeto** para exportar/importar o JSON à parte. A **Biblioteca** unifica os presets com quatro âmbitos: **Projeto** (tudo), **Ritmo** (métrica, compassos do padrão, grelha, stickings e gerador), **Tocar** (personagem, interpretação, forma, tempo e humanização, incluindo a calculada) e **Som** (kit, mesa e pedaleira).
- **Loop perfeito**: opção no cartão "Exportar o take" que tira o prato final, renderiza o take mais 3 s de cauda e dobra essa cauda para o início, devolvendo um WAV com exatamente a duração do take (`sg.dur`) e o sufixo `_loop` no nome. O MIDI mantém a mesma duração (o end-of-track fica em `sg.dur`).
- **Magenta**: por predefinição o zip inclui `_magenta.mid` (um golpe por passo e peça, na grelha e sem apoiaturas) e `_notesequence.json` (NoteSequence de bateria com tempos, compassos e quantização; em compassos compostos, `sub=3`, usa `qpm = bpm × 1.5` e `stepsPerQuarter = 2`).

## Dados guardados e compatibilidade

- `baterista.v2` (navegador): parâmetros, grelha, stickings, mesa e `humMix`. O modo de escuta e o gerador euclidiano viajam dentro de `P`. A humanização calculada não é guardada aqui.
- `baterista.biblioteca` (navegador): biblioteca unificada com os âmbitos `projeto`, `ritmo`, `tocar` e `som`. Na primeira utilização da versão nova, os antigos `baterista.setups` são migrados para os âmbitos equivalentes sem alterar a chave antiga.
- **Projeto JSON (versão 2)**: `{P, grid, sticking, mix, humMix, hum, setups, version: 2}`, onde `setups` é a biblioteca completa e `hum` é a humanização serializada. Ficheiros de projeto antigos continuam a abrir; a biblioteca é fundida por nome, ignorando duplicados, e os projetos sem `hum`/`humMix` ficam com os valores por defeito.
- A versão anterior a este redesenho do fluxo está no tag `v1.0` (`git checkout v1.0` para voltar atrás).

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
index.html        app completa (HTML + CSS + JS, sem dependências; o GrooVAE carrega Magenta.js + modelo do CDN/GCS só a pedido)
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
