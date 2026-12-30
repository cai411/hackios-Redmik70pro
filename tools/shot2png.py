from PIL import Image
data = open(r"dist\shot.bin","rb").read()
w,h = 1220,2712
raw = Image.frombytes("RGBA",(w,h),data[:w*h*4])
r,g,b,a = raw.split()
Image.merge("RGB",(r,g,b)).save("dist/shot_rgba.png")
Image.merge("RGB",(b,g,r)).save("dist/shot_bgra.png")
Image.merge("RGB",(b,g,r)).transpose(Image.FLIP_TOP_BOTTOM).save("dist/shot_bgra_flip.png")
# quick statistics: is anything non-black?
ex = raw.convert("L").getextrema()
print("luma extrema", ex)
import collections
sample = raw.convert("RGB").resize((61,136)).getdata()
c = collections.Counter(sample)
print("top colors", c.most_common(6))
