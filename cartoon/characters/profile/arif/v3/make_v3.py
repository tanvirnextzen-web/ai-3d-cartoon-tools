#!/usr/bin/env python3
# Arif v3 — hand-built SVG matching Tanvir's supplied Gemini model sheet
import os
OUT=os.path.dirname(os.path.abspath(__file__))
O="#4a2c1a"  # brown outline like sheet
DEFS='''<defs>
<radialGradient id="skin" cx="42%" cy="35%" r="75%"><stop offset="0" stop-color="#f7c491"/><stop offset=".65" stop-color="#eda96e"/><stop offset="1" stop-color="#d98a4e"/></radialGradient>
<linearGradient id="hairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b4226"/><stop offset=".55" stop-color="#4e2c17"/><stop offset="1" stop-color="#3a2010"/></linearGradient>
<linearGradient id="tee" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f98a6b"/><stop offset="1" stop-color="#ee6a4c"/></linearGradient>
<linearGradient id="shortsG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a5a82"/><stop offset="1" stop-color="#274362"/></linearGradient>
<linearGradient id="shoeG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6ea3d8"/><stop offset="1" stop-color="#3f6ea6"/></linearGradient>
<radialGradient id="iris" cx="40%" cy="35%" r="70%"><stop offset="0" stop-color="#8a5a2b"/><stop offset="1" stop-color="#3a2010"/></radialGradient>
</defs>'''
def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="900" viewBox="0 0 600 900">{DEFS}<g stroke="{O}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>'
def shadow(cx=300,cy=862,rx=150):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="20" fill="#000" opacity=".13" stroke="none"/>'
def shoe_front(x,y):
    return f'''<g><path d="M{x} {y} q-4 34 8 44 l74 0 q22 -2 18 -22 q-3 -18 -30 -24 l-34 -12 q-30 -8 -36 14z" fill="url(#shoeG)"/>
    <path d="M{x+52} {y+2} q34 8 48 22 q4 20 -18 22 l-30 0 q8 -24 0 -44z" fill="#f4f7fa"/>
    <path d="M{x+6} {y+44} l88 0 q10 10 -4 14 l-82 0 q-12 -4 -2 -14z" fill="#fff"/>
    <path d="M{x+24} {y+8} l26 6 M{x+26} {y+20} l26 5" stroke="#fff" stroke-width="7" fill="none"/></g>'''
def hand(x,y,flip=1):
    f=''.join(f'<path d="M{x+flip*i*11} {y+18} q{flip*2} 22 {flip*-2} 30" fill="none" stroke-width="4"/>' for i in range(4))
    return f'<path d="M{x-16} {y} q-6 34 8 46 q20 12 34 -4 q10 -20 2 -42 q-22 -14 -44 0z" fill="url(#skin)"/>{f}'
def hair_front():
    return '''<g id="hair"><path d="M158 238 q-34 -16 -22 -52 q-26 -34 4 -58 q-12 -42 30 -52 q2 -40 44 -40 q18 -34 52 -20 q34 -26 62 2 q40 -16 58 18 q42 0 44 40 q38 12 28 50 q30 26 8 56 q18 38 -16 54 q-6 -44 -34 -62 q4 26 -14 34 q-8 -34 -38 -44 q6 22 -10 30 q-16 -30 -52 -34 q-38 2 -56 30 q-18 -10 -12 -34 q-32 12 -38 46 q-20 -6 -18 -34 q-30 20 -34 62z" fill="url(#hairG)"/>
    <path d="M196 108 q26 -30 62 -26 M292 66 q36 -12 62 12 M176 164 q-16 22 -6 44 M428 150 q18 24 8 48 M238 92 q20 -18 44 -14" fill="none" stroke="#8a5a34" stroke-width="7" opacity=".8"/>
    <path d="M210 140 q18 -16 40 -12 M330 118 q24 -8 40 8" fill="none" stroke="#2e1a0c" stroke-width="6" opacity=".7"/></g>'''
