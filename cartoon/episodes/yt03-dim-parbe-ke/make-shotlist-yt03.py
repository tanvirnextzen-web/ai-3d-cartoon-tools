#!/usr/bin/env python3
"""yt03 shot-list generator: placeholder timing, drop-in per-line WAV names."""
import json, os
EP=os.path.dirname(os.path.abspath(__file__))
shots=[]; t=0.0; idx=0
def A(img,x,y=650,h=450,anim="idle",emotion="idle",speaking=False,flip=0):
    d=dict(img=img,x=x,y=y,h=h,anim=anim,emotion=emotion,speaking=speaking,flip=flip)
    name=img.split("-")[0]
    if name!="mini" and emotion in ("idle","happy","angry","shocked","confused","laughing"):
        d["expressionImg"]=f"expressions/{name}-{emotion}.png"
    return d
def P(img,x,y,h,layer="mid",anim=None):
    d=dict(img=f"props/{img}.png",x=x,y=y,h=h,layer=layer)
    if anim: d["anim"]=anim
    return d
def S(dur,actors,props=None,fx=None,camera=None,hook=None,sfx=None,dialogue=None):
    global t
    shots.append(dict(bg="bg-uthan-new",actors=actors,props=props or [],fx=fx or [],
        camera=camera or {"preset":"wide"},hook=hook,sfx=sfx or [],dialogue=dialogue,
        dur=round(dur,3),start=round(t,3)))
    t+=dur
def D(speaker,file,text,actors,**kw):
    global idx
    dur=max(2.2,len(text)/11.0)+0.7
    S(dur,actors,dialogue=dict(speaker=speaker,text=text,files=[file],dur=round(dur-0.35,3),index=idx),**kw)
    idx+=1

BAT=P("prop-cricket-bat",460,650,200); STUMP=P("prop-stumps",300,650,170)
# intro+hook
S(2.4,[A("arif-front",470,anim="wave"),A("puchu-front",760,h=330,anim="kabil"),A("mini-front",980,h=220,anim="hop")],
  fx=["sparkle"],hook="পুচুর উল্টা বুঝ",camera={"zoomFrom":1.15,"zoomTo":1.0,"cx":640,"cy":360},
  sfx=[{"file":"sparkle.wav","at":0.2,"vol":0.5},{"file":"pop.wav","at":0.6,"vol":0.6}])
S(1.4,[A("rasel-front",880,h=480,anim="fist",emotion="laughing"),A("arif-front",380,anim="shake",emotion="shocked"),A("puchu-front",150,h=300,emotion="shocked")],
  props=[BAT,STUMP,P("prop-red-ball",820,430,70)],fx=["speed"],hook="আরিফ কি সত্যিই ডিম পাড়বে?!",
  camera={"zoomFrom":1.0,"zoomTo":1.45,"cx":760,"cy":330},sfx=[{"file":"whoosh.wav","at":0.1,"vol":0.7}])
D("rasel","rasel-1.wav","আরিফ, আজকে তুই এক রানও করতে পারবি না! বড় একটা ডিম পাড়বি!",
  [A("rasel-front",880,h=480,anim="talk",emotion="laughing",speaking=True),A("arif-front",380,anim="shake",emotion="shocked"),A("puchu-front",150,h=300,emotion="shocked")],
  props=[BAT,STUMP],hook="আরিফ কি সত্যিই ডিম পাড়বে?!",camera={"preset":"medium","cx":700,"cy":340})
D("puchu","puchu-1.wav","অ্যাঁ?! আরিফ বড় ডিম পাড়বে?! ওটা ভেজে খেলে তো দারুণ মজা হবে!",
  [A("puchu-front",640,h=360,anim="talk",emotion="happy",speaking=True),A("arif-front",300,emotion="confused")],
  props=[P("prop-white-ball",760,300,110,anim="float")],fx=["sparkle"],camera={"preset":"closeup","cx":640,"cy":380},
  sfx=[{"file":"sparkle.wav","at":0.3,"vol":0.5}])
# setup
D("arif","arif-1.wav","এই পুচু! তুই আমার পেছনে কী খুঁজছিস? যা, ফিল্ডিং কর গিয়ে!",
  [A("arif-front",480,anim="talk",emotion="confused",speaking=True),A("puchu-front",330,h=300,anim="crouch",emotion="happy"),A("rasel-front",980,h=460,anim="fist")],
  props=[BAT,STUMP],camera={"preset":"medium","cx":520,"cy":350})
