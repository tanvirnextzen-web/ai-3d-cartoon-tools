#!/usr/bin/env python3
import os
OUT=os.path.dirname(os.path.abspath(__file__))
INK='#38222e'
DEFS='''<defs>
<radialGradient id="skin" cx="38%" cy="24%" r="90%"><stop offset="0%" stop-color="#f6c08e"/><stop offset="48%" stop-color="#eda76f"/><stop offset="82%" stop-color="#d98a52"/><stop offset="100%" stop-color="#bd713c"/></radialGradient>
<linearGradient id="skinV" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#c97c45"/><stop offset="28%" stop-color="#f0aa72"/><stop offset="58%" stop-color="#f6bd8b"/><stop offset="100%" stop-color="#c97c45"/></linearGradient>
<linearGradient id="skinFar" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#a96234"/><stop offset="55%" stop-color="#cf854e"/><stop offset="100%" stop-color="#a96234"/></linearGradient>
<radialGradient id="hair" cx="36%" cy="18%" r="95%"><stop offset="0%" stop-color="#6b4429"/><stop offset="42%" stop-color="#452a19"/><stop offset="78%" stop-color="#2c190d"/><stop offset="100%" stop-color="#1c0f07"/></radialGradient>
<linearGradient id="tee" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#e85a3c"/><stop offset="24%" stop-color="#ff8a66"/><stop offset="52%" stop-color="#ffa07e"/><stop offset="78%" stop-color="#ff7a58"/><stop offset="100%" stop-color="#d94f33"/></linearGradient>
<linearGradient id="stripe" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#f0aa2e"/><stop offset="35%" stop-color="#ffd968"/><stop offset="70%" stop-color="#ffcf4d"/><stop offset="100%" stop-color="#e79a24"/></linearGradient>
<linearGradient id="shorts" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#1d3359"/><stop offset="30%" stop-color="#33558c"/><stop offset="62%" stop-color="#2a4a7d"/><stop offset="100%" stop-color="#16294a"/></linearGradient>
<radialGradient id="iris" cx="36%" cy="30%" r="82%"><stop offset="0%" stop-color="#c98a52"/><stop offset="38%" stop-color="#8a5527"/><stop offset="72%" stop-color="#4a2a12"/><stop offset="100%" stop-color="#211005"/></radialGradient>
<radialGradient id="shoe" cx="35%" cy="22%" r="95%"><stop offset="0%" stop-color="#4a74b8"/><stop offset="55%" stop-color="#2c4f8c"/><stop offset="100%" stop-color="#1a3260"/></radialGradient>
<radialGradient id="shadow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#3a2410" stop-opacity=".38"/><stop offset="68%" stop-color="#3a2410" stop-opacity=".16"/><stop offset="100%" stop-color="#3a2410" stop-opacity="0"/></radialGradient>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>
<filter id="soft2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3.2"/></filter>
</defs>'''
def svg(body,w=640,h=960):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{body}</svg>'
def P(d,fill,extra='',stroke=INK,sw=5):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'
def L(d,color,w=4,op=1):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>'
def E(cx,cy,rx,ry,fill,extra=''):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" {extra}/>'
def hand_front(cx,cy,flip=1):
    s=f'<g id="hand{"L" if flip<0 else "R"}">'
    s+=P(f'M{cx-24} {cy-26} C{cx-30} {cy+2} {cx-26} {cy+30} {cx-12} {cy+42} C{cx+2} {cy+52} {cx+22} {cy+48} {cx+28} {cy+30} C{cx+32} {cy+8} {cx+28} {cy-18} {cx+16} {cy-30} C{cx+2} {cy-40} {cx-18} {cy-38} {cx-24} {cy-26} Z','url(#skinV)')
    for dx in [-16,-5,6,17]:
        s+=L(f'M{cx+dx} {cy+18} C{cx+dx-1} {cy+30} {cx+dx} {cy+38} {cx+dx+1} {cy+44}','#a96234',3.4,.75)
    s+=L(f'M{cx+flip*24} {cy-4} C{cx+flip*36} {cy+4} {cx+flip*34} {cy+20} {cx+flip*24} {cy+26}','#a96234',3.6,.8)
    s+=E(cx-8,cy-12,13,18,'#ffd9ae','opacity=".35" filter="url(#soft2)"')
    return s+'</g>'
