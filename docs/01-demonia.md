# Fase 1: Como a demônia (Fam) é feita

Data: 2026-12-17. Ferramenta: CUE4Parse (base do FModel) + extrator próprio em `tools-src/Extractor/` (somente leitura dos paks). Assets em `extracted/` (fora do git).

## Resumo

**A Fam não é 3D.** É ilustração 2D desenhada à mão, quadro a quadro, exibida de dois jeitos:

1. **Vídeos MP4** (54 arquivos, 91 s no total, 2560×1440, 24 fps, fundo verde) tocados por `MediaPlayer` → `MediaTexture` → material com chroma key. É a maior parte do jogo: idle, beber, brindar, sugerir, vomitar e resultados.
2. **Flipbooks do Paper2D** (sprites PNG, 1920×1080 com transparência, em camadas FRONT e BACK, para o copo e a mesa ficarem entre as duas): vomitar (2), vitória, resultados A/B/C, um idle e os truques (cartas, garrafa, regra).

Personagem: chifres, orelhas longas, cauda, cabelo rosa e roupa gótica preta. O nome interno é `Fam` (de "Femme Soule").

### Respostas diretas às perguntas da fase 1

| Pergunta | Resposta |
|---|---|
| Asset de Skeleton e lista de bones | **Não existe.** Nenhum `Skeleton`, `SkeletalMesh`, `PhysicsAsset` ou AnimBP da Fam no pak. Nenhum bone. |
| Expressões faciais: morph targets, bones ou texturas? | **Texturas.** Olhos, piscar e expressões vêm **desenhados nos quadros** (ex.: vídeo `T_FAM_STANDBY_A_TYPEA_MABATAKI` = piscar). A boca da fala é um **overlay de textura**: 25 sprites pequenos (`Mouth/T_FamMouth_*_A1` = boca pouco aberta, `_A2` = boca bem aberta), posicionados em pixels sobre o vídeo pela tabela `DA_FamMouthTable` (classe C++ do jogo `BCS_FamMouthDataAsset`), com ajuste de Y por quadro. Liga e desliga pelo static switch `UseMouthOverlay` do material. Não há morph targets. |
| Master materials e parâmetros | Ver tabela abaixo. Todos são **Unlit**, nenhum PBR. |
| Referências fora da "malha" principal | Ver a seção "Onde a Fam aparece". |

## Master materials (`/Game/Bacchus/Art/Shared/BaseMaterial/`)

| Material | Blend | Uso / parâmetros |
|---|---|---|
| `BaseM_ChromaKey` | Masked, Unlit | **Vídeos da Fam.** Instância `MI_Fam_Movie`: `Texture00` = `MT_MainGame_Fam_00` (MediaTexture), `Brightness` 0,95, `Light Gradation Power` 3,0, `Saturation` −0,05, `OpacityMaskClipValue` 0,3333, static switch `UseMouthOverlay` = true (usa a função `MF_FamMouthOverlay`) |
| `BaseM_ChromaKeySimple` | Masked, UI | Vídeo do boot (`MI_Boot_Fam_ChromaKey`) |
| `BaseM_SpriteMaterial` (+ `_DisableDepthTest`, `_CustomDepth`) | Translucent, Unlit, 2 lados | **Flipbooks e sprites.** `MI_SpriteMaterialMask`: `EmissiveRate` 1,0 |
| `BaseM_T2DArrayAnimation` (+ variante) | Translucent | Animações em Texture2DArray (efeitos e UI) |
| `BaseM_OverlayOutline*` | Masked/Translucent | Contorno de foco em objetos (não é da Fam) |
| `FILTER_FAM_Light` / `FILTER_FAM_Shadow` | textura | Filtros de luz e sombra aplicados sobre a Fam |

Consequência: a Teto **não precisa de shader 3D**. Basta entregar imagens e vídeos no mesmo formato, e o material do jogo continua o mesmo.

## Onde a Fam aparece