D("puchu","puchu-2.wav","তুই চিন্তা করিস না আরিফ! তুই তাড়াতাড়ি ডিমটা পাড়, আমি ধরার জন্য রেডি আছি!",
  [A("puchu-front",420,h=340,anim="talk",emotion="happy",speaking=True),A("arif-front",680,emotion="shocked"),A("rasel-front",1020,h=440,anim="idle")],
  props=[BAT,STUMP],camera={"preset":"medium","cx":560,"cy":360},sfx=[{"file":"pop.wav","at":0.2,"vol":0.5}])
D("arif","arif-2.wav","আরে বোকা! ডিম পাড়া মানে জিরো রান পাওয়া! আমি মানুষ, ডিম পাড়ব কীভাবে?!",
  [A("arif-front",520,anim="facepalm",emotion="angry",speaking=True),A("puchu-front",820,h=340,anim="kabil",emotion="happy")],
  camera={"preset":"closeup","cx":620,"cy":350},fx=["steam"])
D("puchu","puchu-3.wav","কাবিল পুচুকে শেখাতে আসিস না! রাসেল বলেছে তুই ডিম পাড়বি, মানে পাড়বিই!",
  [A("puchu-front",640,h=360,anim="talk",emotion="happy",speaking=True),A("arif-front",340,anim="facepalm",emotion="angry")],
  camera={"preset":"closeup","cx":600,"cy":370},sfx=[{"file":"boing.wav","at":0.2,"vol":0.5}])
# try1 basket
S(3.2,[A("puchu-move-1",200,h=280,anim="run:560",emotion="happy")],
  props=[P("prop-hay-basket",640,650,200)],fx=["dust","speed"],camera={"preset":"pan","panFromX":420,"panToX":760},
  sfx=[{"file":"whoosh.wav","at":0.2,"vol":0.6},{"file":"footsteps.wav","at":0.5,"vol":0.5}])
D("puchu","puchu-4.wav","নরম বিছানা না থাকলে ডিমটা পড়ে ভেঙে যাবে তো! এই নে, একদম আরামদায়ক বাসা!",
  [A("puchu-front",760,h=340,anim="talk",emotion="happy",speaking=True),A("arif-front",440,emotion="confused")],
  props=[BAT,STUMP,P("prop-hay-basket",330,650,190)],camera={"preset":"medium","cx":580,"cy":370})
S(2.6,[A("rasel-front",1020,h=470,anim="jump:900",emotion="laughing"),A("arif-front",430,anim="fall",emotion="shocked"),A("puchu-front",700,h=320,anim="hop",emotion="happy")],
  props=[P("prop-hay-basket",430,650,210,"fg"),P("prop-red-ball",360,560,64),STUMP],fx=["dust","stars"],
  camera={"preset":"shake","cx":560,"cy":380},sfx=[{"file":"whoosh.wav","at":0.1,"vol":0.7},{"file":"crash.wav","at":1.2,"vol":0.8},{"file":"bonk.wav","at":1.3,"vol":0.7}])
D("rasel","rasel-2.wav","হাহাহা! আউট! আরিফ ঝুড়িতে বসে ডিম পাড়ছে!",
  [A("rasel-front",900,h=480,anim="laugh",emotion="laughing",speaking=True),A("arif-front",430,h=400,anim="crouch",emotion="angry"),A("puchu-front",660,h=320,emotion="happy")],
  props=[P("prop-hay-basket",430,650,210,"fg")],camera={"preset":"medium","cx":680,"cy":360})
D("arif","arif-3.wav","উহহ! পুচু, তোর ঝুড়ির জন্য আমি আউট হয়ে গেলাম!",
  [A("arif-front",520,h=420,anim="talk",emotion="angry",speaking=True),A("puchu-front",840,h=330,anim="idle",emotion="confused")],
  props=[P("prop-hay-basket",520,650,200,"fg")],fx=["steam"],camera={"preset":"closeup","cx":600,"cy":380})