def face_front():
    return '''<g id="head">
    <ellipse cx="172" cy="262" rx="24" ry="34" fill="url(#skin)"/><ellipse cx="428" cy="262" rx="24" ry="34" fill="url(#skin)"/>
    <path d="M178 262 q10 -14 20 0 q-8 16 -20 8 M422 262 q-10 -14 -20 0 q8 16 20 8" fill="none" stroke="#b96f3a" stroke-width="4"/>
    <path d="M182 190 q0 -34 118 -34 q118 0 118 34 q6 96 -34 140 q-36 42 -84 42 q-48 0 -84 -42 q-40 -44 -34 -140z" fill="url(#skin)"/>
    <ellipse cx="216" cy="310" rx="30" ry="16" fill="#f49a6b" opacity=".55" stroke="none"/>
    <ellipse cx="386" cy="310" rx="30" ry="16" fill="#f49a6b" opacity=".55" stroke="none"/>
    <path d="M206 224 q28 -16 54 -4 M342 220 q28 -12 52 4" fill="none" stroke="#3a2010" stroke-width="9"/>
    <g id="eyeL"><ellipse cx="234" cy="262" rx="27" ry="33" fill="#fff"/><circle cx="236" cy="268" r="17" fill="url(#iris)"/><circle cx="236" cy="268" r="8" fill="#1d1008"/><circle cx="229" cy="258" r="6" fill="#fff" stroke="none"/><circle cx="244" cy="278" r="3.5" fill="#fff" stroke="none"/></g>
    <g id="eyeR"><ellipse cx="368" cy="262" rx="27" ry="33" fill="#fff"/><circle cx="366" cy="268" r="17" fill="url(#iris)"/><circle cx="366" cy="268" r="8" fill="#1d1008"/><circle cx="359" cy="258" r="6" fill="#fff" stroke="none"/><circle cx="374" cy="278" r="3.5" fill="#fff" stroke="none"/></g>
    <path d="M300 282 q10 16 -2 24 q-8 6 -18 0" fill="none" stroke="#b96f3a" stroke-width="5"/>
    <g id="mouth"><path d="M252 326 q48 44 96 0 q-6 44 -48 46 q-42 -2 -48 -46z" fill="#7c2d1e"/>
    <path d="M258 330 q42 34 84 0 q-4 16 -20 20 l-44 0 q-16 -4 -20 -20z" fill="#fff"/>
    <path d="M276 360 q24 -12 48 0 q-8 12 -24 12 q-16 0 -24 -12z" fill="#e87a7a"/></g></g>'''
def front():
    b=shadow()
    b+='''<g id="legL"><path d="M232 642 l6 108 q2 18 24 18 l14 0 q16 -2 14 -22 l-8 -104z" fill="url(#skin)"/>
    <path d="M236 724 l54 0 l2 34 l-54 0z" fill="#fff"/></g>
    <g id="legR"><path d="M322 642 l-4 104 q-2 20 14 22 l14 0 q22 0 24 -18 l6 -108z" fill="url(#skin)"/>
    <path d="M316 724 l54 0 l-2 34 l-54 0z" fill="#fff"/></g>'''
    b+=f'<g id="shoeL">{shoe_front(196,758)}</g><g id="shoeR">{shoe_front(304,758)}</g>'
    b+='''<g id="armL"><path d="M188 452 q-34 70 -40 142 q-2 24 20 26 q20 0 26 -24 l26 -118z" fill="url(#skin)"/></g>
    <g id="armR"><path d="M412 452 q34 70 40 142 q2 24 -20 26 q-20 0 -26 -24 l-26 -118z" fill="url(#skin)"/></g>'''
    b+=f'<g id="handL">{hand(168,612,1)}</g><g id="handR">{hand(432,612,-1)}</g>'
    b+='''<g id="shorts"><path d="M196 566 l208 0 l14 104 q2 22 -20 22 l-72 0 q-18 0 -22 -18 l-4 -44 l-4 44 q-4 18 -22 18 l-72 0 q-22 0 -20 -22z" fill="url(#shortsG)"/>
    <path d="M214 586 q26 22 52 16 M386 586 q-26 22 -52 16 M300 576 l0 54" fill="none" stroke="#1d3350" stroke-width="4"/>
    <path d="M192 656 l96 0 M312 656 l96 0" stroke="#5b7fa6" stroke-width="4" stroke-dasharray="7 6" fill="none"/></g>
    <g id="torso"><path d="M214 402 q86 -26 172 0 l58 44 q16 14 4 30 l-34 38 q-14 14 -30 2 l-6 -14 l6 84 q2 24 -24 26 l-120 0 q-26 -2 -24 -26 l6 -84 l-6 14 q-16 12 -30 -2 l-34 -38 q-12 -16 4 -30z" fill="url(#tee)"/>
    <path d="M222 492 l156 0 l3 58 l-162 0z" fill="#f7c65c"/>
    <path d="M262 392 q38 26 76 0 q-6 30 -38 32 q-32 -2 -38 -32z" fill="#e85f42"/>
    <path d="M232 560 q30 12 62 8 M318 560 q34 6 58 -6 M226 440 q-8 26 -4 48 M378 440 q8 26 4 48" fill="none" stroke="#d95336" stroke-width="4" opacity=".7"/></g>
    <path id="neck" d="M272 352 l56 0 l0 44 q-28 16 -56 0z" fill="url(#skin)"/>'''
    b+=face_front()+hair_front()
    return svg(b)