### No jogo principal (trocar)
- `Gameplay/Character/Fam/Anim/`: 70 data assets `DA_FamAnim_*` (classe `BCS_FamAnimationDataAsset`). Cada um aponta para **um vídeo** ou **um par de flipbooks**. Quem escolhe o clipe é o `ChooserTable` `CT_MovieSource_Fam_V3` (Idle, Drink.Weak/Strong, Result.Weak/Strong, Cheer, Puke, Suggest, Win).
- `Movie/Fam/`: os 54 MP4 (idle `STANDBY_A_TYPEA_01..15`, `CLOSE`, `MABATAKI`, idle B/C, beber, brindar, reverência, sugerir/sim, embaralhar, vomitar 03–06, resultados, vitória B).
- `Art/Character/Fam/Texture/`: 160 PNG (flipbooks e truques). Inclui `T_FAM_STAND/T_FAM_STAND1_I_TYPEA` e `STAND2` (2220×4312), as ilustrações de corpo inteiro.
- `Art/Character/Fam/Mouth/`: os 25 sprites de boca + `DA_FamMouthTable`.
- `EventScript/FamAnim/`: 8 scripts que tocam as animações de beber e vencer.
- `EventScript/Event/EVENT_010/`: flipbooks próprios de vomitar (cópias de `PUKE_A_02` em 3 variações).

### Fora do personagem (avaliar caso a caso)
- **UI:** `Art/UI/Boot/MT_Boot_Fam` (Fam no boot, por chroma key), `Bacchus_GUI_03_FamLINE_fam_serif_shadow` (faixa das falas), `Bacchus_GUI_01_DaialogueBASE-02_Fam_Obi` (faixa do diálogo com o nome), `fam_serif_Wait_icon`, `WB_MainGame_*FamRule*` (widgets da regra da Fam).
- **Cutscenes e finais:** cerca de 35 event scripts usam a Fam, entre eles `EVENT_000` a `EVENT_230`, `EVENT_CHALLENGE_000/100`, os finais `EVENT_END02/06/07/08/10` e `GoddessFragment`. Os vídeos de evento com a Fam são `T_EVENT_010_090` (close rindo) e `T_SPECIALART_000/010/020/030` (artes especiais escuras; a 030 é de terror, com sangue e mãos).
- **Efeitos:** `NS_Firefly_Fam` (Niagara), `MI_BoardLiquid_Fam`, LUTs `T_LevelLook_LUT_L2/L3/L4_Fam` (cor da cena quando ela está bêbada). Nenhum "socket": como não há esqueleto, os efeitos ficam em posições fixas na cena, com offset por animação (`BP_FamAnim_Offset`).
- **Áudio:** 709 falas em `Audio/Voice/` (SoundWave), prefixos `BAR_TALK` (200), `BATTLE_*`, `EVE_*`, `EVE_END`, `PAST_*`. Mais os efeitos `FamPunch`, `OpenFamDoor` e `CloseFamDoor`.
- **Texto:** 17 tabelas `Text/DA_LocalizeTextData_*`, com 1.447 entradas em 15 idiomas (inclui `pt-br`). Falas dela: `Bar_Femme` (36), `BarTalk` (200), `Battle` (235), `Event` (200), `FamRule` (38), `EndingCall` (26).

### Regra 3: cenas que ficam com a personagem original
- **`T_PLAYER_PUKEYKISS_A`** (12 s, close no rosto da Fam, truque "Pukey Kiss": `CS_Trick_PukeyKiss*`): é uma cena de beijo, então **fica com a Fam original**, sem Teto.
- `T_SPECIALART_030` (final `EVENT_END07`): terror e sangue, sem conteúdo sexual. **Você decide** se troca ou mantém.
- Não vi nudez nem pose sexual nos quadros que conferi (idle, brinde, vômito, resultados, eventos). A arte da Fam tem busto marcado, mas a roupa é fechada; com a Teto isso some, porque o desenho e o modelo são outros.

## O que isso muda no plano

O plano original (retargetar o esqueleto da Teto no da demônia) **não se aplica**. Os caminhos possíveis:

### Caminho A: renderizar a Teto 3D como 2D (recomendado)
Posar e animar o modelo PSP da Teto no Blender, com shader toon e contorno, câmera e enquadramento iguais aos da Fam, e renderizar:
- os vídeos em 2560×1440, 24 fps, mesma duração, fundo verde para o chroma key;
- os PNG dos flipbooks em 1920×1080 com transparência, separados em FRONT e BACK.

