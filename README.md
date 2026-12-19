# Mod Teto para PUKEY GODDESS SHOT TRICK

Mod **não oficial, pessoal e gratuito** que troca a demônia Femme (Fam) pela Kasane Teto em 58 vídeos (partida, eventos e artes de final), nos flipbooks, nas ilustrações do salão, nos cut-ins dos truques, nas miniaturas da galeria de finais e na boca dos diálogos, com traço preto estilo desenho.

## Instalar (jogadores)

1. Baixe o `TetoMod-x.y.zip` em [Releases](../../releases) e extraia.
2. Feche o jogo e dê dois cliques em `instalar.bat` (~1 minuto).
3. Abra o jogo.

Para atualizar depois: `atualizar.bat` (baixa e instala a versão mais nova daqui). Para remover: `desinstalar.bat`. Nenhum arquivo do jogo é modificado: o mod fica só em `Content\Paks\~mods\zTeto_P.*`. Conquistas e partes online não são tocadas.

O pacote **não contém arquivos do jogo**: o instalador lê a sua cópia do jogo, troca só os pixels e a posição da boca, e grava o mod. Feito para o build 27263398 da Steam; se o jogo atualizar, rode o instalador de novo.

## Como é feito

- A Teto 3D é renderizada como 2D no Blender (toon + contorno), quadro a quadro, conforme `pipeline/manifest.json` (pose, expressões por shape keys, duração).
- `tools-src/pipeline/build.py` renderiza, faz o encode dos MP4 no formato do jogo, injeta as texturas nos chunks IoStore e monta o trio `zTeto_P` (`.utoc`/`.ucas`/`.pak`).
- `tools-src/pipeline/make_release.py` gera o pacote para jogadores, sem nenhum dado do jogo.
- Documentação de cada fase em `docs/`.

Fica com a personagem original de propósito: o truque Pukey Kiss, a arte especial 030 e a miniatura dela, e a abertura animada (música e créditos originais). Vozes e textos são os originais.

## Créditos

- Kasane Teto © TWINDRILL
- Modelo: "Kasane Teto PSP (With Bones)" por zHairezt (Sketchfab, CC BY 4.0), em `teto/`
- Jogo: PUKEY GODDESS SHOT TRICK © WHO YOU / Alliance Arts. Mod não oficial, sem ligação com os autores.
- [retoc](https://github.com/trumank/retoc) (MIT) e [repak](https://github.com/trumank/repak) (MIT/Apache-2.0); [CUE4Parse](https://github.com/FabianFG/CUE4Parse) (Apache-2.0).

Uso não comercial.

## Licença

Código e documentação: [MIT](LICENSE). Personagem, modelo 3D e jogo ficam fora da MIT e seguem os direitos de seus donos (detalhes no LICENSE).
