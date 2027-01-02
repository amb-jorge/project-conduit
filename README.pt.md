![Project Conduit: inFamous para PC](docs/img/banner.png)

# Project Conduit: inFamous para PC

**[Descarregar](https://github.com/amb-jorge/project-conduit/releases/latest)** · [Que cópias do jogo servem](#que-cópias-do-jogo-servem) · [Instalar](#instalar) ·
[Perguntas](#perguntas) · [O que há de novo](CHANGELOG.md) (em inglês) · [English](README.md)

**Joga inFamous no PC.** Uma versão não oficial (PC port) do primeiro **inFamous** (PS3, 2009) para Windows 10 e 11: nativa, sem emulador, mais rápida e mais bonita do que na consola, até 4K e com
muitas imagens por segundo. É montada no teu computador a partir da **tua cópia do jogo**: o programa do jogo traduzido para Windows, com muitas otimizações, uma imagem moderna que podes ligar
ou desligar, um lançador e um instalador.

![inFamous no PC: o lançador](docs/img/launcher.pt.png)

> **Aqui não há nada do jogo.** Nem código, nem texturas, nem sons, nem gravações, nem imagens do inFamous, neste repositório ou no instalador.
> Precisas da tua própria cópia do jogo de PS3: [vê quais servem](#que-cópias-do-jogo-servem). O que é montado leva código feito a partir da tua cópia: é para ti, não o partilhes.
>
> É um projeto de fãs, não oficial, sem ligação à Sony Interactive Entertainment nem à Sucker Punch Productions.

## Que cópias do jogo servem

O primeiro **inFamous**, do **disco** de PS3, sem a atualização do jogo. O código está na lombada da caixa, no disco e em `PS3_GAME\PARAM.SFO`.

| A tua cópia | Serve? | |
|---|---|---|
| Disco europeu, **BCES00220** | **Sim** | é com este que jogamos e testamos |
| Disco americano, **BCUS98119** | **Sim** | o ficheiro do programa é igual, byte por byte. O projeto começou com ele; a versão atual ainda não foi jogada com os outros ficheiros desse disco |
| Disco de outra região, a versão da PlayStation Store, *inFamous Collection* | Não se sabe | ninguém experimentou. O instalador compara o ficheiro do programa e pára, antes de montar seja o que for, se for outro |
| *inFamous 2*, *Festival of Blood*, *Second Son*, *First Light* | Não | são outros jogos |

Escolhe-a no instalador tal como a tens. O que ainda estiver cifrado é decifrado lá, sozinho:

| O que tens | |
|---|---|
| Um **`.iso`** do disco | escolhe-o. O instalador tira os ficheiros (mais 7 GB no disco) e não muda o `.iso` |
| Um `.iso` cifrado (1:1, ou "Redump") | igual, com a chave do disco ao lado: `inFamous.iso` e `inFamous.dkey` |
| Uma **pasta** com `PS3_GAME`, copiada do disco | escolhe-a. Se ainda não tiver o `EBOOT.elf`, ele é feito e acrescentado; nada mais muda na pasta |
| Um `.pkg`, ou `dev_hdd0\game\...` do RPCS3 ou de uma consola | esses não: são um descarregamento, uma atualização ou dados que o jogo lá copiou. É preciso o disco |

Para decifrar o programa do jogo, o instalador descarrega o [RPCS3](https://rpcs3.net) (36 MB) da página de quem o faz, usa-o só para isso e apaga-o. Mais pormenores, e
como copiar o teu disco (em inglês): [Your copy of the game](docs/BUILDING.md#your-copy-of-the-game). Não ajudamos a encontrar o jogo.

## O que acrescenta

- **Velocidade**: em média 341 imagens por segundo na cidade a 1440p, e 200 nos momentos mais lentos, com um Ryzen 9 5900X e uma RTX 3070. Limitado a 4 núcleos, 231 e 143. [Mais números](#desempenho).
  Como as versões anteriores lá chegaram: [docs/OPTIMIZATIONS.md](docs/OPTIMIZATIONS.md) (em inglês).
- **DLSS, XeSS e FSR**, com geração de frames (2x a 4x), em placas NVIDIA, Intel e AMD. São descarregados dos fabricantes, nunca vêm incluídos.
- **Dois aspetos Remaster**, num só botão: *Remaster*, com luz limpa e cores vivas, e *Remaster clássico*, mais quente e com a rua molhada. Relevo e brilho
  nos materiais, sombras do sol suaves, sem o véu da PS3, e texturas HD opcionais feitas no teu PC a partir do teu jogo.
- **Saltar cenas**: segura Círculo (B na Xbox, Esc no teclado).
- **Comandos sem programas extra**: DualShock 4, DualSense, Xbox e Switch Pro, por USB ou Bluetooth. Teclado e rato também.
- **Opções mais leves** para processadores fracos: menos detalhe ao longe, menos pessoas e carros. Desligadas de origem, mudam na hora.
- **Ecrãs**: de 720p a 4K, 16:10 a sério, frequências altas, consolas de mão.
- **Todas as línguas do teu disco**, escolhidas no lançador ou no jogo.
- **Atualizações no lançador**: avisa quando há uma versão nova e instala-a com uma escolha. As gravações e as definições ficam, e podes voltar atrás.
- **Um lançador no estilo do jogo**, com uma página que descarrega e verifica os componentes.
- **Nada sobre ti ou o teu PC é enviado.** Só se quiseres, depois de um teste de desempenho, o resultado segue para nós sem nomes, e vês primeiro cada valor: [o que é enviado](docs/SETTINGS.md#performance-test).

## Desempenho

Versão 0.3.6, *Extras > Teste de desempenho*: cinco cenas da cidade, aspeto *Original*, sem aumento de escala nem frames gerados, com um Ryzen 9 5900X e uma GeForce RTX 3070. Imagens por segundo, média e
1 % mais lento:

| | 0.3.6 | 0.3.4 |
|---|---|---|
| 1440p, os 12 núcleos | **341** / 200 | 198 / 99 |
| 4K, os 12 núcleos | **304** / 186 | |
| 1440p, limitado a 6 núcleos | **261** / 160 | |
| 1440p, limitado a 4 núcleos | **231** / 143 | 134 / 74 |
| 1440p, limitado a 2 núcleos (4 threads) | **130** / 74 | não acabou |
| 1440p, os 12 núcleos, sem AVX2 | **291** / 163 | precisava de AVX2 |

O teste não tem lutas. Em lutas na cidade, com o aspeto *Remaster*, texturas HD, o dobro da distância de detalhe, menos pessoas e XeSS Qualidade a 1440p, o mesmo PC faz cerca de 200, e 131 nos momentos
mais lentos. Um processador que só tenha 4 ou 2 núcleos costuma ser mais lento do que o nosso limitado a esses, por isso noutros PCs será diferente: o teste diz-te a que velocidade corre o teu.

## Instalar

Precisas do Windows 10 ou 11 (64 bits), de uma placa com Direct3D 12, de um processador de 64 bits com SSE4.1 (Intel desde 2008, AMD desde 2011; com AVX2 é mais rápido, mas não é preciso), de 6 GB no disco (14 GB se o
jogo vier de um `.iso`) e da [tua cópia do jogo](#que-cópias-do-jogo-servem).

1. Descarrega o `Project-Conduit-Setup.exe` da [página Releases](https://github.com/amb-jorge/project-conduit/releases/latest) e abre-o. O Windows pode avisar que o autor é desconhecido: o programa não está assinado.
2. Em "Language of these menus" podes pôr o instalador em português.
3. Escolhe o teu jogo, um `.iso` ou uma pasta, e onde instalar. Se não servir, ele diz logo aqui.
4. Carrega em **Instalar**. Se faltarem o Git, o Python ou as ferramentas de C++, o instalador vai buscá-los sozinho (200 MB, das páginas oficiais) e pergunta se são só
   para agora ou para ficar. Só para agora: são apagados no fim, e a próxima atualização volta a descarregá-los. Nada é instalado no Windows.
5. Ao fim de 5 a 45 minutos, abre o jogo pelo atalho.

Ou sem instalador:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous.iso"
```

As versões seguintes chegam pelo lançador: *Extras > Atualizações*.

O jogo e o lançador começam em **inglês** e com o aspeto **Original**. Mudas a língua do jogo e a do lançador em *Settings > Language*, e o aspeto em *Settings > Graphics > Look* ou, no jogo, em *Pausa > Definições*.

**Testado num só PC**: Ryzen 9 5900X e GeForce RTX 3070, na cidade, na ponte e em algumas missões da primeira ilha. Portáteis, placas integradas, consolas de mão e placas AMD
ainda não foram experimentados com esta versão. O resto do que falta testar: [State](README.md#state) (em inglês).

Os outros documentos estão em inglês: ver a lista no [README](README.md#documents). O que há de novo: [CHANGELOG](CHANGELOG.md).

## Perguntas

**O inFamous existe para PC?** Oficialmente não: que saibamos, só saiu para a PlayStation 3. Este projeto faz uma versão para Windows a partir do jogo de PS3 que tu tens.

**Isto é um emulador?** Não. Um emulador, como o RPCS3, corre o jogo de PS3 tal como é, imitando a consola. Aqui o programa do jogo é traduzido uma vez, no teu PC, para um programa de Windows que corre
sozinho com Direct3D 12.

**Posso descarregar aqui o inFamous para PC?** Podes descarregar o instalador, que é grátis. O jogo não vem nele: precisas da tua cópia, do disco de PS3.

**Corre no meu PC?** Precisas do Windows 10 ou 11, de uma placa com Direct3D 12 e de um processador de 64 bits com SSE4.1. Não é preciso AVX2. O teste de desempenho do lançador diz-te a que velocidade corre.

**Funciona com inFamous 2, Festival of Blood, Second Son ou First Light?** Não, só com o primeiro inFamous.

## Créditos

O código de base que o instalador descarrega é o [inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn), feito com o [ps3recomp](https://github.com/sp00nznet/ps3recomp). Este é um projeto à parte, sem
ligação a nenhum dos dois: os problemas deste são para aqui. Licenças: [THIRD-PARTY](THIRD-PARTY.md).