def shoe_front(cx,cy):
    s='<g>'
    s+=P(f'M{cx-52} {cy} C{cx-56} {cy-34} {cx-38} {cy-52} {cx-12} {cy-54} L{cx+22} {cy-50} C{cx+52} {cy-44} {cx+66} {cy-24} {cx+64} {cy} Z','url(#shoe)')
    s+=P(f'M{cx-56} {cy} L{cx+66} {cy} L{cx+66} {cy+16} C{cx+30} {cy+23} {cx-30} {cy+23} {cx-56} {cy+16} Z','#fff7ea')
    s+=L(f'M{cx-54} {cy+8} L{cx+64} {cy+8}','#d8c9b4',4)
    s+=P(f'M{cx-30} {cy-52} C{cx-12} {cy-38} {cx+16} {cy-36} {cx+34} {cy-46} L{cx+40} {cy-30} C{cx+16} {cy-18} {cx-18} {cy-20} {cx-38} {cy-34} Z','#ffffff','opacity=".92"',sw=3.5)
    for i in range(3):
        y=cy-42+i*11
        s+=L(f'M{cx-18+i*3} {y} L{cx+22-i*2} {y-5}','#ffffff',5)
    s+=E(cx-30,cy-34,20,9,'#ffffff','opacity=".35" filter="url(#soft2)"')
    return s+'</g>'
def eye_front(cx,cy,flip=1):
    s='<g>'
    s+=P(f'M{cx-37} {cy} C{cx-30} {cy-30} {cx-8} {cy-43} {cx+8} {cy-41} C{cx+28} {cy-38} {cx+38} {cy-20} {cx+37} {cy+2} C{cx+35} {cy+26} {cx+18} {cy+39} {cx-2} {cy+39} C{cx-22} {cy+39} {cx-35} {cy+22} {cx-37} {cy} Z','#ffffff')
    s+=f'<circle cx="{cx+2}" cy="{cy+1}" r="24" fill="url(#iris)" stroke="{INK}" stroke-width="3.5"/>'
    s+=f'<circle cx="{cx+2}" cy="{cy+1}" r="11.5" fill="#160b04"/>'
    s+=f'<circle cx="{cx-6}" cy="{cy-8}" r="7" fill="#fff"/><circle cx="{cx+11}" cy="{cy+11}" r="3.6" fill="#fff" opacity=".92"/>'
    s+=L(f'M{cx-38} {cy-2} C{cx-28} {cy-34} {cx+24} {cy-42} {cx+38} {cy-8}',INK,7)
    s+=L(f'M{cx-34} {cy-16} l{-11*flip} -8 M{cx+34} {cy-18} l{10*flip} -9',INK,5)
    s+=L(f'M{cx-30} {cy-52} C{cx-8} {cy-63} {cx+20} {cy-61} {cx+34} {cy-48}','#8a5a38',4,.55)
    s+=L(f'M{cx-24} {cy+34} C{cx-4} {cy+43} {cx+20} {cy+41} {cx+30} {cy+30}','#b5713e',3.4,.55)
    return s+'</g>'
def curls(clumps):
    s=''
    for cx,cy,rx,ry,r in clumps:
        s+=E(cx,cy,rx,ry,'url(#hair)',f'stroke="{INK}" stroke-width="4.5" transform="rotate({r} {cx} {cy})"')
        s+=L(f'M{cx-rx*.55} {cy-ry*.28} C{cx-rx*.2} {cy-ry*.72} {cx+rx*.35} {cy-ry*.7} {cx+rx*.58} {cy-ry*.2}','#8a5a34',5,.8)
        s+=L(f'M{cx-rx*.4} {cy+ry*.34} C{cx} {cy+ry*.62} {cx+rx*.4} {cy+ry*.5} {cx+rx*.55} {cy+ry*.12}','#120a05',4,.6)
    return s