# try2 rice bowl bench
D("puchu","puchu-5.wav","কক-কক-কক! এই নে দানা খা আরিফ! পেট না ভরলে বড় ডিম পাড়বি কী করে?!",
  [A("puchu-front",820,h=340,anim="talk",emotion="happy",speaking=True),A("arif-front",520,h=430,anim="crouch",emotion="angry")],
  props=[P("prop-rice-bowl",700,540,140)],fx=["steam"],camera={"preset":"medium","cx":660,"cy":370},
  sfx=[{"file":"rooster.wav","at":0.2,"vol":0.4}])
D("arif","arif-4.wav","পুচু!! আমি মুরগি না! বাটি সরা বলছি!",
  [A("arif-front",520,anim="talk",emotion="angry",speaking=True),A("puchu-front",860,h=340,emotion="shocked")],
  props=[P("prop-rice-bowl",720,500,130)],fx=["steam","speed"],camera={"preset":"closeup","cx":620,"cy":350},
  sfx=[{"file":"gasp.wav","at":0.2,"vol":0.5}])
S(2.4,[A("puchu-front",760,h=340,anim="shake",emotion="shocked"),A("arif-front",460,anim="shake",emotion="angry")],
  props=[P("prop-rice-bowl",700,650,120)],fx=["dust","stars"],camera={"preset":"shake","cx":620,"cy":380},
  sfx=[{"file":"crash.wav","at":0.3,"vol":0.7},{"file":"splash.wav","at":0.6,"vol":0.5}])
D("puchu","puchu-6.wav","হুমম... ভেতরে মনে হয় ডিম তৈরি হচ্ছে! আরেকটু লাফালেই বের হয়ে আসবে!",
  [A("puchu-front",700,h=340,anim="talk",emotion="confused",speaking=True),A("arif-front",440,anim="shake",emotion="angry")],
  camera={"preset":"closeup","cx":600,"cy":380},fx=["question"])
# try3 jumping + white ball
D("puchu","puchu-7.wav","এক, দুই, তিন—জোরে লাফা আরিফ! ডিমটা এই বের হলো বলে!",
  [A("puchu-front",760,h=340,anim="jump:760",emotion="happy",speaking=True),A("arif-front",500,anim="jump:500",emotion="confused"),A("rasel-front",1080,h=420,anim="idle")],
  fx=["dust"],camera={"preset":"medium","cx":620,"cy":360},sfx=[{"file":"spring.wav","at":0.4,"vol":0.6},{"file":"boing.wav","at":1.4,"vol":0.6}])
D("arif","arif-5.wav","ছাড় আমাকে! আমার মাথা ঘুরছে!",
  [A("arif-front",540,anim="shake",emotion="confused",speaking=True),A("puchu-front",820,h=340,anim="hop",emotion="happy"),A("rasel-front",1100,h=420,anim="fist")],
  props=[P("prop-white-ball",980,300,80)],fx=["birds"],camera={"preset":"medium","cx":640,"cy":360},
  sfx=[{"file":"slide-whistle.wav","at":0.3,"vol":0.5}])
S(2.8,[A("arif-front",520,h=420,anim="fall",emotion="confused"),A("puchu-front",800,h=340,anim="shake",emotion="shocked")],
  props=[P("prop-white-ball",640,640,120)],fx=["dust","birds","stars"],camera={"preset":"shake","cx":620,"cy":400},
  sfx=[{"file":"thud.wav","at":0.8,"vol":0.8},{"file":"birds-chirp.wav","at":1.2,"vol":0.5},{"file":"pop.wav","at":2.0,"vol":0.7}])
D("puchu","puchu-8.wav","ওরে বাব্বাহ!! সত্যি সত্যি এত বড় সাদা ডিম পেড়ে ফেলেছিস?!",
  [A("puchu-front",760,h=360,anim="talk",emotion="shocked",speaking=True),A("arif-front",440,h=420,anim="crouch",emotion="confused")],
  props=[P("prop-white-ball",600,640,150)],fx=["sparkle"],camera={"preset":"closeup","cx":660,"cy":400},
  sfx=[{"file":"gasp.wav","at":0.2,"vol":0.7},{"file":"drumroll.wav","at":0.6,"vol":0.5}])