def side(mirror=False):
    # facing right
    b=shadow(300,862,140)
    b+='''<g id="legFar"><path d="M268 640 l-8 106 q0 20 20 22 l12 0 q18 -2 16 -22 l-6 -106z" fill="#d98a4e"/>
    <path d="M262 722 l46 0 l0 34 l-46 0z" fill="#e8e8e8"/></g>
    <g id="legNear"><path d="M316 640 l4 108 q2 20 24 20 l12 0 q18 -2 14 -24 l-12 -104z" fill="url(#skin)"/>
    <path d="M318 722 l50 0 l2 36 l-50 0z" fill="#fff"/></g>'''
    b+='''<g id="shoeFar"><path d="M238 758 q-6 36 10 46 l96 0 q24 -2 18 -20 q-6 -16 -42 -22 l-44 -14 q-34 -8 -38 10z" fill="#35608f"/>
    <path d="M244 802 l118 0 q10 12 -6 16 l-104 0 q-16 -4 -8 -16z" fill="#e8edf2"/></g>
    <g id="shoeNear"><path d="M296 758 q-8 38 10 48 l104 0 q26 -2 18 -22 q-8 -18 -48 -24 l-46 -14 q-34 -8 -38 12z" fill="url(#shoeG)"/>
    <path d="M374 748 q40 10 54 28 q6 22 -18 24 l-36 0 q10 -28 0 -52z" fill="#f4f7fa"/>
    <path d="M300 804 l128 0 q12 12 -6 16 l-112 0 q-18 -4 -10 -16z" fill="#fff"/>
    <path d="M326 762 l30 8 M328 776 l30 7" stroke="#fff" stroke-width="7" fill="none"/></g>'''
    b+='''<g id="shorts"><path d="M238 566 l128 0 l10 104 q2 22 -20 22 l-52 0 q-16 0 -18 -18 l-4 -40 l-6 40 q-4 18 -20 18 l-30 0 q-20 -2 -18 -24z" fill="url(#shortsG)"/>
    <path d="M330 586 q24 20 36 44" fill="none" stroke="#1d3350" stroke-width="4"/></g>
    <g id="torso"><path d="M252 404 q62 -18 96 8 l22 176 q2 24 -22 26 l-96 0 q-24 -2 -22 -26 l8 -150 q2 -26 14 -34z" fill="url(#tee)"/>
    <path d="M238 492 l132 0 l3 58 l-138 0z" fill="#f7c65c"/>
    <path d="M258 552 q36 12 78 6" fill="none" stroke="#d95336" stroke-width="4" opacity=".7"/></g>
    <g id="armNear"><path d="M306 440 q34 8 36 40 l6 118 q2 24 -20 26 q-20 0 -24 -22 l-14 -122 q-2 -32 16 -40z" fill="url(#skin)"/>
    <path d="M292 428 q40 -6 52 26 l4 34 q-30 12 -58 2 l-6 -38 q0 -20 8 -24z" fill="url(#tee)"/></g>'''
    b+=f'<g id="handNear">{hand(326,614,1)}</g>'
    b+='''<path id="neck" d="M292 344 l48 6 l-4 52 q-26 12 -48 -4z" fill="url(#skin)"/>
    <g id="head"><path d="M238 196 q6 -44 74 -48 q64 -2 84 44 q10 24 2 48 l22 34 q8 14 -6 20 l-14 4 q6 14 -4 22 q8 16 -6 26 q-2 24 -28 34 q-52 18 -92 -12 q-38 -30 -40 -92 q0 -48 8 -84z" fill="url(#skin)"/>
    <ellipse cx="356" cy="308" rx="26" ry="15" fill="#f49a6b" opacity=".55" stroke="none"/>
    <ellipse cx="282" cy="264" rx="23" ry="31" fill="url(#skin)"/>
    <path d="M274 252 q16 -10 22 8 q2 20 -14 28" fill="none" stroke="#b96f3a" stroke-width="4"/>
    <path d="M336 222 q26 -14 48 -2" fill="none" stroke="#3a2010" stroke-width="9"/>
    <g id="eye"><ellipse cx="362" cy="262" rx="24" ry="31" fill="#fff"/><circle cx="368" cy="268" r="15" fill="url(#iris)"/><circle cx="368" cy="268" r="7" fill="#1d1008"/><circle cx="362" cy="258" r="5.5" fill="#fff" stroke="none"/></g>
    <path id="mouth" d="M372 326 q22 10 36 -4" fill="none" stroke="#8a4a2b" stroke-width="6"/></g>
    <g id="hair"><path d="M226 252 q-36 -10 -28 -48 q-30 -30 -4 -58 q-18 -40 22 -56 q-4 -42 38 -50 q14 -38 52 -28 q34 -28 64 -2 q42 -12 56 26 q40 8 34 46 q34 22 16 52 q26 34 -6 58 q14 36 -20 50 q-2 -40 -26 -58 q2 24 -16 30 q-4 -34 -34 -46 q4 22 -12 28 q-14 -30 -50 -32 q-40 0 -58 30 q-18 -8 -14 -32 q-30 16 -32 52 q-18 -4 -18 -30 q-24 24 -24 70z" fill="url(#hairG)"/>
    <path d="M252 112 q28 -30 66 -28 M340 76 q36 -8 56 16 M238 172 q-14 24 -4 46 M420 160 q16 24 6 46" fill="none" stroke="#8a5a34" stroke-width="7" opacity=".8"/></g>'''
    if mirror:
        b=f'<g transform="translate(600,0) scale(-1,1)">{b}</g>'
    return svg(b)