def hair_front():
    s='<g id="hair">'
    s+=P('M176 252 C140 238 126 196 140 158 C128 112 156 70 202 60 C214 32 258 18 292 34 C318 12 366 16 390 42 C432 30 472 62 470 104 C500 128 504 178 482 210 C494 246 468 280 434 282 C446 246 430 222 402 214 C388 240 352 248 330 232 C312 254 272 256 254 234 C232 254 194 250 186 226 C164 238 166 258 176 252 Z','url(#hair)')
    s+=curls([(196,104,52,40,-18),(258,72,58,42,-8),(332,64,60,44,6),(408,92,54,42,18),(452,152,44,52,24),(164,168,42,52,-24),(214,150,48,36,-14),(292,132,54,38,0),(372,140,50,38,14),(250,196,44,32,-10),(340,196,46,32,10)])
    for cx in [228,282,336,390]:
        s+=P(f'M{cx-30} 178 C{cx-26} 204 {cx+26} 206 {cx+32} 176 C{cx+14} 192 {cx-14} 192 {cx-30} 178 Z','url(#hair)',sw=4)
    s+=E(262,66,86,26,'#a9744a','opacity=".28" filter="url(#soft)"')
    return s+'</g>'
def legs_front(back=False):
    s=''
    for side,cx in [('L',262),('R',378)]:
        s+=f'<g id="leg{side}">'
        s+=P(f'M{cx-40} 648 C{cx-38} 706 {cx-34} 748 {cx-30} 786 C{cx-26} 818 {cx-20} 842 {cx-16} 856 L{cx+20} 856 C{cx+24} 824 {cx+30} 790 {cx+34} 750 C{cx+36} 710 {cx+38} 676 {cx+40} 648 C{cx+16} 662 {cx-16} 662 {cx-40} 648 Z','url(#skinV)')
        if back:
            s+=E(cx+2,792,26,36,'#b5713e','opacity=".32" filter="url(#soft)"')
        else:
            s+=E(cx,724,30,20,'#ffd9ae','opacity=".4" filter="url(#soft2)"')
            s+=E(cx+2,806,24,30,'#b5713e','opacity=".28" filter="url(#soft)"')
        s+=L(f'M{cx-24} 742 C{cx-6} 752 {cx+14} 752 {cx+28} 740','#a96234',3.4,.55)
        s+='</g>'
        if back:
            s+=P(f'M{cx-50} 884 C{cx-52} 848 {cx-34} 832 {cx-4} 832 L{cx+34} 836 C{cx+56} 842 {cx+64} 860 {cx+62} 884 Z','url(#shoe)')
            s+=P(f'M{cx-52} 884 L{cx+64} 884 L{cx+64} 902 C{cx+24} 910 {cx-24} 910 {cx-52} 902 Z','#fff7ea')
            s+=L(f'M{cx+4} 838 L{cx+4} 882','#ffffff',5,.85)
        else:
            s+=shoe_front(cx+2,884)
    return s
def arms_front(back=False):
    s=''
    for side,sgn in [('L',-1),('R',1)]:
        shx=320+sgn*118
        s+=f'<g id="arm{side}">'
        s+=P(f'M{shx} 392 C{320+sgn*166} 420 {320+sgn*178} 478 {320+sgn*168} 534 C{320+sgn*162} 578 {320+sgn*156} 620 {320+sgn*152} 652 L{320+sgn*108} 656 C{320+sgn*104} 596 {320+sgn*108} 540 {320+sgn*112} 486 C{320+sgn*116} 444 {320+sgn*118} 414 {shx} 392 Z','url(#skinV)')
        s+=L(f'M{320+sgn*148} 528 C{320+sgn*132} 538 {320+sgn*118} 538 {320+sgn*108} 530','#a96234',3.4,.6)
        s+=E(320+sgn*138,470,15,52,'#ffd9ae','opacity=".32" filter="url(#soft)"')
        s+='</g>'
        s+=hand_front(320+sgn*150,692,-sgn if back else sgn)
    return s
