# Auditoria de correções: `port/` (A) e ramo do Noah (C) contra a base `reborn/` (B)

2026-12-24. Feita a ler o código dos três lados e com o que já havia em disco: a captura `rsxcap/frame_100` (cidade, 7686 operações),
148 shaders distintos do `port/`, os registos de ~150 corridas da base nova e o EBOOT. **O jogo não foi corrido**: nada disto está
confirmado à vista nem medido. A e C são MIT; na base nova só o ps3recomp que traz dentro o é, o inFAMOUSreborn não tem licença. O RPCS3 (GPL) só foi lido para saber o comportamento.

A = `port/` + `ps3recomp/`; B = `reborn/`; C = `NoahBPeterson/ps3recomp`, ramo `infamous/rebase-v0.13.0`.
A captura corta o microcódigo aos 1024 bytes, por isso as contagens de programas são mínimos (a dos registos R/H usou o HLSL inteiro).
Os testes de conformidade de C (`t_*`) são programas de PS3 e não correm contra B em separado: comparei o comportamento que descrevem.
Números de linha do dia da auditoria. BE = `rsx_d3d12_backend.c`, FP = `rsx_fp_decompiler.c`, os dois em `reborn/ps3recomp/libs/video/`.

## 1. Imagem

| Origem | O quê | Estado em B | Prova |
|---|---|---|---|
| C, A | Y16_X16 (0x95): ordem dos dois canais | faltava → implementado | `rsx_texture_layout.c:356`. A água lê a normal em (A, G). B dava o mesmo canal aos dois. Com (segundo, primeiro) a textura não tem rotacional, como um mapa de declives (correlação 0,89; ao contrário 0,57). Só fica certo se o jogo ligar o bit de ordem do CONTROL1: o registo `[TEX95]` diz |
| C | Y16_X16 em 16 bits | faltava (8 bits) → implementado | `rsx_texture_layout.c:16`. As ondas ocupam ±0,07 da gama: 5 a 9 degraus em 8 bits. O teste do próprio B (`test_texture_layout.c`) tinha 5 falhas e agora passa |
| A, C | Modificadores de precisão das fontes (o "saturate" do N·L) | faltava; só um caso remendado à mão (`SUN_NDL_CLAMP`) → implementado | FP:349. Pelo menos 9 programas da captura (luzes locais, água, vidro e folhagem) multiplicam a luz por um N·L que tem de ser cortado em 0 |
| A | COL0/COL1 lidos entre 0 e 1; gama fp16 no destino | faltava → implementado | FP:349. Pelo menos 21 programas leem COL0. O corte fp16 só entra em RCP, RSQ, DIV, EX2 e POW, para não encarecer os outros |
| A, C | `perspective_corr` (texcoord × 1/w) | faltava → implementado, sem efeito esperado | FP:358. Nas leituras marcadas que vi a escala cancela-se (normalizações e divisões); onde cancela na própria instrução o fator nem é emitido |
| C | Remap com sinal: (byte−128)/127 | diferente (2x−1) → implementado | BE:4474. O byte 128 passa a dar 0 em vez de 0,004. Mesmo custo |
| (nova) | Scissor do jogo | faltava: lido e nunca usado → implementado | BE:646. O jogo usa um retângulo por cascata de sombra (911×667, 911×594 e 912×628 num mapa de 1024×1024). A e C respeitam-no |
| C | ZMIN_MAX_CONTROL: corte perto/longe | faltava: nunca cortava → implementado | BE:694 e 5112. O registo aparece nos registos de B como ignorado (`0x1D78 = 1`). Segundo C, as cascatas usam 0x10 (sem corte): essas ficam como estavam |
| A, C | Janela de SET_TRANSFORM_CONSTANT: 32 palavras, não 64 | faltava → implementado | `rsx_commands.c:34`. O jogo escreve 0x1FD8, 0x1FCC e 0x1FF0, que B guardava como constantes c[load+13].z, c[load+12].w, c[load+15].x. No traço que há (menus) nenhuma estava em uso no momento do desenho |
| A, C | Componentes em falta num array de vértices: (0,0,0,1) | diferente (valor do último desenho imediato) → implementado | BE:12581, `rsx_vertex_fetch.c`. Sem caso visto |
| C | Localização MAIN explícita: tabela de E/S primeiro | diferente → implementado | `cellGcmSys.c:3447`. Sem conflito na captura (páginas 0x083 e 0x084 só MAIN) |
| A, C | Origem do NV3089 em 12.4 | faltava → implementado | `cellGcmSys.c:919`. Não vi o jogo usar NV3089 |
| C | Registos R e H são a mesma memória (`uint4 ru[]`) | faltava → não relevante | 0 de 220 programas leem um registo pela outra vista, fora cópias sobre si próprios. O erro dos peões amarelos de C vinha da emulação dele, que B não tem |
| C | Constante de mistura (BLEND_COLOR) | faltava (nunca chama `OMSetBlendFactor`) → não relevante | nenhum fator constante na captura nem em 10 capturas antigas |
| C | Polygon offset; origem do WPOS (SHADER_WINDOW); limpezas com máscara de cor parcial | faltava → não relevante | registos 0x0A60–68 nunca escritos; nenhum programa lê WPOS; todas as limpezas de cor usam 0xF0 |
| A, C | `_bx2` por instrução; texturas 3D; TC8/TC9 | faltava → não relevante | 0 programas |
| C | B8 com o remap do jogo | diferente (canal único em RGBA) → não relevante | todos os B8 vistos usam 0xAAFF, que dá o mesmo |
| C | X16 (0x94) | faltava → não relevante | nenhuma textura vista |
| A, C | FACING | já tem | FP:398 |
| A, C | Máscaras e mistura por alvo MRT | já tem | BE:4540 |
| C | ADD_SIGNED em duas passagens | já tem | BE:4073, 3632 |
| A, C | Sombras: texel FUNC ref, PCF 2×2 | já tem, mais correção de plano | BE:4344 |
| A, C | Z24S8 lido como cor, com o stencil em B | já tem | BE:8430 |
| C | Cópia de profundidade refeita após escrita | já tem | BE:10638 |
| C | Quem escreveu por último, cor ou profundidade | já tem, por outra regra | BE:10139 |
| A, C | Exportação de profundidade; NRM de zero; DIVSQ; LIF; TXB/TXL; IFE/LOOP | já tem | FP:538, 762, 753, 777 |
| A | Limites de profundidade, alpha test, stencil de duas faces | já tem | BE:3617, 3657, 3594 |
| A, C | Cubos (faces a 128 bytes), mips, aniso, cor da borda, CMP | já tem | `rsx_texture_layout.c:161`, BE:799, 828 |
| A | Borda a escala alta | já tem, só para os planos de vídeo | BE:15977 |
| C | SPU: corte de triângulos à escala interna | já tem, na memória do jogo | BE:11636 |
| A, C | Gama sRGB; alpha-to-coverage; nevoeiro fixo | já tem / nunca usado pelo jogo | os registos não mostram nenhum |

