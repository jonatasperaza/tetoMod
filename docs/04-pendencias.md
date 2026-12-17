# 04 — O que falta e como trocar de personagem

Levantamento de 2026-12-17, feito a partir da lista de arquivos do jogo (`extracted/filelist.txt`), comparada com `pipeline/manifest.json`.

## Situação (v0.7)

Auditoria automática (`python -I tools-src/pipeline/audit.py`, depois de um build): **222 itens trocados, 15 ficam de propósito, 0 faltando.**

| Grupo | Feito | Observação |
|---|---|---|
| Vídeos da Fam (`Movie/Fam`) | 52 de 54 | `PUKE_A_06` e `RULE_CUTIN` não mostram a Fam |
| Flipbooks (vômito, brinde, resultado, vitória, balcão) | todos | inclui o quadro 2K do evento 010 |
| Ilustrações do salão (`STAND1`/`STAND2`) | 2 de 2 | |
| Boca dos diálogos (24 sprites + tabela) | 25 de 25 | |
| Cut-ins dos truques (`T_FAM_TRICK`) | 70 de 70 | 3 quadros vazios ficam como estão; arte da Teto recortada na moldura original (`tricks.py`) |
| Vídeos de evento (`T_EVENT_010_090`, `T_PRERENDER_PUKEY*`, `T_SPECIALART_000/010/020`) | 6 de 6 | áudio original é mudo; geramos silêncio |
| Miniaturas dos finais | 7 de 8 com a Fam | `T_ENDING_060` fica (arte com sangue) |

### Fica com a Fam de propósito
- `T_PLAYER_PUKEYKISS_A` (regra 3), `T_SPECIALART_030` e a miniatura `T_ENDING_060` (cena com sangue).
- Abertura `T_PRERENDER_OP_EN/JP/SC` (40 s, música e créditos da equipe original: a música não pode ir no pacote).
- Vozes, textos, nome "Femme", efeitos sonoros, LUTs de cor, vagalumes e lógica de jogo.

### Falta antes da 1.0
- **Teste no jogo** dos cut-ins dos truques (proporção 16:9 das texturas quadradas), dos vídeos de evento e das miniaturas.

## Trocar por outra personagem: o que é preciso

O pipeline não depende da Teto em si. Ele depende de um **modelo no padrão MMD**. Com um modelo assim, trocar de personagem é questão de configuração, sem código novo.

### O que a personagem nova precisa ter
1. **Modelo 3D com esqueleto MMD** (`.pmx` convertido para `.fbx`, ou o `.fbx` direto), com estes nomes de bones:
   - corpo: `頭`, `上半身`, `上半身2`;
   - braços: `腕`, `ひじ`, `手首`, `手捩`, `腕捩` (com `.L`/`.R`);
   - dedos: `親指１/２`, `人指１/２/３`, `中指１/２/３`, `薬指１/２/３`, `小指１/２/３`;
   - olhos: `目.L`, `目.R`.

   Quase todo modelo de MMD (VocaDB, BowlRoll, Sketchfab "MMD") já vem assim. Se os nomes forem diferentes, basta uma tabela de tradução no começo do `render_clip.py`.
2. **Shape keys de expressão** no padrão MMD: `まばたき`, `笑い`, `にこり`, `困る`, `怒り`, `じと目`, `瞳小`, `びっくり`, as vogais `あ い う え お` e `口角上げ/下げ`. Se faltar alguma, o manifesto só perde aquela expressão. **A `あ` é obrigatória**, porque a boca dos diálogos é medida com ela.
3. **Texturas** e os nomes dos materiais. Hoje o mapa está fixo em `TEX_FOR_MAT`, `FLAT_MATS`, `HAND_MAT` e na dupla `Inner Mouth`/`Teeth` (usada para tirar o contorno da boca).
4. **Licença** que permita redistribuir, e o crédito no README.

### O que muda no projeto
| Arquivo | O que trocar |
|---|---|
| `teto/` → `<personagem>/` | modelo e texturas |
| `tools-src/blender/render_clip.py` | caminho do FBX, `TEX_FOR_MAT`, `FLAT_MATS`, `HAND_MAT`, nomes dos materiais da boca; tabela de bones, se não for MMD |
| `pipeline/manifest.json` | as `shapes` de cada clipe, se a personagem não tiver as mesmas expressões; `framing`/`anchor`, se ela tiver outra altura |
| `release-src/LEIA-ME.txt` e `README.md` | nome e créditos |
| `tools-src/pipeline/make_release.py` | nome do pacote (o arquivo do mod continua `zTeto_P`, ou passa a outro nome fixo, por exemplo `zMod_P`) |

### Passos para uma personagem nova (cerca de 1 dia)
1. Colocar o modelo, rodar a amostra de um idle e do `STAND1` e acertar escala e enquadramento (cerca de 1 h).
2. Conferir as expressões e a boca (`あ`) e ajustar o mapa de materiais e do contorno da boca (cerca de 1 h).
3. Revisar o copo na mão e a pose do balcão: mãos de proporção diferente mudam o encaixe (cerca de 1 h).
4. Build completo (cerca de 20 min na RTX) e teste no jogo.

### Partes que continuam iguais
- Injeção de texturas e da tabela da boca, empacotamento IoStore, instalador e desinstalador.
- Formato dos vídeos, chroma key, encode, verificação.
- Estilo (contorno preto, cor menos saturada) e GPU (RTX + Intel).
