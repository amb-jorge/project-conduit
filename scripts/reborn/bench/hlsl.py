# compile every entry of rsx_look.c's shader text with fxc: errors before running the game
import re,subprocess,glob,sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
t=open(ROOT + r"\reborn\ps3recomp\libs\video\rsx_look.c",encoding="utf-8").read(); a=t.index("static const char s_hlsl[] ="); b=t.index(";\n\n",a); s=t[a+27:b]
s=re.sub(r"/\*.*?\*/","",s,flags=re.S); out="".join(m.encode().decode("unicode_escape") for m in re.findall(r'"((?:[^"\\]|\\.)*)"',s))
p=ROOT + r"\scripts\reborn\bench\look.hlsl"; open(p,"w").write(out)
fxc=sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\fxc.exe"))[-1]
for e in re.search(r'fn\[K_N\] = \{ (.*?) \}',t).group(1).replace('"','').split(", "):
    r=subprocess.run([fxc,"/nologo","/T","cs_5_0","/E",e,"/O3",p],capture_output=True,text=True); n=re.search(r"Approximately (\d+) instruction",r.stdout); print(e,r.returncode,n and n.group(1),r.stderr[:600])
