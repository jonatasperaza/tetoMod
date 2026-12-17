# Pipeline de produção (v1: caminho A, escala 1,0, com expressões)

## Área segura (medida em 2026-12-17)

Medida comparando o conteúdo de vídeo com prints do jogo (posição do texto dos vídeos de teste e casamento de pontos SIFT entre o idle original e a tela de escolha). Coordenadas no vídeo 2560×1440:

| Cena | Escala tela/vídeo (tela 1920×1080) | Parte visível do vídeo |
|---|---|---|
| Escolha de garrafa (partida) | 0,626 | vídeo inteiro (x −252..2813, y −139..1585) |
| Brinde / diálogo no balcão | 0,694 | x −99..2668, **y 122..1440** (corta o topo) |
| Evento com zoom ("Eu sou Femme Soul") | 1,07 | **x −110..1685, y −7..1002** |
| Bebida forte C (DisplayTransform) | ×1,2 sobre a cena | quadro ampliado em 20% e deslocado |

**Área segura = interseção: x 0..1685, y 122..1002.** O rosto precisa caber nela. A Fam tem o topo da cabeça em y 110, os olhos em y ≈ 468 e o rosto centrado em x 1280. O corpo dela passa da borda direita no zoom de evento, e isso está previsto.

Enquadramento da Teto (manifesto, `framing`): **olhos em y 468, topo do cabelo em y 150, rosto em x 1280.** Isso dá a escala "1,0". Com a escala 1,45, o topo da cabeça iria para y ≈ −30 e seria cortado nas cenas de diálogo e de evento. **Por isso a medição eliminou a 1,45.**

A câmera é a mesma em todos os clipes, calculada pela pose base, então a escala não muda de um clipe para outro. Os flipbooks (1920×1080) cobrem a mesma área do mundo que os vídeos.

## Um comando

```
python -I tools-src/pipeline/build.py --preview            # todos os clipes do manifesto
python -I tools-src/pipeline/build.py --only CLIPE --preview
python -I tools-src/pipeline/build.py --skip-render         # só reempacota
```

Etapas:
1. **Render** (Blender 5.3 headless, `tools-src/blender/render_clip.py`): pose e expressões por quadro conforme o manifesto. Os vídeos saem em RGBA 2560×1440. Os flipbooks saem em duas camadas de 1920×1080: BACK (corpo) e FRONT (só as mãos, recortadas pelo corpo e com contorno próprio). Leva ~2 s por quadro.
2. **Encode**: borda do alfa endurecida (sem franja verde), fundo RGB(19,255,8), H.264 Main yuv420p 24 fps, faixa de áudio **copiada do original** (é silenciosa: a voz vem dos SoundWaves do jogo e continua original). Confere o número de quadros.
3. **Texturas**: lê formato, tamanho e mip de cada textura original, codifica o PNG no mesmo formato (BC7/DXT5, 1 mip) e troca **só os bytes do mip no chunk original do jogo**. Os 24 sprites de boca viram transparentes.
4. **Container**: `retoc to-zen` com o nome fixo `zTeto_P` (o ContainerHeader depende do nome), `pack-raw` com os chunks trocados e `repak` com os MP4 no `zTeto_P.pak` companheiro.
5. **Verificação**: monta jogo + mod no CUE4Parse e compara cada textura byte a byte com o esperado.
6. **Prévia** (`--preview`): `build/preview.mp4`, com a Fam original e a Teto lado a lado.

Saída: `build/out/zTeto_P.pak`, `.utoc` e `.ucas`. Nada é escrito na pasta do jogo.

## Manifesto (`pipeline/manifest.json`)

Cada clipe tem:
- `type`: `video` ou `flipbook`;
- `target`: o caminho do MP4 no jogo (só para vídeos);
- `frames`: a duração em quadros, igual à do original e conferida;
- `pose`: uma das funções de pose (`idle`, `drink`, `puke_lean`);
- `shapes`: as trilhas das shape keys, no formato `{nome: [[quadro, peso], ...]}`, com interpolação linear.

