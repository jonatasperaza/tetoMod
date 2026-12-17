# 04 — O que falta e como trocar de personagem

Levantamento de 2026-12-17, feito a partir da lista de arquivos do jogo (`extracted/filelist.txt`), comparada com `pipeline/manifest.json`.

## Situação (v0.4)

| Grupo | Feito | Total | Observação |
|---|---|---|---|
| Vídeos da Fam (`Movie/Fam`) | 52 | 54 | Faltam `PUKE_A_06` (silhuetas abstratas) e `RULE_CUTIN` (rabiscos, sem a Fam). Os dois ficam de fora de propósito |
| Flipbooks de vômito e brinde (`PUKE_A_01`, `PUKE_A_02`, `CHEERS_A`, `STANDBY_C_02`) | 4 | 4 | |
| Ilustrações do salão (`STAND1`/`STAND2`) | 2 | 2 | |
| Boca dos diálogos (24 sprites + `DA_FamMouthTable`) | 25 | 25 | |
| Flipbooks de resultado (`RESULT_A_TYPEA/B/C_01`) | 0 | 3 | |
| Flipbook de vitória (`WIN_A_TYPEA`) | 0 | 1 | |
| Cut-ins dos truques (`T_FAM_TRICK`) | 0 | 73 texturas | |
| Vídeos de evento com a Fam | 0 | 6 | |
| Interface (abertura, faixa do diálogo, miniaturas dos finais) | 0 | ~14 | |

## Lista do que falta (por prioridade)

### Aparece em toda partida
1. **`RESULT_A_TYPEA_01` e `RESULT_A_TYPEB_01`** (6 quadros cada, BACK e FRONT): a Fam sentada no fim da rodada. Pose nova "sentada". Cerca de 1 h.
2. **`RESULT_A_TYPEC_01`** (8 quadros): igual aos dois acima. Cerca de 30 min, reaproveitando a pose.
3. **`WIN_A_TYPEA`** (9 quadros BACK + 4 FRONT): a Fam ri e avança para a câmera com uma mão de monstro, terminando num close. Pose de avanço com a mão aberta. Cerca de 2 h. É terror sem conteúdo sexual, então a regra 3 permite.
4. **`T_FAM_PUKE_A_02_BACK_0009_2K`**: uma versão 2K de um quadro, usada no evento 010. Sai do mesmo render do `PUKE_A_02`. Cerca de 15 min.

### Aparece nos truques (cut-ins)
5. **`T_FAM_TRICK/*`** (73 texturas de 1280×720): molduras rasgadas com closes de terror da Fam (garra, boca com dentes, olho). Cada truque tem 3 ou 4 quadros, e algumas texturas são só a moldura (essas ficam como estão). Caminhos possíveis:
   - (a) renderizar closes da Teto (mão, boca aberta, olho) no estilo novo e recortar na moldura original. São cerca de 40 texturas com personagem, perto de 4 a 6 h;
   - (b) deixar como está: são closes estilizados de 1 a 2 segundos, e quase não dá para reconhecer a Fam.

### Eventos e história
6. **`Movie/Event/T_EVENT_010_090`** (1 s): close da Fam rindo ("É isso aíii!"). Render de close da Teto rindo. Cerca de 1 h.
7. **`T_PRERENDER_PUKEY` e `T_PRERENDER_PUKEY_CORRIDO`** (4 s cada): apresentação dramática da Fam, com câmera e luz rosa. Cerca de 2 a 3 h cada, porque têm movimento de câmera e cenário.
8. **`T_SPECIALART_000`, `010` e `020`** (6 a 10 s): ilustrações animadas escuras, de final. Precisam de uma ilustração 2D nova; render 3D não chega perto. Ou ficam como estão.
9. **`T_SPECIALART_030`** e **`T_PLAYER_PUKEYKISS_A`**: **ficam com a Fam** por decisão (regra 3).

### Interface
10. **`UI/Ending/Thumbnail/T_ENDING_000…100`** (11 miniaturas da galeria de finais): várias mostram a Fam. Seriam 11 artes novas. Baixa prioridade.
11. **Tela de abertura** (`MT_Boot_Fam` e `MI_Boot_Fam_ChromaKey`): material com chroma key. Falta descobrir qual vídeo ou textura ele usa.
12. **`Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi`** e **`fam_serif_Wait_icon`**: a faixa do diálogo e o ícone de espera. Conferir se mostram a Fam ou só um ornamento.

### Fora do escopo (decidido)
- Nome "Femme" nos textos, vozes e efeitos sonoros (`FamPunch`, as portas): ficam originais.
- LUTs de cor (`T_LevelLook_LUT_*_Fam`), vagalumes (`NS_Firefly_Fam`) e líquido do tabuleiro: são clima da cena, não a personagem.
- Lógica de jogo (`DA_FamSkillItem_*`, `GA_FamSkillEffect_*`): não se mexe.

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