# climax
D("rasel","rasel-3.wav","আরে পুচু! ওটা ডিম না, ওটা আমার সাদা প্লাস্টিক বল! দে ওটা!",
  [A("rasel-front",980,h=480,anim="talk",emotion="laughing",speaking=True),A("puchu-front",640,h=340,anim="idle",emotion="angry"),A("arif-front",340,h=420,anim="crouch",emotion="confused")],
  props=[P("prop-white-ball",640,560,140,"fg")],fx=["birds"],camera={"preset":"medium","cx":700,"cy":370})
D("puchu","puchu-9.wav","খবরদার ধরবি না! এটা আরিফের কষ্টের ডিম! আমি এখন এটা ভাজি করব!",
  [A("puchu-front",640,h=360,anim="talk",emotion="angry",speaking=True),A("rasel-front",980,h=460,anim="laugh",emotion="laughing"),A("arif-front",340,h=420,anim="crouch",emotion="confused")],
  props=[P("prop-white-ball",640,560,150,"fg")],camera={"preset":"closeup","cx":680,"cy":390},
  sfx=[{"file":"kiss-pop.wav","at":0.4,"vol":0.6}])
S(2.2,[A("puchu-front",700,h=350,anim="shake",emotion="shocked"),A("arif-front",420,anim="facepalm",emotion="angry"),A("rasel-front",1020,h=460,anim="laugh",emotion="laughing")],
  props=[P("prop-white-ball",700,540,130,"fg")],fx=["stars"],camera={"preset":"shake","cx":660,"cy":390},
  sfx=[{"file":"bonk.wav","at":0.4,"vol":0.8},{"file":"record-scratch.wav","at":1.0,"vol":0.7}])
D("arif","arif-6.wav","কী আর বলব... তুই তো আমার মানসম্মান সব শেষ করলি পুচু!",
  [A("arif-front",500,anim="facepalm",emotion="angry",speaking=True),A("puchu-front",840,h=350,emotion="happy"),A("rasel-front",1100,h=440,anim="laugh",emotion="laughing")],
  props=[P("prop-white-ball",840,600,110)],camera={"preset":"medium","cx":640,"cy":370},
  sfx=[{"file":"sad-trombone.wav","at":0.5,"vol":0.5}])
D("puchu","puchu-10.wav","তুই তো বললি ডিম পাড়বি—সোজাসুজি বুঝলে কি আর পুচু হতাম?!",
  [A("puchu-front",720,h=370,anim="kabil",emotion="happy",speaking=True),A("arif-front",420,anim="facepalm",emotion="angry"),A("rasel-front",1060,h=450,anim="laugh",emotion="laughing")],
  props=[P("prop-white-ball",720,610,110)],fx=["sparkle"],camera={"preset":"closeup","cx":660,"cy":390},
  sfx=[{"file":"ding.wav","at":0.3,"vol":0.6},{"file":"applause.wav","at":2.5,"vol":0.4}])
# outro (puchu-11 + arif outro layered in mix)
D("puchu","puchu-11.wav","ভিডিওটি ভালো লাগলে লাইক দিন, সাবস্ক্রাইব করুন—আবার দেখা হবে!",
  [A("arif-front",470,anim="wave",emotion="happy",speaking=True),A("puchu-front",760,h=340,anim="wave",emotion="happy",speaking=True),A("mini-front",1010,h=230,anim="hop",emotion="happy")],
  props=[P("prop-kolshi-basket",1080,650,200)],fx=["sparkle"],hook="আবার দেখা হবে!",
  camera={"zoomFrom":1.2,"zoomTo":1.0,"cx":640,"cy":360},sfx=[{"file":"bell.wav","at":0.3,"vol":0.5}])

data=dict(fps=24,width=1280,height=720,totalDur=round(t,3),shots=shots)
os.makedirs(f"{EP}/engine",exist_ok=True)
json.dump(data,open(f"{EP}/engine/shot-list.json","w"),ensure_ascii=False,indent=1)
# placeholder envelopes (sine-ish RMS) so lip-sync works before voices arrive
import math
env={}
for s in shots:
    if s["dialogue"]:
        for f in s["dialogue"]["files"]:
            n=int(s["dialogue"]["dur"]*30)
            env[f]=[round(0.35+0.3*abs(math.sin(i/3.1)),3) for i in range(n)]
json.dump(dict(fps=30,envelopes=env),open(f"{EP}/engine/envelopes.json","w"))
print("shots",len(shots),"total",round(t,1))