def torso_front(back=False):
    s='<g id="neck">'+P('M288 322 L288 382 C288 404 352 404 352 382 L352 322 C334 340 306 340 288 322 Z','url(#skinV)')
    s+=E(320,352,34,20,'#9c5a2e','opacity=".45" filter="url(#soft)"')+'</g>'
    s+='<g id="torso">'
    tee='M214 382 C244 360 282 350 320 350 C358 350 396 360 426 382 C446 398 462 430 466 466 L442 478 C440 540 438 596 442 646 C402 662 238 662 198 646 C202 596 200 540 198 478 L174 466 C178 430 194 398 214 382 Z'
    s+=P(tee,'url(#tee)')
    cid='teeClipB' if back else 'teeClip'
    s+=f'<clipPath id="{cid}"><path d="{tee}"/></clipPath><g clip-path="url(#{cid})">'
    s+=P('M190 548 C260 532 380 532 450 548 L450 606 C380 622 260 622 190 606 Z','url(#stripe)',stroke='none',sw=0)
    s+=L('M190 548 C260 532 380 532 450 548','#c97e1a',4,.7)
    s+=L('M190 606 C260 622 380 622 450 606','#c97e1a',4,.7)
    for x in [238,282,358,402]:
        s+=L(f'M{x} 404 C{x-6} 470 {x-4} 560 {x+2} 640','#c94a2e',4,.42)
        s+=L(f'M{x+12} 410 C{x+7} 478 {x+9} 562 {x+14} 636','#ffb08e',4,.5)
    if back: s+=L('M320 360 L320 640','#c94a2e',3.6,.45)
    s+=E(320,430,104,58,'#ffd0ae','opacity=".35" filter="url(#soft)"')
    s+=E(320,648,128,24,'#a83a20','opacity=".35" filter="url(#soft)"')
    s+='</g>'
    if back:
        s+=L('M282 354 C300 372 340 372 358 354','#b93f24',5,.8)
    else:
        s+=P('M282 352 C296 380 344 380 358 352 C344 366 296 366 282 352 Z','#e85a3c')
        s+=L('M284 356 C300 382 340 382 356 356','#b93f24',4,.8)
    s+=L('M198 478 L174 466 M442 478 L466 466','#b93f24',5,.75)
    s+='</g>'
    s+='<g id="shorts">'
    s+=P('M204 640 C252 656 388 656 436 640 L448 742 C414 756 374 754 344 738 L320 688 L296 738 C266 754 226 756 192 742 Z','url(#shorts)')
    s+=L('M206 656 C258 670 382 670 434 656','#0f2140',5,.8)
    for sgn in [-1,1]:
        x=320+sgn*86
        if back:
            px=320+sgn*72
            s+=P(f'M{px-42} 674 L{px+42} 674 L{px+36} 726 C{px+12} 736 {px-12} 736 {px-36} 726 Z','none',stroke='#8fb0dd',sw=3.6)
        else:
            s+=L(f'M{x-sgn*34} 664 C{x-sgn*8} 690 {x+sgn*22} 696 {x+sgn*40} 684','#8fb0dd',3.6,.75)
        s+=L(f'M{320+sgn*24} 736 C{320+sgn*58} 748 {320+sgn*96} 748 {320+sgn*122} 738','#8fb0dd',3.4,.65)
    s+=L('M320 664 L320 700','#0f2140',4,.7)
    s+=E(320,690,110,34,'#7ea2d4','opacity=".22" filter="url(#soft)"')
    s+='</g>'
    return s
def ears_front():
    s=''
    for sgn in [-1,1]:
        cx=320+sgn*132
        s+=P(f'M{cx} 238 C{cx+sgn*34} 232 {cx+sgn*42} 272 {cx+sgn*30} 300 C{cx+sgn*18} 326 {cx-sgn*4} 330 {cx-sgn*10} 306 L{cx-sgn*8} 252 Z','url(#skinV)')
        s+=L(f'M{cx+sgn*8} 256 C{cx+sgn*24} 262 {cx+sgn*24} 290 {cx+sgn*8} 304','#a96234',4,.8)
        s+=L(f'M{cx+sgn*2} 272 C{cx+sgn*12} 276 {cx+sgn*12} 288 {cx+sgn*2} 294','#a96234',3.2,.7)
    return s
