"""In-memory studies. The fourth state always recovers the unchanged RGB plate."""
import base64
import random
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1] / 'assets' / 'artworks'
REGIONS = {'Center': (.5,.5), 'Upper Left': (.22,.22), 'Upper Right': (.78,.22),
           'Lower Left': (.22,.78), 'Lower Right': (.78,.78)}
PINS = [(26,28),(68,42),(48,77)]


def grain(image, seed, amount):
    rng = random.Random(seed)
    noise = Image.frombytes('L', image.size, rng.randbytes(image.width*image.height))
    return Image.blend(image, noise.convert('RGB'), amount)


def fallback(work):
    key = work['id']
    rng = random.Random(key)
    im = Image.new('RGB',(960,720),'#efe3cb')
    pen = ImageDraw.Draw(im)
    pen.ellipse((570,90,784,304),'#c19958')
    for y,color in zip([300,390,460,540],['#c5b596','#9b926f','#636c58','#37483f']):
        points = [(x,y+rng.randint(-62,52)) for x in range(0,961,96)]
        pen.polygon(points+[(960,720),(0,720)],fill=color)
    for i in (20,26):
        pen.rectangle((i,i,959-i,719-i),outline='#997537',width=2)
    pen.rectangle((60,584,900,657),fill='#efe3cb',outline='#a58a58',width=4)
    pen.text((480,620),key+'   /   EXHIBITION STUDY   /   IMAGE UNAVAILABLE',
             fill='#5e1922',anchor='mm',font=ImageFont.load_default(size=24))
    im = grain(im,key,.062)
    im.info['placeholder'] = True
    return im


def load_artwork(work):
    try:
        with Image.open(ROOT/Path(work['image_file']).name) as source:
            return source.convert('RGB')
    except (OSError,ValueError):
        return fallback(work)


def upload_image(data):
    if len(data)>10_000_000:
        raise ValueError('Choose an image below 10 MB.')
    with Image.open(BytesIO(data),formats=['PNG','JPEG','WEBP']) as source:
        if source.width*source.height>16000000 or min(source.size)<16:
            raise ValueError('Use a still image up to 16 megapixels and at least 16 pixels per side.')
        source.thumbnail((1600,1600),Image.Resampling.LANCZOS)
        im = ImageOps.exif_transpose(source).convert('RGBA')
        out = Image.new('RGB',im.size,'#f7f3ea')
        out.paste(im,mask=im.getchannel('A'))
        return out


def extract_palette(image,n_colors=5):
    im=image.convert('RGB')
    im.thumbnail((360,360))
    indexed=im.quantize(colors=max(1,min(32,n_colors)))
    rgb=indexed.getpalette()
    result=[]
    for count,i in sorted(indexed.getcolors(),reverse=True):
        r,g,b=rgb[3*i:3*i+3]
        tone='Neutral' if abs(r-b)<14 else 'Warm' if r>b else 'Cool'
        result.append(dict(hex=f'#{r:02X}{g:02X}{b:02X}',tone=tone,share=count/(im.width*im.height)))
    return result


def build_restoration_stages(image):
    ref=image.convert('RGB')
    w,h=ref.size
    mask=Image.new('L',ref.size)
    draw=ImageDraw.Draw(mask)
    rng=random.Random(43)
    for px,py in PINS:
        x,y=w*px/100,h*py/100
        for _ in range(16):
            u,v=x+rng.gauss(0,w*.016),y+rng.gauss(0,h*.013)
            radius=min(w,h)*rng.uniform(.003,.021)
            draw.ellipse((u-radius,v-radius,u+radius,v+radius),rng.randint(65,210))
    mask=mask.filter(ImageFilter.GaussianBlur(max(.4,w*.001)))
    loss=Image.composite(Image.new('RGB',ref.size,'#d8c7ab'),ref,mask)
    filled=Image.blend(loss,ref,.73)
    cleaned=loss.copy()
    pen=ImageDraw.Draw(cleaned,'RGBA')
    for _ in range(max(8,w*h//5200)):
        x,y=rng.randrange(w),rng.randrange(h)
        for j in range(15):
            u,v=x+rng.uniform(-.007,.006)*w,y+rng.uniform(.001,.01)*h
            pen.line((x,y,u,v),(50,32,19,82))
            x,y=u,v
    muted=ImageEnhance.Contrast(ImageEnhance.Color(cleaned).enhance(.65)).enhance(.83)
    aged=Image.blend(muted,Image.new('RGB',ref.size,'#bf8537'),.26)
    return grain(aged,31,.045),cleaned,filled,ref


def crop_detail_region(image,region_key='Center'):
    x,y=REGIONS[region_key] if isinstance(region_key,str) else region_key
    w,h=image.size
    a,b=max(1,round(w*.38)),max(1,round(h*.38))
    left=max(0,min(w-a,round(w*x-a/2)))
    top=max(0,min(h-b,round(h*y-b/2)))
    return image.crop((left,top,left+a,top+b))


def data_uri(image,fmt='WEBP'):
    fmt=fmt.upper()
    if fmt not in ('WEBP','PNG'):
        raise ValueError('Unsupported image format')
    buf=BytesIO()
    image.save(buf,fmt,quality=91,method=2)
    return 'data:image/'+fmt.lower()+';base64,'+base64.b64encode(buf.getvalue()).decode()