def back():
    b=shadow()
    b+='''<g id="legL"><path d="M232 642 l6 108 q2 18 24 18 l14 0 q16 -2 14 -22 l-8 -104z" fill="url(#skin)"/>
    <path d="M236 724 l54 0 l2 34 l-54 0z" fill="#fff"/></g>
    <g id="legR"><path d="M322 642 l-4 104 q-2 20 14 22 l14 0 q22 0 24 -18 l6 -108z" fill="url(#skin)"/>
    <path d="M316 724 l54 0 l-2 34 l-54 0z" fill="#fff"/></g>'''
    b+=f'<g id="shoeL">{shoe_front(196,758)}</g><g id="shoeR">{shoe_front(304,758)}</g>'
    b+='''<g id="armL"><path d="M188 452 q-34 70 -40 142 q-2 24 20 26 q20 0 26 -24 l26 -118z" fill="url(#skin)"/></g>
    <g id="armR"><path d="M412 452 q34 70 40 142 q2 24 -20 26 q-20 0 -26 -24 l-26 -118z" fill="url(#skin)"/></g>'''
    b+=f'<g id="handL">{hand(168,612,1)}</g><g id="handR">{hand(432,612,-1)}</g>'
    b+='''<g id="shorts"><path d="M196 566 l208 0 l14 104 q2 22 -20 22 l-72 0 q-18 0 -22 -18 l-4 -44 l-4 44 q-4 18 -22 18 l-72 0 q-22 0 -20 -22z" fill="url(#shortsG)"/>
    <path d="M222 590 l64 0 l-6 52 l-52 0z M314 590 l64 0 l-6 52 l-52 0z" fill="#2c4a6e" stroke="#1d3350" stroke-width="4"/>
    <path d="M300 576 l0 54" stroke="#1d3350" stroke-width="4"/></g>
    <g id="torso"><path d="M214 402 q86 -26 172 0 l58 44 q16 14 4 30 l-34 38 q-14 14 -30 2 l-6 -14 l6 84 q2 24 -24 26 l-120 0 q-26 -2 -24 -26 l6 -84 l-6 14 q-16 12 -30 -2 l-34 -38 q-12 -16 4 -30z" fill="url(#tee)"/>
    <path d="M222 492 l156 0 l3 58 l-162 0z" fill="#f7c65c"/>
    <path d="M262 392 q38 22 76 0 l0 18 q-38 18 -76 0z" fill="#e85f42"/>
    <path d="M240 562 q60 14 120 0" fill="none" stroke="#d95336" stroke-width="4" opacity=".7"/></g>
    <path id="neck" d="M272 340 l56 0 l0 52 q-28 14 -56 0z" fill="url(#skin)"/>
    <g id="head"><ellipse cx="168" cy="262" rx="24" ry="34" fill="url(#skin)"/><ellipse cx="432" cy="262" rx="24" ry="34" fill="url(#skin)"/>
    <path d="M178 250 q-30 -14 -18 -48 q-24 -34 6 -56 q-10 -42 32 -50 q4 -38 44 -36 q20 -30 54 -16 q36 -22 60 6 q40 -8 52 30 q38 10 30 48 q28 28 6 56 q16 36 -18 52 q4 66 -22 110 q-50 40 -104 40 q-54 0 -104 -40 q-26 -44 -18 -96z" fill="url(#hairG)"/>
    <path d="M220 170 q28 -26 66 -24 M322 140 q38 -2 58 26 M212 260 q-4 40 20 66 M388 260 q4 40 -20 66 M256 330 q44 18 88 0" fill="none" stroke="#8a5a34" stroke-width="7" opacity=".75"/>
    <path d="M236 216 q22 -18 48 -16 M332 200 q26 -4 42 14" fill="none" stroke="#2e1a0c" stroke-width="6" opacity=".7"/></g>'''
    return svg(b)
for name,content in [("front",front()),("right",side(False)),("left",side(True)),("back",back())]:
    open(os.path.join(OUT,name+".svg"),"w").write(content)
print("v3 svgs written")