def front():
    s=E(320,912,196,30,'url(#shadow)')
    s+=legs_front()+arms_front()+torso_front()+ears_front()
    s+='<g id="head">'
    s+=P('M196 190 C196 118 248 78 320 78 C392 78 444 118 444 190 C444 252 428 306 392 338 C366 362 342 374 320 374 C298 374 274 362 248 338 C212 306 196 252 196 190 Z','url(#skin)')
    s+=E(320,150,104,72,'#ffe0ba','opacity=".38" filter="url(#soft)"')
    s+=E(228,292,34,22,'#ff9d8a','opacity=".5" filter="url(#soft)"')
    s+=E(412,292,34,22,'#ff9d8a','opacity=".5" filter="url(#soft)"')
    s+=E(320,356,58,20,'#b5713e','opacity=".3" filter="url(#soft)"')
    s+=L('M232 214 C252 200 282 198 300 210','#3a2415',8)
    s+=L('M340 210 C358 198 388 200 408 214','#3a2415',8)
    s+=f'<g id="eyeL">{eye_front(266,252,-1)}</g><g id="eyeR">{eye_front(374,252,1)}</g>'
    s+=L('M322 262 C330 282 334 294 330 304 C326 312 314 314 308 308','#b5713e',4.4,.85)
    s+=E(312,308,4.5,3,'#8a4f27','opacity=".8"')+E(330,308,4.5,3,'#8a4f27','opacity=".8"')
    s+=P('M282 326 C300 344 340 344 358 326 C350 354 290 354 282 326 Z','#7c3324',sw=4)
    s+=P('M292 332 C306 342 334 342 348 332 C342 344 298 344 292 332 Z','#ffffff',stroke='none',sw=0)
    s+=L('M282 326 C300 344 340 344 358 326','#a34a34',5)
    s+='</g><g transform="translate(0 -34)">'+hair_front()+'</g>'
    return svg(s)
def back():
    s=E(320,912,196,30,'url(#shadow)')
    s+=legs_front(True)+arms_front(True)+torso_front(True)+ears_front()
    s+='<g id="head"><g id="hair">'
    s+=P('M188 300 C168 286 158 238 172 196 C156 140 188 88 238 72 C252 38 302 22 338 42 C378 20 430 44 442 88 C478 112 488 166 468 206 C482 252 462 302 426 318 C400 344 356 354 320 354 C276 354 224 338 204 312 C196 318 190 312 188 300 Z','url(#hair)')
    s+=curls([(220,140,52,58,-18),(286,92,60,50,-6),(366,88,60,50,8),(432,146,50,58,20),(252,220,56,58,-14),(340,196,62,56,0),(420,232,50,54,16),(292,292,58,44,-8),(380,292,56,44,8)])
    s+=E(292,72,92,28,'#a9744a','opacity=".3" filter="url(#soft)"')
    for cx in [248,300,352,402]:
        s+=P(f'M{cx-34} 322 C{cx-26} 350 {cx+26} 352 {cx+34} 320 C{cx+16} 338 {cx-16} 338 {cx-34} 322 Z','url(#hair)',sw=4)
    s+='</g></g>'
    return svg(s)