## 2. Runtime

| Origem | O quê | Estado em B | Prova |
|---|---|---|---|
| A | CTR da PPU em 64 bits | faltava → **preparado, falta aplicar** (`patch_ctr64.py`) | `func_0055BAB0` (tarefas de som) guarda `0x2000 << 32` no CTR e B perde-o. No `port/` foi o que calava o som do jogo. Nos registos de B a saída de som não é silêncio, por isso o efeito audível aqui está por ouvir |
| C | Variável escrita em cada syscall numa linha de cache só dela | faltava → implementado | `ppu_loader.cpp:3786`. No mapa do exe, `g_sc_inflight[0..7]` está na linha de `g_ab_mask`, lida em cada escrita de canal SPU |
| C | Flags do cellFsOpen em octal | faltava → implementado | `ppu_fs.cpp:71`. O_TRUNC era lido como "criar" e O_APPEND como "truncar" |
| C | Vírgula flutuante SPU com arredondamento para zero | já tem | `spu_channels.c:444`, `spu_helpers_vec.h` |
| C | Canais MFC em linha, DMA rápido, despacho indireto, filtro de overlays | já tem | v98f/v182b, v102, v156 |
| C | Lock por linha, GETLLAR repetido, não reescrever linha marcada | já tem | `spu_coherency.c` (v32d, v215, v221A) |
| C | sys_lwcond real, temporizador de alta resolução, 64 lugares de reserva | já tem (256 lugares) | `ppu_sysprx.cpp`, `sys_timer.c:258`, `spu_coherency.c:151` |
| C | Correções do interpretador SPU (ilh, mpyhha, bisl, lqa) | já tem | `spu_interp.c`, `spu_channels.c:3127` |
| A, C | Bit `signalled` de uma task sob lock | diferente (sombra + rede de segurança) | `spu_workload.c`. O jogo não importa `cellSpursSendSignal` |
| A, C | Pilha de um job da job chain | faltava → não relevante | o jogo não importa job chains |
| C | Lock no anel de PUTs das SPUs | faltava → não feito | um lock em cada PUT; o anel só serve para recuperar o FIFO |
| C | Fila de comandos de utilizador do GCM | diferente → não feito | sem indício de uso |
| C | `vcmpequb.` / `vcmpequh.` em CR6; NaN do fsqrt | faltava → não relevante | 0 formas com ponto no EBOOT; só muda o sinal do NaN |
| C | `-ffp-contract=off` no clang-cl | o compilador ignora a opção em 151 ficheiros → não mexer | o `fi` do interpretador precisa de ser fundido, como nas SPUs levantadas |

