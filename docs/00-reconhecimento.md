# Fase 0: Reconhecimento

Data: 2026-12-16. Pasta: `C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK`
Steam app ID 4150720, depot 4150721, build ID `27263398` (se o jogo atualizar, o mod pode quebrar).

## Engine

**Unreal Engine 5.8** (`++UE5+Release-5.8-CL-5890205`, string no executável Shipping).

| Item | Resultado |
|---|---|
| Executável | `PUKEY_GODDESS_SHOT_TRICK/Binaries/Win64/PUKEY_GODDESS_SHOT_TRICK-Win64-Shipping.exe` (151 MB) |
| Empacotamento | IoStore: `PUKEY_GODDESS_SHOT_TRICK-Windows.pak` (592 MB) + `.ucas` (390 MB) + `.utoc` (5970 entradas) e `global.ucas/.utoc` |
| Versão do pak | 12, compressão **Oodle** |
| Criptografia | **Nenhuma**: índice do pak não criptografado, GUID de chave zerado, `.utoc` sem flag Encrypted (flags = Compressed + Indexed) |
| Assinatura de pak | **Nenhuma**: não há arquivos `.sig` |
| Total instalado | 1,1 GB |

## Online, DRM e anticheat

| Item | Resultado |
|---|---|
| Anticheat (EasyAntiCheat, BattlEye) | Não encontrado |
| Denuvo | Não encontrado |
| SteamStub (DRM da Steam) | Não encontrado (sem seção `.bind` no executável) |
| Steamworks | Sim: `steam_api64.dll` (SDK v164) e `OnlineSubsystemSteam` |
| Conquistas e leaderboards | Há strings `Achievement` (71) e `Leaderboard` (32) no executável. Podem ser só da interface genérica do OnlineSubsystem; confirmo na fase 1 lendo os configs dentro do pak. **O mod não vai tocar nisso.** |
| Recursos na Steam | **Steam Achievements: sim.** Steam Cloud: sim. Leaderboards e multiplayer: não. Sem aviso de DRM de terceiros nem de conta externa |

## Página da Steam e EULA (lida em 2026-12-16 via `store.steampowered.com/api/appdetails?appids=4150720`)

- Nome na loja em inglês: *Drunken Goddess Reflux*. Desenvolvedoras: Alliance Arts e WHO YOU. Lançamento: 8 de dezembro de 2026. Classificação DEJUS 12.
- A personagem central é a demônia "Femme Soule", no bar Pandemonium. O texto da loja é flertante, mas não declara conteúdo sexual. O único aviso de conteúdo é sobre álcool e vômito.
- **EULA: a loja não lista EULA próprio.** Vale só o Acordo de Assinatura da Steam. Não achei nenhuma cláusula que proíba mods.
- Conquistas existem. O mod não altera conquistas, stats nem saves na nuvem, e o pak de mod não toca no Steamworks.

## Decisões de disco (2026-12-16)

- Não existe D:. O X: é um drive de rede (`\\server\Servidor`, WinFsp).
- `extracted/` fica em `C:\Users\User\dev\pessoal\tetoMod\extracted\` (no `.gitignore`).
- UE 5.8 vai no C: com instalação mínima (só Win64, sem símbolos de debug). Antes, limpeza segura dos itens 1 a 3. Rocket League: o Jonatas decide.

## Hashes de referência (SHA-256, estado original)

```
40c9c3bb050cf4eaf2c863e80603dae1b67347465b276fccf5de6bcacef17412  Content/Paks/global.ucas
df13f8e852adcf1deefc024e1507c7e576e9f81c246750a4428d9696ff2d6ada  Content/Paks/global.utoc
ca7d011bf31c0a6f2dbc0bf3ceec4f860f0b932edf7d51c80855aa8f20b9090d  Content/Paks/PUKEY_GODDESS_SHOT_TRICK-Windows.pak
fdfec74b607ebe003a5fb0a2b02e4a540f3f6fb59353af36120ddcb2974dd293  Content/Paks/PUKEY_GODDESS_SHOT_TRICK-Windows.ucas
00c693216ea657fa7c85bc3e63359ff469732ec37c39747533037f641e71d212  Content/Paks/PUKEY_GODDESS_SHOT_TRICK-Windows.utoc
aae6cb98ba6a8cc109ca9708174995a997b34c9e2d7ad2c29d2068f2975ae1b7  Binaries/Win64/PUKEY_GODDESS_SHOT_TRICK-Win64-Shipping.exe
c489b6bd4dd2be18d4f8778e3f86caa7672ec8a206c9a54228b3bb60e2923f76  Binaries/Win64/tbb12.dll
aca208101bba1e440e6fae6580eedd45508ec405c9674063baf7ca23d29316bd  Binaries/Win64/tbbmalloc.dll
```
(caminhos relativos a `PUKEY_GODDESS_SHOT_TRICK/`)

## Método recomendado: pak de mod, sem editar arquivos do jogo

O pak não é criptografado nem assinado, então o caminho padrão funciona: um pak de mod que a engine carrega por cima do original.

- **Instalação:** colocar o trio `zTeto_P.pak` + `zTeto_P.utoc` + `zTeto_P.ucas` em `Content/Paks/~mods/`. O sufixo `_P` dá prioridade sobre o pak original. **Nenhum arquivo do jogo é sobrescrito**; desinstalar é apagar a pasta `~mods`.
- **Fase 1, extração para estudo:** **FModel** (lê UE 5.x IoStore com Oodle). Como jogos UE5 costumam usar propriedades sem versão, talvez seja preciso um arquivo de mappings (`.usmap`). Ele é gerado com uma ferramenta que injeta uma DLL no jogo rodando (Dumper-7 ou UE4SS). Isso conta como "loader" e eu peço sua autorização antes, se for necessário.
- **Fase 3, cozinhar o mod:** **Unreal Editor 5.8** (Epic Games Launcher, cerca de 60 GB), com um projeto vazio chamado exatamente `PUKEY_GODDESS_SHOT_TRICK`. Os assets da Teto ficam nos **mesmos caminhos** dos assets da demônia. Cozinho com IoStore e gero o trio `_P`. Alternativa para empacotar: `retoc`.
- **Fase 2, Blender:** retargetar ou reskinnar a Teto no esqueleto da demônia (definido na fase 1).

Riscos:
1. UE 5.8 é recente: FModel e retoc podem ainda não suportar bem. Se não suportarem, testo primeiro e te aviso antes de qualquer alternativa.
2. Um mod que substitui um asset inteiro (mesh, AnimBP) precisa casar exatamente com o original; se o jogo atualizar, é preciso recozinhar.
3. O espaço em disco do C: é pouco. Sugestão: instalar o UE 5.8 em outro disco e deixar `extracted/` fora do C: se possível.

## Mudanças feitas no projeto

- `kasane-teto-psp-with-bones/` renomeada para `teto/`.
- Criados `docs/`, `backup/` e `.gitignore` (`extracted/` e as cópias em `backup/` ficam fora do git).
- Nenhum arquivo do jogo foi alterado; só listado, lido e hasheado.
