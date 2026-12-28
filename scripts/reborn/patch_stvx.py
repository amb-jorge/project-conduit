r"""patch_stvx.py [--undo]: recompiled/ppu_recomp.h, the inline stvx: the rare path gets a copy of its own. Without it the address of the vector leaves the function,
so every one of the 44 000 vector stores of the translated game goes through the stack first (4.8 % of the main thread at the bridge). After prepare_reborn.py."""
import os,sys
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","reborn","infamous-recomp","recompiled","ppu_recomp.h")
A="    PPU_SLOW_STVX(ea, src);\n"; B="    { unsigned char tmp[16]; memcpy(tmp, src, 16); PPU_SLOW_STVX(ea, tmp); }   /* Ronda 23: a copy of its own: src itself then never has its address taken, and the vector stays in a register on the fast path */\n"
t=open(P,encoding="utf-8",newline="").read(); c="\r\n" in t; t=t.replace("\r\n","\n"); a,b=(B,A) if "--undo" in sys.argv else (A,B)
if b in t: print("already so")
else:
    assert t.count(a)==1,"the inline stvx is not where it was"; t=t.replace(a,b); open(P,"w",encoding="utf-8",newline="").write(t.replace("\n","\r\n") if c else t); print("done")
