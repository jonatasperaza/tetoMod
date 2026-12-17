# 04 — O que falta e como trocar de personagem

Levantamento de 2026-12-17, feito a partir da lista de arquivos do jogo (`extracted/filelist.txt`), comparada com `pipeline/manifest.json`.

## Situação (v0.9)

Auditoria (`python -I tools-src/pipeline/audit.py`): **245 trocados, 29 ficam de propósito, 0 faltando.** Agora inclui os quadrinhos dos eventos (`EventScript/Event`).

| Grupo | Feito | Como |
|---|---|---|
| Vídeos da Fam | 52 de 54 | render 3D (Blender) |
| Flipbooks | todos | render 3D |
| Ilustrações do salão (`STAND1/2`) | 2 de 2 | IA (Gemini), recorte de fundo verde |
| Boca dos diálogos | 25 de 25 | render 3D |
| Cut-ins dos truques | 70 de 70 | 3 artes de IA recortadas na moldura (`tricks.py`) |
| Vídeos de evento | 6 de 6 | render 3D |
| Miniaturas dos finais | 7 de 7 | IA, cinza aplicado por `ia_still.py` |
| Painéis de quadrinho dos eventos | 22 de 22 | IA; final 09 com sangue estilizado (chaves e rosas), cruz sem |

Arte de IA: `build/ia/geradas/` (fora do git). O build usa a IA quando o arquivo existe (`painel_<tex>.png`, `<clipe>.png`, `ART_TRICK_*.png`); senão, o render 3D.
Geração: `tools-src/pipeline/agy_conta.ps1` (agy por conta do Maestri), `ia_salvar.py` (painéis), `ia_still.py` (miniaturas e truques).

### Fica com a Fam de propósito
- `T_PLAYER_PUKEYKISS_A` (regra 3), `T_SPECIALART_030` e a miniatura `T_ENDING_060`.
- Abertura `T_PRERENDER_OP_*` (música e créditos originais).
- Painéis sem a Fam (portas, corredores, papéis, respingos, mãos de luva branca do jogador): listados em `audit.py`.
- Vozes, textos, nome "Femme", efeitos sonoros e lógica de jogo.

### Em teste
- Vídeos com IA no lugar do 3D (teste com 1 idle em `build/ia/video/`).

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