O modelo da Teto não tem animações: eu crio as poses por script (keyframes). O visual vai ficar "3D low-poly com contorno", diferente da arte desenhada.

### Caminho B: arte 2D sua
Você desenha os quadros e eu converto, monto e encaixo. O volume é grande (ver tabela). Existe uma versão reduzida: trocar cada clipe por 1 a 3 desenhos em loop.

### Como entra no jogo (vale para A e B)
- **MP4:** são arquivos crus dentro do `.pak`. Dá para gerar um pak de mod só com os MP4 substituídos, **sem precisar do Unreal Editor** (ferramenta `repak`). É a parte mais fácil.
- **PNG dos flipbooks e sprites de boca:** precisam virar `.uasset` cozinhados, com o mesmo caminho e o mesmo tamanho. Para isso é preciso o **UE 5.8** (ou injeção de textura em asset existente, a testar).
- **Tabela da boca (`DA_FamMouthTable`):** usa uma classe C++ do jogo. Recozinhá-la exige recriar a classe num projeto C++ no UE 5.8, o que é arriscado. A alternativa simples é **desligar a boca**: trocar os 25 sprites por imagens transparentes do mesmo tamanho e desenhar a boca da Teto direto nos quadros.

## Estimativa: rosto fixo vs rosto com expressões

Volume a substituir: 54 vídeos (2.186 quadros a 24 fps; a animação original é limitada, então são cerca de 700 desenhos distintos) + 160 PNG + 25 sprites de boca + 2 ilustrações de corpo inteiro.

| | Rosto fixo | Rosto com expressões |
|---|---|---|
| **O que é** | Uma expressão só (neutra ou sorriso), olhos abertos, sem fala. Boca do jogo desligada (sprites transparentes). | Olhos fechados ou piscando, cara de enjoo, sorriso, boca aberta nos brindes, e lip-sync com os sprites de boca regerados. |
| **Caminho A (3D → 2D), meu trabalho** | **~15 a 20 h** em várias sessões: Blender e shader toon com câmera 3 a 4 h; ~28 clipes animados por script 8 a 10 h; render 1 a 2 h (na GPU do PC); encode e pak 1 a 2 h. | **~30 a 40 h.** Soma o rosto da Teto: se o FBX tiver blend shapes (há indícios, a confirmar no Blender), +4 a 6 h; se não tiver, +8 a 12 h. Lip-sync com mouth table e sprites novos: +4 a 6 h, mais 3 a 5 h para recozinhar a tabela em C++ (pode falhar; nesse caso a boca vai desenhada no quadro). |
| **Caminho A, seu trabalho** | Revisar renders (~1 h por rodada) | Idem, mais escolher as expressões por clipe |
| **Caminho B (arte sua), desenhos** | ~250 a 350 (rosto fixo permite reaproveitar mais quadros) | ~700 a 860 |
| **Caminho B, versão reduzida** | ~30 a 40 desenhos (1 a 3 por clipe, em loop) | ~60 a 80 |

**Recomendação:** caminho A com **rosto fixo** como primeira versão jogável. O resultado é visível mais cedo, sem C++ nem a tabela de boca. As expressões entram depois, numa segunda rodada, se o resultado agradar.

Antes de produzir tudo, vale um **teste de fumaça** (~1 h): trocar só 1 vídeo de idle por um MP4 de teste com `repak` e ver se o jogo carrega o pak de mod. Isso confirma o método sem o UE 5.8.

## Ferramentas usadas nesta fase
- CUE4Parse `7d38ec3` (clonado em `tools/`, fora do git) e .NET SDK 10.0.405 local em `tools/dotnet` (sem instalação no sistema).
- **`.usmap` gerado estaticamente** pelo UsmapGen do CUE4Parse, lendo o `.exe` do disco. **Não foi preciso o Dumper-7 nem o UE4SS**, nem rodar ou alterar o jogo.
- Nenhum arquivo do jogo foi modificado (conferir com os hashes do `00-reconhecimento.md`).
