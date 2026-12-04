import os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
from PIL import Image
for n in ('built_nyu_01_c4','built_nyu_01_c15'):
    p=os.path.join(HERE,'strings_report','views',n+'.png')
    im=Image.open(p)
    if n.endswith('c4'):
        im=im.crop((48*8,0,80*8,32*8))
    im.resize((im.width*3,im.height*3),Image.NEAREST).save(os.path.join(HERE,'strings_report','views',n+'_zoom.png'))
    print(n, im.size)
