from PIL import Image, ImageDraw
import os
src=Image.open("icon.png").convert("RGBA")
bgc=src.getpixel((4,4))[:3]
res="android/app/src/main/res"
leg={"mdpi":48,"hdpi":72,"xhdpi":96,"xxhdpi":144,"xxxhdpi":192}
for dn,s in leg.items():
    d=f"{res}/mipmap-{dn}"; os.makedirs(d,exist_ok=True)
    a=src.resize((s,s),Image.LANCZOS); a.save(f"{d}/ic_launcher.png")
    m=Image.new("L",(s*4,s*4),0); ImageDraw.Draw(m).ellipse([0,0,s*4-1,s*4-1],fill=255)
    m=m.resize((s,s),Image.LANCZOS); r=Image.new("RGBA",(s,s),(0,0,0,0)); r.paste(a,(0,0),m); r.save(f"{d}/ic_launcher_round.png")
    fs=round(s*108/48); src.resize((fs,fs),Image.LANCZOS).save(f"{d}/ic_launcher_foreground.png")
os.makedirs(f"{res}/mipmap-anydpi-v26",exist_ok=True)
xml='<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n<background android:drawable="@color/stockiq_icon_bg"/>\n<foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n'
for n in ("ic_launcher.xml","ic_launcher_round.xml"):
    open(f"{res}/mipmap-anydpi-v26/{n}","w").write(xml)
os.makedirs(f"{res}/values",exist_ok=True)
open(f"{res}/values/stockiq_icon_bg.xml","w").write('<?xml version="1.0" encoding="utf-8"?>\n<resources><color name="stockiq_icon_bg">#%02X%02X%02X</color></resources>\n'%bgc)
print("icons ok",bgc)