Os flipbooks também listam `textures.frames` (quadro → textura `_BACK_/_FRONT_NNNN`) e um `anchor`: o pixel onde fica a cabeça.

Expressões disponíveis (shape keys do modelo): まばたき (piscar), 笑い (riso de olhos fechados), にこり (sorriso), 困る (preocupada), じと目 (olhar caído), 口角下げ (canto da boca para baixo), vogais あ/い/う/え/お, ω, びっくり (susto), 怒り (raiva) e outras 25.

A lista `exclude` (`T_PLAYER_PUKEYKISS_A`, `T_SPECIALART_030`) é checada: o build para se um desses clipes entrar no manifesto.

## Lote 1 (prévia)

| Clipe | Tipo | Quadros | Expressões |
|---|---|---|---|
| `T_FAM_STANDBY_A_TYPEA_01` (idle) | vídeo | 48 (loop) | sorriso leve; pisca nos quadros 30 a 36; respiração e balanço da cabeça |
| `T_FAM_DRINK_A_TYPEA_01` (beber) | vídeo | 79 | olhos fechados e boca "う" no copo; depois "あ" e riso ("puha!") |
| `T_FAM_PUKE_A_01` (vômito) | flipbook, 9+9 texturas | 29 | 困る + じと目 + 口角下げ (enjoo); cabeça baixa a partir do quadro 14 |

Mais os 24 sprites de boca transparentes.

## Limitações conhecidas
- A boca de **fala em diálogo** (voz tocada pelo jogo) era o overlay de sprites. Com os sprites transparentes, a Teto não mexe a boca enquanto fala nos diálogos. As vogais estão só nos clipes que têm boca no manifesto. Alternativa futura: renderizar as bocas A1/A2 da Teto como sprites, no lugar da transparência.
- A manga larga do modelo PSP cobre parte do rosto quando ela bebe.
- O modelo é low-poly e a textura tem sombra embutida (visual de PSP).

## Atualizações até a v0.7

- **Estilo D** (padrão, `manifest["style"]`): contorno quase preto (a cor de emissão é linear), traço 0,10, sombra clara, textura suavizada e menos saturada, Freestyle só nas bordas de material. O contorno some aos poucos em volta da boca (grupo de vértices `outline`).
- **GPU**: o build força o driver Vulkan da NVIDIA (`VK_DRIVER_FILES`) e roda 3 Blenders na RTX + 1 na Intel (`--jobs 4 --igpu-jobs 1`). Mais de 3 na RTX estoura os 6 GB e fica lento.
- **Servidor `casa`** (`--casa-jobs 1`): Blender Linux com OpenGL por software (llvmpipe), ~18 s por quadro 1080p. Só pega flipbooks e ilustrações; vídeos ficam no PC. Falha no servidor devolve o clipe para o PC. `--pc-livre` deixa tudo no servidor.
- **Retomada** (`--resume`): pula clipes cujos PNGs são mais novos que o manifesto e o `render_clip.py`.
- **Copo**: palma para a câmera, dedos em volta (`HNY`, `GZ`), inclina no plano da tela ao beber (`GSIGN`).
- **Tipos novos no manifesto**: `still` com `bg`/`fx: gray` (miniaturas), `still` sem `texture` (artes intermediárias), `video` com `size`, `fps`, `bg` (gradiente + vinheta) e `fx: ink` (artes de final). `textures.extra` injeta cópias do mesmo quadro em outro tamanho (2K).
- **Cut-ins dos truques**: `tricks.py` recorta as 3 artes `ART_TRICK_*` dentro das molduras originais (só a forma do alfa e a borda preta vêm do jogo, nenhum pixel da Fam).
- **Auditoria**: `audit.py` compara tudo que tem a Fam no jogo com o que o pacote troca.
- **Pacote**: `atualizar.bat` lê a versão em `data/patches.json`, consulta o último release no GitHub, baixa, instala e atualiza a pasta.
