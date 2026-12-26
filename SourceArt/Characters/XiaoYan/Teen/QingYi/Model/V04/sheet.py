from pathlib import Path
from PIL import Image
folder=Path(__file__).resolve().parent
for n in ('Face','Turn','Back','Blink','Fist','Mid'):
 a,b=[Image.open('Saved/QY04/'+n+v+'.png').convert('RGB') for v in ['03','04']]
 out=Image.new('RGB',(a.width*2,a.height));out.paste(a);out.paste(b,(a.width,0));out.save(folder/('Compare_'+n+'.png'))