## 3. Interruptores (0 = como estava, salvo indicação)

`FP_PREC`, `FP_PERSP`, `TEX_BIAS_EXACT`, `TEX95_LANES`, `TEX95_RGBA8=1` (volta aos 8 bits), `GUEST_SCISSOR`, `DEPTH_CLIP`,
`RSX_TC_WINDOW=64` (volta às 64 palavras), `VTX_ARRAY_DEF`, `GCM_MAIN_IO_FIRST`, `NV3089_ORIGIN`, `FS_OPEN_FLAGS`, `PPU_CTR64`.
O alinhamento de `g_sc_inflight` não tem interruptor: só muda o sítio na memória.

## 4. O que ver no jogo

| Onde | O que deve mudar | Interruptor |
|---|---|---|
| Água da baía, de perto e com sol rasante | ondas em duas direções, sem degraus; antes a inclinação era sempre na diagonal | `TEX95_LANES`, `TEX95_RGBA8` |
| Paredes e chão junto a candeeiros; vidros e folhagem de costas para o sol | sem manchas escuras no lado oposto à luz | `FP_PREC` |
| Câmara encostada a uma parede ou poste; horizonte | o que fica à frente do plano próximo desaparece em vez de tapar o ecrã; nada pintado sobre o céu para lá do plano distante | `DEPTH_CLIP` |
| Sombras do sol, sobretudo nos limites entre cascatas | iguais; se faltarem sombras, desligar | `GUEST_SCISSOR` |
| Mapa, menus com listas, minimapa | iguais, ou texto cortado onde o jogo o corta | `GUEST_SCISSOR` |
| Efeitos sonoros e ambiente (depois de `patch_ctr64.py`) | ouvir com 0 e com 1; `AUDIO_WAV=<ficheiro>` grava | `PPU_CTR64` |

## 5. Antes de distribuir

- O texto HLSL de muitos programas mudou: a cache de shaders fornecida deixa de servir para eles e tem de ser gerada de novo.
- Os contadores PGO das funções quentes do desenho continuam válidos (verificado com `-Wbackend-plugin`). Perderam-se os de
  `rsx_state_init`, `nv3089_blit` e `cellGcmResolveLocated`.
- `python src/patch_ctr64.py` altera os `ppu_recomp_*.cpp` gerados (35 funções); repetir depois de `prepare_reborn.py`.
