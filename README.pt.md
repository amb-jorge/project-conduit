![Project Conduit](docs/img/banner.png)

# Project Conduit

[English](README.md)

Uma versão de **inFamous** (PS3, 2009) para PC, mais rápida e mais bonita, montada no teu computador a partir da **tua cópia do jogo**. Parte do
[inFAMOUSreborn](https://github.com/whompay/inFAMOUSreborn), uma recompilação estática do jogo, e junta-lhe muitas otimizações, uma imagem moderna
que podes ligar ou desligar, um lançador e um instalador.

![O lançador](docs/img/launcher.pt.png)

> **Aqui não há nada do jogo.** Nem código, nem texturas, nem sons, nem gravações, nem imagens do inFamous, neste repositório ou no instalador.
> Precisas de uma cópia legal do jogo de PS3 (BCES00220 ou BCUS98119). O que é montado leva código feito a partir da tua cópia: é para ti, não o partilhes.
>
> É um projeto de fãs, não oficial, sem ligação à Sony Interactive Entertainment nem à Sucker Punch Productions.

## O que acrescenta

- **Velocidade**: todas as mudanças, com números, estão em [docs/OPTIMIZATIONS.md](docs/OPTIMIZATIONS.md) (em inglês). Os números são de motores
  com gravações dos nossos jogos, que não se podem partilhar. O que montares é um pouco mais lento: parte da
  diferença recupera-se com [a tua gravação](docs/BUILDING.md#more-speed-a-profile-from-your-own-pc).
- **DLSS, XeSS e FSR**, com geração de frames (2x a 4x), em placas NVIDIA, Intel e AMD. São descarregados dos fabricantes, nunca vêm incluídos.
- **Aspeto Remaster** num só botão: luz e cores novas, ruas molhadas, relevo e brilho nos materiais, sombras do sol suaves, sem o véu da PS3, e
  texturas HD opcionais feitas no teu PC a partir do teu jogo.
- **Comandos sem programas extra**: DualShock 4, DualSense, Xbox e Switch Pro, por USB ou Bluetooth. Teclado e rato também.
- **Opções mais leves** para processadores fracos: menos detalhe ao longe, menos pessoas e carros. Desligadas de origem, mudam na hora.
- **Ecrãs**: de 720p a 4K, 16:10 a sério, frequências altas, consolas de mão.
- **Todas as línguas do teu disco**, escolhidas no lançador ou no jogo.
- **Atualizações no lançador**: avisa quando há uma versão nova e instala-a com uma escolha. As gravações e as definições ficam, e podes voltar atrás.
- **Um lançador no estilo do jogo**, com uma página que descarrega e verifica os componentes.

## Instalar

Precisas do Windows 10 ou 11 (64 bits), de uma placa com Direct3D 12, de um processador com AVX2, de 5 GB no disco e da tua cópia
do jogo com o `EBOOT.elf` decifrado ([como o obter](docs/BUILDING.md#your-copy-of-the-game)).

1. Descarrega o `Project-Conduit-Setup.exe` da página Releases e abre-o. O Windows pode avisar que o autor é desconhecido: o programa não está assinado.
2. Em "Language of these menus" podes pôr o instalador em português.
3. Escolhe a pasta do teu jogo e onde instalar.
4. Carrega em **Instalar**. Se faltarem ferramentas neste PC, ele diz como as obter.
5. Ao fim de 5 a 45 minutos, abre o jogo pelo atalho.

Ou sem instalador:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous"
```

As versões seguintes chegam pelo lançador: *Extras > Atualizações*.

O jogo e o lançador começam em **inglês** e com o aspeto **Original**. Mudas a língua do jogo em *Graphics > Game Language*, a do lançador em *Language of
these menus* e o aspeto em *Graphics > Detail > Look* ou, no jogo, em *Pausa > Definições*.

Os outros documentos estão em inglês: ver a lista no [README](README.md#documents). O que há de novo: [CHANGELOG](CHANGELOG.md).
