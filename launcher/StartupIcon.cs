// Resource compiler for Startup's own 4-bit iOS glyph. See startup.c, glyph().
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;

class StartupIcon
{
    static readonly byte[] alpha = new byte[64*64];

    static void ReadAtlas(string folder)
    {
        var source = File.ReadAllText(Path.Combine(folder, "startup.c"));
        var atlas = File.ReadAllText(Path.Combine(folder, "atlas.inc"));
        if (!source.Contains("&glyphs[380],WHITE,CARD")) throw new InvalidDataException("Startup logo changed");
        var records = Regex.Matches(atlas, @"\{(\d+),(\d+),(\d+),-?\d+,-?\d+,\d+\}");
        var glyph = records[380].Groups;
        if (glyph[2].Value != "64" || glyph[3].Value != "64") throw new InvalidDataException("Glyph size");
        int offset = int.Parse(glyph[1].Value, CultureInfo.InvariantCulture);
        var data = atlas.Split(new[]{"alpha[] = {"}, StringSplitOptions.None)[1].Split(',');
        for (int k = 0; k < alpha.Length; k++) {
            int packed = int.Parse(data[offset + k / 2], CultureInfo.InvariantCulture);
            alpha[k] = (byte)(((k & 1) == 0 ? packed >> 4 : packed & 15) * 17);
        }
    }

    static int Sample(int x, int y) => x<0 || x>=64 || y<0 || y>=64 ? 0 : alpha[y*64+x];

    static double Coverage(double x, double y) {
        int i=(int)Math.Floor(x), j=(int)Math.Floor(y);
        x-=i; y-=j;
        return ((1-y)*((1-x)*Sample(i,j)+x*Sample(i+1,j)) +
                    y*((1-x)*Sample(i,j+1)+x*Sample(i+1,j+1)))/255.0;
    }

    static byte[] IconFrame(int size) {
        // The same 124-unit dark medallion as Startup. Enlarge the mark a
        // little on very small taskbar frames so the leaf remains legible.
        using (var bitmap = new Bitmap(size,size,PixelFormat.Format32bppArgb))
        using (var result = new MemoryStream()) {
            int samples = Math.Max(2, 256/size);
            double scale = size<=32 ? .82 : 1;
            for (int y=0; y<size; y++) for(int x=0; x<size; x++) {
                double red=0, blue=0;
                int count=0;
                for(int i=0;i<samples;i++) for(int j=0;j<samples;j++){
                    double u=(x+(i+.5)/samples)*124/size-62, v=(y+(j+.5)/samples)*124/size-62;
                    double r2=u*u+v*v;
                    if(r2>62*62)continue;
                    count++;
                    double a=Coverage(u*scale+31.5, v*scale+31.5);
                    red+=(r2>59*59?57:28)*(1-a)+250*a;
                    blue+=(r2>59*59?63:32)*(1-a)+250*a;
                }
                if(count>0) bitmap.SetPixel(x,y,Color.FromArgb((int)Math.Round(255.0*count/samples/samples),
                    (int)Math.Round(red/count),(int)Math.Round(red/count),(int)Math.Round(blue/count)));
            }
            bitmap.Save(result,ImageFormat.Png);
            return result.ToArray();
        }
    }

    public static void Main(string[] args) {
        ReadAtlas(args[0]);
        int[] sizes={16,20,24,32,40,48,64,96,128,256};
        var frames = Array.ConvertAll(sizes,IconFrame);
        using (var output = new BinaryWriter(File.Create(Path.Combine(args[1],"Startup.ico")))) {
            output.Write((ushort)0); output.Write((ushort)1); output.Write((ushort)sizes.Length);
            int offset=6+16*sizes.Length;
            for(int i=0;i<sizes.Length;i++) {
                output.Write((byte)sizes[i]); output.Write((byte)sizes[i]); output.Write((ushort)0);
                output.Write((ushort)1); output.Write((ushort)32);
                output.Write(frames[i].Length); output.Write(offset); offset+=frames[i].Length;
            }
            foreach(var frame in frames) output.Write(frame);
        }
        File.WriteAllBytes(Path.Combine(args[1],"Startup.png"),frames[8]);
    }
}
