using System;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

class UiChecks {
    static void Preview(Grid page,string folder,string name,int width,int height){
        page.Measure(new Size(width,height));page.Arrange(new Rect(0,0,width,height));page.UpdateLayout();
        page.Measure(new Size(width,height));page.Arrange(new Rect(0,0,width,height));page.UpdateLayout();
        var bmp=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);
        bmp.Render(page);
        var png=new PngBitmapEncoder();
        png.Frames.Add(BitmapFrame.Create(bmp));
        using(var f=File.Create(Path.Combine(folder,name+".png"))) png.Save(f);
    }
    static void Offline(Window w,Launcher ui,string request,string path=null){
        if(request!="identify" && request!="catalog")throw new Exception("Offline only");
        var frame=new DispatcherFrame();
        w.Dispatcher.InvokeAsync(async ()=>{
            try{await ui.Run(request,path);}finally{frame.Continue=false;}
        });
        Dispatcher.PushFrame(frame);
    }
    [STAThread] public static int Main(string[] args) {
        try {
            var app=new Application();
            var ui=new Launcher();
            var w=ui.Window;
            var page=(Grid)w.FindName("Page");
            var list=(ComboBox)w.FindName("Packages");
            Offline(w,ui,"catalog");
            Console.WriteLine(((TextBlock)w.FindName("Explanation")).Text);
            if(list.Items.Count==0 || !((Button)w.FindName("Start")).IsEnabled || w.Icon==null)
                throw new Exception("Selector unavailable: "+((TextBox)w.FindName("Transcript")).Text);
            Console.WriteLine("Available profiles: "+list.Items.Count+" selected "+((Package)list.SelectedItem).Version);
            Preview(page,args[0],"preview",776,689);
            int count=list.Items.Count;
            var start=(Button)w.FindName("Start");
            var verify=(Button)w.FindName("Verify");
            var filter=(TextBox)w.FindName("Filter");
            var awake=(CheckBox)w.FindName("Awake");
            var explanation=(TextBlock)w.FindName("Explanation");
            var sample=(Package)list.Items[count/2];
            filter.Text="z999xyz";
            if(list.Items.Count>0 || start.IsEnabled || verify.IsEnabled)throw new Exception("Invalid filter");
            filter.Text=sample.Version.ToUpperInvariant();
            if(list.SelectedItem!=sample || !start.IsEnabled)throw new Exception("Version selection");
            list.SelectedIndex=0;
            var original=(Package)list.SelectedItem;
            awake.IsChecked=true;
            if(!explanation.Text.Contains("亮屏"))throw new Exception("Awake switch");
            awake.IsChecked=false;
            filter.Clear();
            if(list.Items.Count!=count)throw new Exception("Reset");
            list.SelectedItem=sample;
            Offline(w,ui,"catalog");
            if(((Package)list.SelectedItem).variant!=sample.variant)throw new Exception("Refresh changed selection");
            var stages=(UniformGrid)w.FindName("Stages");
            Func<int,string> mark=i=>{
                var track=(Grid)((StackPanel)stages.Children[i]).Children[0];
                foreach(Border dot in track.Children) if(dot.Child is TextBlock text)return text.Text;
                throw new Exception("Step number missing");
            };
            ui.Receive(new Update{@event="phase",index=0,title="校验",detail="模拟"});
            ui.Receive(new Update{@event="result",status="verified",detail="模拟"});
            if(mark(0)!="✓" || mark(1)!="2")throw new Exception("Offline completion marked next step");
            ui.Receive(new Update{@event="phase",index=0,title="校验",detail="模拟"});
            ui.Receive(new Update{@event="phase",index=1,title="引导",detail="模拟"});
            ui.Receive(new Update{@event="phase",index=2,title="正在发送系统包",detail="请保持 USB 连接。"});
            ui.Receive(new Update{@event="progress",done=2337951744,total=4675903488});
            if(((ProgressBar)w.FindName("Transfer")).Value!=50)throw new Exception("Transfer");
            if(!((TextBlock)w.FindName("Metric")).Text.Contains("50")) throw new Exception("Progress");
            Preview(page,args[0],"transfer",776,689);
            if(mark(0)!="✓" || mark(1)!="✓" || mark(2)!="3")throw new Exception("Progress steps");
            ui.Receive(new Update{@event="result",status="error",detail="模拟传输失败，请检查连接。"});
            if(mark(2)!="!" || ((ProgressBar)w.FindName("Transfer")).Visibility!=Visibility.Collapsed)throw new Exception("Failure");
            Preview(page,args[0],"small",634,480);
            if(start.TranslatePoint(new Point(0,start.ActualHeight),page).Y>480)throw new Exception("Clipped button");
            Offline(w,ui,"identify",Path.Combine(args[0],"preview.png"));
            if(start.IsEnabled || list.SelectedItem!=null)throw new Exception("Previous package retained after failed selection");
            Offline(w,ui,"identify",original.image);
            if(!start.IsEnabled || ((Package)list.SelectedItem).digest!=original.digest)throw new Exception("File selection");
            Console.WriteLine("PASS offline UI");
            return 0;
        }catch(Exception ex){Console.WriteLine(ex);return 1;}
    }
}