def side(mirror=False):
    s=E(320,912,190,30,'url(#shadow)')
    s+='<g id="legFar">'
    s+=P('M292 650 C288 706 286 748 288 788 C289 820 292 842 296 856 L340 856 C338 820 336 786 336 748 C336 710 338 678 342 650 C326 660 306 660 292 650 Z','url(#skinFar)')
    s+='</g>'
    s+=P('M286 884 C284 852 306 838 340 840 L392 846 C424 852 442 864 442 884 Z','url(#shoe)','opacity=".88"')
    s+=P('M284 884 L444 884 L444 900 C390 908 330 908 284 900 Z','#e9dcc8')
    s+='<g id="legNear">'
    s+=P('M330 646 C332 700 340 740 348 782 C354 816 360 840 366 856 L414 856 C408 820 402 786 398 748 C394 708 392 676 394 646 C374 658 348 658 330 646 Z','url(#skinV)')
    s+=E(372,728,26,18,'#ffd9ae','opacity=".4" filter="url(#soft2)"')
    s+=L('M348 746 C364 754 384 754 398 744','#a96234',3.4,.55)
    s+=E(386,806,20,28,'#b5713e','opacity=".3" filter="url(#soft)"')
    s+='</g><g id="shoeNear">'
    s+=P('M352 884 C350 848 372 830 408 832 L470 842 C512 850 538 862 540 884 Z','url(#shoe)')
    s+=P('M350 884 L542 884 L542 902 C480 912 410 912 350 902 Z','#fff7ea')
    s+=L('M352 893 L540 893','#d8c9b4',4)
    s+=P('M392 834 C414 850 448 856 482 852 L490 868 C452 876 408 868 384 850 Z','#ffffff','opacity=".92"',sw=3.5)
    for i in range(3):
        s+=L(f'M{404+i*24} {842+i*3} L{430+i*24} {858+i*3}','#ffffff',5)
    s+=E(500,862,30,10,'#ffffff','opacity=".35" filter="url(#soft2)"')
    s+='</g>'
    s+=P('M306 318 L300 384 C318 398 352 398 366 384 L362 322 C346 338 322 336 306 318 Z','url(#skinV)')
    s+=E(332,352,30,18,'#9c5a2e','opacity=".45" filter="url(#soft)"')
    s+='<g id="torso">'
    tee='M282 388 C300 362 344 350 382 362 C414 372 432 402 436 442 L404 456 C402 522 404 590 410 646 C368 660 292 660 258 646 C262 584 264 512 266 452 L240 440 C248 416 262 398 282 388 Z'
    s+=P(tee,'url(#tee)')
    s+=f'<clipPath id="teeClipS"><path d="{tee}"/></clipPath><g clip-path="url(#teeClipS)">'
    s+=P('M248 548 C310 534 380 534 424 548 L424 606 C368 620 300 620 248 606 Z','url(#stripe)',stroke='none',sw=0)
    s+=L('M248 548 C310 534 380 534 424 548','#c97e1a',4,.7)
    for x in [300,340,382]:
        s+=L(f'M{x} 402 C{x-8} 480 {x-6} 570 {x} 644','#c94a2e',4,.42)
    s+=E(348,436,72,54,'#ffd0ae','opacity=".35" filter="url(#soft)"')
    s+='</g>'+L('M404 456 L436 442','#b93f24',5,.75)+'</g>'
    s+='<g id="armNear">'
    s+=P('M372 398 C404 424 418 474 410 530 C404 576 398 616 394 644 L354 648 C356 600 358 548 356 498 C354 452 360 418 372 398 Z','url(#skinV)')
    s+=L('M402 532 C388 542 370 542 358 534','#a96234',3.4,.6)
    s+=E(388,470,14,50,'#ffd9ae','opacity=".32" filter="url(#soft)"')
    s+='</g><g id="handNear">'
    s+=P('M352 640 C346 670 350 700 366 716 C384 730 408 724 416 702 C422 680 416 652 400 640 C384 630 358 630 352 640 Z','url(#skinV)')
    for dx in [-14,-2,10]:
        s+=L(f'M{384+dx} 688 C{382+dx} 700 {384+dx} 710 {388+dx} 716','#a96234',3.4,.75)
    s+=L('M410 664 C424 672 424 692 412 700','#a96234',3.6,.8)
    s+='</g><g id="shorts">'
    s+=P('M262 640 C310 656 380 656 414 642 L426 742 C390 756 344 754 316 736 L300 690 L282 738 C268 748 254 748 244 742 Z','url(#shorts)')
    s+=L('M264 656 C314 670 376 670 412 656','#0f2140',5,.8)
    s+=L('M356 666 C378 690 404 696 420 686','#8fb0dd',3.6,.75)
    s+=L('M316 734 C350 746 392 746 422 736','#8fb0dd',3.4,.65)
    s+='</g>'
    # hand redrawn over shorts + sleeve cap over arm top
    s+='<g id="handNearTop">'
    s+=P('M352 640 C346 670 350 700 366 716 C384 730 408 724 416 702 C422 680 416 652 400 640 C384 630 358 630 352 640 Z','url(#skinV)')
    for dx in [-14,-2,10]:
        s+=L(f'M{384+dx} 688 C{382+dx} 700 {384+dx} 710 {388+dx} 716','#a96234',3.4,.75)
    s+='</g>'
    s+=P('M356 392 C392 384 424 404 436 442 L404 456 C388 434 370 412 356 392 Z','url(#tee)')
    s+='<g id="head">'
    face='M252 210 C252 128 306 82 374 86 C430 90 466 128 468 182 C468 196 464 206 458 214 C476 226 486 244 476 258 C468 268 458 269 452 266 C460 278 458 288 448 294 C456 304 450 316 436 320 C438 334 426 348 406 352 C372 360 330 352 302 330 C268 304 252 262 252 210 Z'
    s+=P(face,'url(#skin)')
    s+=E(360,150,82,62,'#ffe0ba','opacity=".36" filter="url(#soft)"')
    s+=E(402,294,30,20,'#ff9d8a','opacity=".5" filter="url(#soft)"')
    s+=P('M318 238 C296 232 282 258 290 286 C298 312 324 322 338 304 C348 290 346 252 332 240 Z','url(#skinV)')
    s+=L('M316 254 C304 262 304 288 318 298','#a96234',4,.85)
    s+=L('M322 270 C314 276 315 288 324 292','#a96234',3.2,.7)
    s+=L('M398 208 C420 196 448 198 462 212','#3a2415',8)
    s+='<g id="eye">'
    s+=P('M404 248 C410 222 434 208 454 216 C470 223 476 242 468 260 C458 280 432 286 418 274 C406 264 402 258 404 248 Z','#ffffff')
    s+=f'<circle cx="442" cy="246" r="21" fill="url(#iris)" stroke="{INK}" stroke-width="3.5"/>'
    s+='<circle cx="445" cy="246" r="10" fill="#160b04"/><circle cx="436" cy="237" r="6" fill="#fff"/><circle cx="453" cy="256" r="3.2" fill="#fff"/>'
    s+=L('M404 246 C414 218 452 208 470 228',INK,7)
    s+=L('M466 224 l14 -8',INK,5)
    s+=L('M410 228 C428 214 452 214 464 226','#8a5a38',4,.55)
    s+='</g>'
    s+=E(458,260,4.5,3,'#8a4f27','opacity=".85"')
    s+=L('M420 314 C434 324 448 322 456 312','#a34a34',5)
    s+=P('M426 318 C438 328 452 326 458 316 C452 332 432 334 426 318 Z','#7c3324',sw=3.5)
    s+=L('M404 344 C420 352 438 350 450 340','#b5713e',3.4,.6)
    s+='</g><g id="hair" transform="translate(-22 -30)">'
    s+=P('M238 268 C206 250 196 204 216 168 C202 118 238 72 288 62 C302 32 350 18 386 38 C426 24 468 54 466 98 C494 122 496 168 472 196 C486 222 468 252 440 250 C452 218 438 194 410 188 C398 214 362 222 340 204 C320 228 280 228 264 204 C244 224 230 248 238 268 Z','url(#hair)')
    s+=curls([(262,112,50,42,-20),(330,76,58,44,-6),(408,96,52,42,16),(448,158,40,48,24),(240,182,40,50,-24),(306,150,52,38,-10),(382,150,50,38,12),(282,210,42,32,-12)])
    for cx in [296,352,404]:
        s+=P(f'M{cx-28} 172 C{cx-24} 196 {cx+24} 198 {cx+30} 170 C{cx+12} 186 {cx-12} 186 {cx-28} 172 Z','url(#hair)',sw=4)
    s+=E(330,66,80,24,'#a9744a','opacity=".28" filter="url(#soft)"')
    s+='</g>'
    if mirror:
        s=f'<g transform="translate(640 0) scale(-1 1)">{s}</g>'
    return svg(s)
if __name__=='__main__':
    files={'front.svg':front(),'right.svg':side(False),'left.svg':side(True),'back.svg':back()}
    for n,c in files.items():
        open(os.path.join(OUT,n),'w').write(c)
        print(n,len(c))
