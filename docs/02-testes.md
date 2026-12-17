# Testes antes da produção (2026-12-17)

Três testes pedidos antes de decidir entre seguir com o caminho A, trocar de modelo ou fazer desenhos 2D.

## 1. Teste de fumaça: troca de vídeo com repak

- MP4 de teste: `mod/smoke/T_FAM_STANDBY_A_TYPEA_01.mp4`. Mesmo formato do original: H.264 Main, yuv420p, 2560×1440, 24 fps, 48 quadros (2,00 s), faixa AAC estéreo 48 kHz (silenciosa) e fundo `#00FF00`. Mostra o texto "TETO MOD - TESTE", o número do quadro e um quadrado vermelho que se move.
- Pak: `zTeto_P.pak`, feito com `repak pack --version V11 -m ../../../` (mesma versão e mesmo mount point do pak do jogo). Contém só `PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Movie/Fam/STANDBY_A_TYPEA_20261014/T_FAM_STANDBY_A_TYPEA_01/T_FAM_STANDBY_A_TYPEA_01.mp4`.
- Esse vídeo é o idle padrão (`DA_FamAnim_Idle_A_00`, fallback do `CT_MovieSource_Fam_V3`), então deve aparecer logo no jogo principal.

## 2. Injeção de textura sem o UE 5.8

**Resultado: funciona no nível dos dados.** Falta confirmar no jogo (teste abaixo).

Método final (`tools-src/texinject/`):
1. `retoc get` lê o **chunk zen original** do pacote da textura (os dados do mip ficam sem compressão dentro do chunk).
2. `texconv` (Microsoft DirectXTex) codifica o PNG novo no mesmo formato (BC7 ou DXT5), com 1 mip e o mesmo tamanho em bytes.
3. `patch_chunk.py` troca só os bytes do mip no chunk. Todo o resto do pacote continua **idêntico ao do jogo**.
4. `retoc pack-raw` grava os chunks num container de mod (`zTetoTex_P.utoc/.ucas/.pak`).

Testado em:
- `T_FamMouth_STANDBY_A_TYPEA_01_A1` (BC7 116×44) → retângulo magenta. Lido de volta igual ao original pixel a pixel.
- `T_FAM_PUKE_A_01_FRONT_0001` (DXT5 1920×1080) → texto ciano e círculo amarelo sobre fundo transparente. Erro médio de 0,04 por canal (perda normal do DXT5).
- A leitura de volta foi feita pelo CUE4Parse como UE 5.8, montando jogo + mod. O mod entra com prioridade maior (order 103).

Por que não usar `to-legacy` → `to-zen` direto: o retoc só suporta até o UE 5.7. Na ida e volta sem nenhuma alteração, os 426 pacotes testados saíram com **1 byte diferente** (`CookedHeaderSize`: 846 no original, 853 gerado). Esse campo pode afetar offsets de bulk data no jogo, por isso o método final usa o chunk original. O único elemento gerado pelo retoc é o **ContainerHeader** do mod (lista de pacotes). Ele só é validado de verdade rodando o jogo.

Todas as 184 texturas da Fam (138 DXT5 + 46 BC7, todas com 1 mip inline) servem para esse método.

**Custo para todas:** ~2 a 3 h para escrever o script em lote (listar → mip original → codificar → patch → pack-raw), depois minutos por execução. Limites: a imagem nova precisa ter **o mesmo tamanho** em pixels, e cada flipbook mantém o mesmo número de quadros e o mesmo timing. As boquinhas transparentes da v1 entram no mesmo lote.

## 3. Render de amostra

- Blender 5.3.1 portátil (`tools/blender`), script `tools-src/blender/render_sample.py`, EEVEE, 2560×1440.
- O modelo da Teto tem **esqueleto MMD completo (183 bones, nomes em japonês)** e **41 shape keys de expressão** (まばたき = piscar, 笑い = riso, あ/い/う/え/お = vogais, ウィンク, 怒り, 困る...). Isso deixa o "rosto com expressões" bem mais barato do que eu estimei na fase 1.
- Visual: textura PSP original com filtro "Closest" (pixels nítidos); rampa toon de 2 tons no cabelo e na roupa; rosto com luz chapada; sombreamento suave; contorno por casco invertido. Pose: braços para baixo.
- Arquivos em `docs/renders/`:
  - `amostra_idle_verde.png`: escala 1,0, enquadramento calibrado pela altura cabeça→olhos da Fam.
  - `amostra_idle_zoom145_verde.png`: zoom de 1,45x, ombros com a mesma largura dos da Fam.
  - `comparacao_fam_teto.jpg`: Fam (referência) × Teto 1,0 × Teto 1,45.
  - Versões `_transparente.png` de cada um.

## Como testar no jogo (1 e 2 juntos)

Instalar só **adiciona** arquivos numa pasta nova `~mods`. Nada do jogo é sobrescrito.

```powershell
$mods = "C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\PUKEY_GODDESS_SHOT_TRICK\Content\Paks\~mods"
New-Item -ItemType Directory -Force $mods
Copy-Item "C:\Users\User\dev\pessoal\tetoMod\mod\teste-instalar\*" $mods
```

O que deve aparecer:
1. **Idle da Fam:** no lugar dela, o texto "TETO MOD - TESTE", o número do quadro e um quadrado vermelho se movendo, sem fundo verde (o chroma key remove).
2. **Quando ela fala no idle:** um retângulo magenta onde ficaria a boca (overlay da boca com a textura injetada).
3. **Quando ela vomita** (primeira animação de vômito): o texto ciano "TETO TEX TESTE" e um círculo amarelo num quadro.

Se o jogo **fechar ou travar** ao abrir: apague os 3 arquivos `zTetoTex_P.*` da `~mods` e teste só com o `zTeto_P.pak`. Isso separa o teste 1 do 2.

Remover tudo:
```powershell
Remove-Item -Recurse "C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\PUKEY_GODDESS_SHOT_TRICK\Content\Paks\~mods"
```

Log, se algo der errado: `%LOCALAPPDATA%\PUKEY_GODDESS_SHOT_TRICK\Saved\Logs\PUKEY_GODDESS_SHOT_TRICK.log`.

## Resultado no jogo (2026-12-17)

- **Pak simples só com MP4 (`zTeto_P.pak` sozinho): ignorado.** Esse jogo só monta pak acompanhado de `.utoc`/`.ucas`.
- **Trio IoStore `zTeto_P` (`.utoc`/`.ucas` com texturas + `.pak` companheiro com os 54 MP4): funciona.**
  - Vídeos: no lugar da Fam apareceram `T_FAM_STANDBY_A_TYPEA_*` e `T_FAM_CHEERS_A_TYPEA_Still` com o texto de teste, e o chroma key removeu o verde.
  - O jogo dá zoom de câmera no vídeo em algumas cenas (o texto aparece cortado e ampliado). A arte final precisa caber nesse enquadramento.
  - Textura: o sprite de boca injetado aparece quando ela fala, como retângulo branco (o material usa a forma/alfa e aplica cor própria). Sprites transparentes vão esconder a boca.
- Atenção: o ContainerHeader depende do **nome** do container. Gerar sempre com `retoc to-zen` já usando o nome final (`zTeto_P`) e depois trocar os chunks de dados. Renomear o arquivo quebra.
- Arquivos do jogo continuam intactos (hashes da fase 0). O mod é só a pasta `~mods`.
