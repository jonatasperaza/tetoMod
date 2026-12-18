# HANDOFF — estado do projeto (2026-12-17, ~17h)

Leia isto primeiro se você é outra IA assumindo o projeto. Responda ao Jonatas em pt-BR, direto, passos numerados.

## O que é
Mod pessoal/não comercial para PUKEY GODDESS SHOT TRICK (Steam 4150720, UE 5.8): troca a demônia Fam pela Kasane Teto.
Regras do usuário (não quebrar): nunca colocar arquivos do jogo no pacote nem no git; nada de conteúdo sexual; não mexer em nada online;
perguntar antes de fases grandes, downloads de ferramentas, publicar ou sobrescrever arquivos do jogo; `extracted/` fica fora do git.
Pukey Kiss, `T_SPECIALART_030`, `T_ENDING_060` e a abertura ficam com a Fam de propósito.

## Onde está
- Jogo: `C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK` (build Steam atual 27430232). Mod instalado em `...\Content\Paks\~mods\zTeto_P.{utoc,ucas,pak}`.
- Publicado: GitHub https://github.com/jonatasperaza/tetoMod (release **v0.10**) e Nexus https://www.nexusmods.com/drunkengoddessreflux/mods/98 (upload manual pelo usuário).
- Git local: commits até `78de705` + este handoff. A cópia limpa para o GitHub fica em `%TEMP%\claude\s\825645386107\scratchpad\export` (repo com remote `origin`); ela NUNCA leva `docs/renders/comparacao_fam_teto.jpg`.

## Como construir e instalar
```
python -I -u tools-src/pipeline/build.py --jobs 4 --igpu-jobs 1 --casa-jobs 1 --resume > build/vXX.log 2>&1
```
- `--resume` pula clipes cujos PNG em `build/frames/<clipe>/` são mais novos que `pipeline/manifest.json` e `render_clip.py`.
- Não editar `render_clip.py`/`manifest.json` com build rodando (só depois de `== pronto`).
- Instalar (só com o jogo fechado: `tasklist | grep PUKEY` vazio): copiar `build/out/zTeto_P.*` para `~mods` e conferir com `cmp`.
- Auditoria: `python -I tools-src/pipeline/audit.py` → hoje 245 trocados, 29 de propósito, 0 faltando.
- GPU: Blender usa a RTX 3050 via `VK_DRIVER_FILES` (já no build.py); servidor `casa` ajuda com `--casa-jobs`.

## Lançar versão
1. `python -I tools-src/pipeline/make_release.py 0.X` → `dist/TetoMod-0.X.zip`
2. Testar: `dist/TetoMod-0.X/tools/install.ps1 -OutDir <pasta>` e comparar hash com `build/out` (tem que ser igual).
3. `git ls-files | grep -v comparacao_fam_teto.jpg | tar cf - -T - | tar xf - -C <export>`; commit e push no export.
4. `gh release create v0.X dist/TetoMod-0.X.zip --repo jonatasperaza/tetoMod`
5. Perguntar ao usuário antes de publicar. Nexus: ele sobe o zip manualmente (tag "AI-Generated Content").

## Arte de IA (como funciona)
- Imagens finais em `build/ia/geradas/` (fora do git). O build usa IA quando existe: `painel_<tex>.png` (painéis), `<clipe>.png` (STAND/miniaturas), `ART_TRICK_*.png` (truques).
- Ferramentas: `ia_salvar.py <img> <painel> [ancora]` (painéis), `ia_still.py <img> <clipe> [ancora]` (miniaturas/truques), `ia_video.py <mp4> <clipe> [8 | a:b]` (vídeo de IA → quadros; `8` = loop com cruzamento, `a:b` = ação única reamostrada).
- Clipes de vídeo com IA ficam listados em `build/ia/video/clipes.txt` (a boca 3D vira transparente neles).
- Geração de imagem: `agy` (Gemini). Conta padrão (plano Plus) = `agy ...` direto; contas Pro do Maestri = `tools-src/pipeline/agy_conta.ps1 -Conta <GUID> -Pasta <pasta> -Prompt "<...>"`
  GUIDs: `0A32FE30-08B0-4285-A139-85B016016C0B`, `C4B37175-65FF-44BC-BFBB-550EACEFDA06`. Sempre `--dangerously-skip-permissions` numa pasta isolada (autorizado pelo usuário).
- **Vídeo**: o `agy` não gera vídeo. O usuário gera no app do Gemini (Veo) a partir de um quadro inicial e salva em Downloads; eu pego o `.mp4` mais novo e rodo `ia_video.py`.

## Em andamento AGORA (vídeos de IA no lugar do 3D)
- Feitos e no build: `T_FAM_STANDBY_A_TYPEA_01` (idle) e `T_FAM_DRINK_A_TYPEA_01` (beber). Build `build/v10b.log` instala sozinho ao terminar.
- Gerando quadros iniciais (pasta `build/ia/video/`):
  - `PEDIDO_IDLES.md` itens A–N → `idle_02.png` … `idle_15.png` (14 expressões; A–G na conta 0A32, H–N na C4B3).
  - `PEDIDO_BRINDE.md` → `brinde_inicio.png` (conta padrão).
- Status: prontos idle_02,03,04,05,06,09,10,11,12,13,14,15 + brinde_inicio + beber_inicio (conferidos). Faltam idle_07 e idle_08: as 3 contas agy estão sem cota de imagem (~7 dias); pedir ao usuário no app do Gemini.
- Próximo passo: conferir as imagens (mesmo tamanho/posição de `idle_inicio.png`, fundo verde, sem mecha branca), refazer as ruins, e pedir ao usuário os vídeos com `build/ia/video/PROMPTS_VIDEO.md`.
- Mapa idle → expressão da Fam: 02 confiante, 03 semicerrada convencida, 04 sombra/vazio, 05 olhos fechados sorrindo, 06 sonolenta, 07 surpresa "o", 08 entediada, 09 neutra, 10 sombra ameaçadora, 11 olhar de lado, 12 bêbada corada, 13 travessa, 14 choque olhos brancos, 15 rindo "> <". `MABATAKI` = piscar (usar idle_09).
- Lote seguinte (brinde/beber): `brinde_inicio.png` serve para CHEERS_A_TYPEA/B/Still e DRINK_B_TYPEA_01/02; `beber_inicio.png` para DRINK_A_TYPEA_02. Complexos (TYPEC caindo, DRINK_A_KEY, PUKE, RESULT, eventos) ficam por último.
- Ao ingerir vídeo de ação, copiar antes o MP4 3D de `build/stage/.../<clipe>.mp4` para prévia lado a lado.

## Pendências
- Testar sintaxe do instalador bilíngue (commit `78de705`) antes do próximo release.
- Lançar 1.0 quando o usuário aprovar; 2.0 = seletor de personagem; depois personagens de Doki Doki (ver memória).

