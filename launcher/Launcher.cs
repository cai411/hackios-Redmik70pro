using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Markup;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

public class Package {
    public string Version {get;set;}
    public string system {get;set;}
    public string variant {get;set;}
    public string image {get;set;}
    public string digest {get;set;}
    public int seconds {get;set;}
    public string Label => "APFS "+system+"     ·     定时返回 "+seconds+" 秒";
}
public class Update {
    public string @event, title, detail, status, text, path;
    public int index, quiet;
    public long done,total;
    public Package[] rows;
}
class Launcher {
    static Stream Resource(string key) => typeof(Launcher).Assembly.GetManifestResourceStream(key);
    public readonly Window Window;
    readonly string root, python;
    readonly ComboBox packages;
    readonly TextBox log,filter;
    Package[] catalog=Array.Empty<Package>();
    bool updating;
    string preferred;
    int completed;
    readonly Stopwatch elapsed=new Stopwatch();
    readonly DispatcherTimer timer=new DispatcherTimer {Interval=TimeSpan.FromSeconds(1)};
    readonly TextBlock[] steps=new TextBlock[5];
    readonly Border[] dots=new Border[5], left=new Border[5], right=new Border[5];
    readonly TextBlock[] numbers=new TextBlock[5];
    static readonly Brush blue=new SolidColorBrush(Color.FromRgb(22,101,235)),
        green=new SolidColorBrush(Color.FromRgb(21,143,99)),
        muted=new SolidColorBrush(Color.FromRgb(98,110,131)),
        wire=new SolidColorBrush(Color.FromRgb(218,225,236));
    int phase=-1;
    double until;
    string action="",result;
    T Find<T>(string key) where T:class => (T)Window.FindName(key);
    Button Btn(string key)=>Find<Button>(key);
    TextBlock Txt(string key)=>Find<TextBlock>(key);
    Package Selected=>packages.SelectedItem as Package;

    public Launcher(){
        using(var reader=new StreamReader(Resource("paths"))){root=reader.ReadLine();python=reader.ReadLine();}
        using(var source=Resource("window")) Window=(Window)XamlReader.Load(source);
        using(var icon=Resource("logo")){
            var img=new BitmapImage();
            img.BeginInit();img.CacheOption=BitmapCacheOption.OnLoad;img.StreamSource=icon;img.EndInit();img.Freeze();
            Window.Icon=img;Find<Image>("Logo").Source=img;
        }
        packages=Find<ComboBox>("Packages"); log=Find<TextBox>("Transcript");filter=Find<TextBox>("Filter");
        var names=new[]{"校验系统包","发送引导","传输镜像","运行系统","恢复 Android"};
        for(int i=0;i<5;i++){
            var group=new StackPanel{Margin=new Thickness(0,3,0,3)};
            var track=new Grid();
            track.ColumnDefinitions.Add(new ColumnDefinition());
            track.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(42)});
            track.ColumnDefinitions.Add(new ColumnDefinition());
            left[i]=new Border{Height=2,VerticalAlignment=VerticalAlignment.Center};
            right[i]=new Border{Height=2,VerticalAlignment=VerticalAlignment.Center};
            numbers[i]=new TextBlock{FontFamily=new FontFamily("Segoe UI, Segoe UI Symbol"),FontSize=13,FontWeight=FontWeights.SemiBold,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center};
            dots[i]=new Border{Height=28,Width=28,CornerRadius=new CornerRadius(14),Child=numbers[i],BorderThickness=new Thickness(1)};
            Grid.SetColumn(dots[i],1);Grid.SetColumn(right[i],2);
            if(i>0)track.Children.Add(left[i]);
            track.Children.Add(dots[i]);
            if(i<4)track.Children.Add(right[i]);
            steps[i]=new TextBlock{Text=names[i],FontSize=13,Margin=new Thickness(0,8,0,0),TextAlignment=TextAlignment.Center};
            group.Children.Add(track);group.Children.Add(steps[i]);
            Find<UniformGrid>("Stages").Children.Add(group);
        }
        Paint(-1);
        var awake=Find<CheckBox>("Awake");
        awake.Checked+=(s,e)=>RefreshHint();
        awake.Unchecked+=(s,e)=>RefreshHint();
        timer.Tick+=(s,e)=>Tick();
        packages.SelectionChanged+=(s,e)=>{
            if(action=="" && !updating){preferred=Selected?.variant; Ready();}
        };
        packages.PreviewMouseWheel+=(s,e)=>{
            if(!packages.IsDropDownOpen){
                var view=Find<ScrollViewer>("Viewport");
                view.ScrollToVerticalOffset(view.VerticalOffset-e.Delta/3d);
                e.Handled=true;
            }
        };
        filter.TextChanged+=(s,e)=>{if(!updating) FilterList();};
        filter.GotKeyboardFocus+=(s,e)=>Find<Border>("FilterBorder").BorderBrush=blue;
        filter.LostKeyboardFocus+=(s,e)=>Find<Border>("FilterBorder").BorderBrush=wire;
        filter.PreviewKeyDown+=(s,e)=>{
            if(e.Key==Key.Escape){filter.Clear();e.Handled=true;}
            if((e.Key==Key.Down || e.Key==Key.Enter) && packages.Items.Count>0){
                packages.Focus();packages.IsDropDownOpen=true;e.Handled=true;
            }
        };
        Window.PreviewKeyDown+=(s,e)=>{
            if(e.Key==Key.F && Keyboard.Modifiers==ModifierKeys.Control && action==""){
                filter.Focus();filter.SelectAll();e.Handled=true;
            }
        };
        Btn("ClearFilter").Click+=(s,e)=>{filter.Clear();filter.Focus();};
        Btn("Refresh").Click+=async(s,e)=>await Run("catalog");
        Btn("Verify").Click+=async(s,e)=>await Run("verify");
        Btn("Start").Click+=async(s,e)=>await Run("boot");
        Btn("Browse").Click+=async(s,e)=>{
            var dlg=new OpenFileDialog{Title="选择系统包",Filter="APFS 系统包|*.apfs|校验记录|verified.sha256",InitialDirectory=Path.Combine(root,"tmp")};
            if(dlg.ShowDialog(Window)==true)await Run("identify",dlg.FileName);
        };
        Btn("OpenLog").Click+=(s,e)=>{
            try{
                var folder=Path.Combine(root,@"dist\launcher");
                if(!Directory.Exists(folder))folder=Path.Combine(root,"dist");
                Process.Start(new ProcessStartInfo(folder){UseShellExecute=true});
            }catch(Exception ex){MessageBox.Show(Window,ex.Message);}
        };
        Btn("Details").Click+=(s,e)=>{
            var panel=Find<Border>("ConsolePanel");
            bool expand=panel.Visibility!=Visibility.Visible;
            panel.Visibility=expand?Visibility.Visible:Visibility.Collapsed;
            Btn("Details").Content=expand?"收起日志":"展开日志";
            if(expand){Window.UpdateLayout();Find<ScrollViewer>("Viewport").ScrollToEnd();log.ScrollToEnd();}
            else if(action=="")Find<ScrollViewer>("Viewport").ScrollToTop();
        };
        var drop=Find<Border>("DropTarget");
        Window.PreviewDragOver+=(s,e)=>{
            bool accept=action=="" && e.Data.GetDataPresent(DataFormats.FileDrop);
            drop.Visibility=accept?Visibility.Visible:Visibility.Collapsed;
            e.Effects=accept?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;
        };
        Window.PreviewDragLeave+=(s,e)=>drop.Visibility=Visibility.Collapsed;
        Window.PreviewDrop+=async(s,e)=>{
            e.Handled=true;drop.Visibility=Visibility.Collapsed;
            var files=e.Data.GetData(DataFormats.FileDrop) as string[];
            if(files!=null && files.Length==1)await Run("identify",files[0]);
            else MessageBox.Show(Window,"请一次拖入一个系统包。");
        };
        Window.Closing+=(s,e)=>{
            if(action=="boot"){e.Cancel=true;MessageBox.Show(Window,"启动流程尚未结束，请保持 USB 连接。可先最小化窗口。");}
        };
        Window.Height=Math.Min(Window.Height,SystemParameters.WorkArea.Height);
        Find<Grid>("Page").SizeChanged+=(s,e)=>{
            bool compact=e.NewSize.Height<640;
            Find<Border>("Banner").Height=compact?78:110;
            Find<Image>("Logo").Width=Find<Image>("Logo").Height=compact?52:64;
        };
        Window.Loaded+=async(s,e)=>await Run("catalog");
    }
    void FilterList(){
        string term=filter.Text.Trim();
        bool all=term.Length==0;
        var matches=all?catalog:catalog.Where(p=>p.Version.IndexOf(term,StringComparison.OrdinalIgnoreCase)>=0).ToArray();
        updating=true;
        try{
            packages.ItemsSource=matches;
            packages.SelectedItem=matches.FirstOrDefault(p=>p.Version.Equals(term,StringComparison.OrdinalIgnoreCase))
                ??matches.FirstOrDefault(p=>p.variant==preferred)??matches.FirstOrDefault();
            packages.IsEnabled=matches.Length>0;
            Txt("FilterHint").Visibility=filter.Text.Length==0?Visibility.Visible:Visibility.Collapsed;
            Btn("ClearFilter").Visibility=filter.Text.Length==0?Visibility.Collapsed:Visibility.Visible;
            Txt("Count").Text=all?catalog.Length+" 个引导配置":matches.Length+" / "+catalog.Length+" 个配置";
        }finally{updating=false;}
        Ready();
        if(!all && matches.Length==0){
            Txt("Location").Text="按 Esc 清除搜索";
            Status("没有匹配的版本","请换一个版本号，或清除搜索后查看全部配置。");
        }
    }
    void Paint(int current,string outcome=""){
        phase=current;
        Find<ProgressBar>("Transfer").Visibility=Visibility.Collapsed;
        for(int i=0;i<5;i++){
            bool done=i<completed, active=i==current && outcome!="verified";
            var color=done?green:!active?muted:outcome=="error"?Brushes.Firebrick:outcome=="warning"?Brushes.DarkOrange:blue;
            left[i].Background=i<=completed && (done || active)?green:wire;
            right[i].Background=done && (i+1<completed || i+1==current && outcome!="verified")?green:wire;
            dots[i].Background=done || active?color:Brushes.White;
            dots[i].BorderBrush=done || active?color:wire;
            numbers[i].Text=done?"✓":active && outcome!=""?"!":(i+1).ToString();
            numbers[i].Foreground=done || active?Brushes.White:muted;
            steps[i].Foreground=color;
            steps[i].FontWeight=active?FontWeights.SemiBold:FontWeights.Normal;
        }
    }
    void Status(string title,string detail){
        Txt("Status").Text=title;Txt("Explanation").Text=detail;
        Txt("Explanation").ToolTip=detail;
        var tone=result=="error"?Brushes.Firebrick:result=="warning"?Brushes.DarkOrange:
            result=="verified" || result=="complete"?green:phase>=0?blue:muted;
        Find<System.Windows.Shapes.Ellipse>("StatusDot").Fill=tone;
        Txt("Status").Foreground=result=="error" || result=="warning"?tone:Window.Foreground;
    }
    void Controls(){
        bool idle=action=="";
        Find<Border>("Picker").IsEnabled=idle;
        Find<CheckBox>("Awake").IsEnabled=idle;
        Txt("StartLabel").Text=action=="boot"?"启动中…":"启动 iOS";
        Btn("Verify").Content=action=="verify"?"校验中…":"离线校验";
        Btn("Start").IsEnabled=Btn("Verify").IsEnabled=idle && Selected!=null;
    }
    void Ready(){
        completed=0;result="list";Paint(-1);Controls();
        var p=Selected;
        Txt("Location").Text=p==null?"请选择 .apfs 文件或拖入版本文件夹":Path.Combine(Path.GetFileName(Path.GetDirectoryName(p.image)),Path.GetFileName(p.image));
        Txt("Location").ToolTip=p?.image;
        Txt("Metadata").Text=p==null?"":"4.35 GiB    ·    SHA-256  "+p.digest.Substring(0,10)+"…";
        Txt("Metadata").ToolTip=p?.digest;
        Txt("Time").Text=Txt("Metric").Text="";
        if(p==null) Status("未找到可用系统包","请检查项目路径和镜像磁盘，或点击浏览选择系统包。");
        else Status("已选择 "+p.Version,Hint());
    }
    string Hint()=>Find<CheckBox>("Awake").IsChecked==true
        ?"请连接已授权 USB 调试的手机。亮屏时也会重启，请先保存手机上的工作。"
        :"请连接已授权 USB 调试的手机，保持 Android 开机并熄屏。启动前会自动校验文件。";
    void RefreshHint(){
        if(action=="" && Selected!=null && result=="list")Status("已选择 "+Selected.Version,Hint());
    }
    void Tick(){
        Txt("Time").Text=elapsed.Elapsed.ToString(@"hh\:mm\:ss");
        if(until>0){
            var leftSeconds=Math.Ceiling(until-elapsed.Elapsed.TotalSeconds);
            Txt("Metric").Text=leftSeconds>0?"预计等待 "+leftSeconds+" 秒":"正在等待设备返回…";
        }
    }
    void Append(string line){
        log.AppendText(line+Environment.NewLine);log.ScrollToEnd();
    }
    void ShowStatus(){
        if(!Window.IsLoaded)return;
        Window.Dispatcher.InvokeAsync(()=>{
            if(Find<Border>("ConsolePanel").Visibility!=Visibility.Visible)
                Find<Border>("StatusPanel").BringIntoView();
        },DispatcherPriority.Loaded);
    }
    public void Receive(Update u){
        switch(u.@event){
            case "packages":
                catalog=u.rows;
                FilterList();break;
            case "line":Append(u.text);break;
            case "log":Append("记录文件 "+u.path);break;
            case "phase":
            case "progress":
                if(u.@event=="phase"){
                    if(u.index!=phase)ShowStatus();
                    result=null;
                    if(u.index==phase+1 && phase>=0)completed=phase+1;
                    Paint(u.index);Status(u.title,u.detail);Txt("Metric").Text="";
                    until=u.quiet>0?elapsed.Elapsed.TotalSeconds+u.quiet:0;
                }
                if(u.total>0){
                    var transfer=Find<ProgressBar>("Transfer");
                    transfer.Value=100d*u.done/u.total;
                    transfer.Visibility=Visibility.Visible;
                    Txt("Metric").Text=String.Format("{0:0.00} / {1:0.00} GiB   ·   {2:0.0}%",u.done/1073741824d,u.total/1073741824d,transfer.Value);
                }
                Tick();break;
            case "result":
                result=u.status;until=0;Txt("Metric").Text="";
                if(result=="complete")completed=5;
                if(result=="verified")completed=1;
                Paint(result=="complete"?5:result=="verified"?1:Math.Max(0,phase),result);
                string failed=action=="identify"?"未识别该系统包":action=="catalog"?"读取列表失败":
                    phase==0?"校验未完成":phase==2?"传输未完成":"启动流程未完成";
                Status(result=="verified"?"离线校验通过":result=="complete"?"启动流程完成":result=="warning"?"请检查日志":failed,u.detail);
                ShowStatus();
                if(result=="error")Append(u.detail);
                break;
        }
    }
    public async Task Run(string mode,string path=null){
        if(action!="")return;
        var p=Selected;
        action=mode;result=null;completed=0;Controls();until=0;Paint(-1);
        if(mode=="identify" || mode=="catalog"){
            Find<ScrollViewer>("Viewport").ScrollToTop();
            preferred=p?.variant;
            catalog=Array.Empty<Package>();
            updating=true;filter.Clear();updating=false;
            Txt("FilterHint").Visibility=Visibility.Visible;
            Btn("ClearFilter").Visibility=Visibility.Collapsed;
            packages.ItemsSource=null;
            Txt("Location").Text=path??"正在读取列表…";
            Txt("Count").Text=Txt("Metadata").Text="";
            Txt("Location").ToolTip=Txt("Metadata").ToolTip=null;
        }
        Txt("Metric").Text="";log.Clear();
        Status(mode=="catalog"?"正在读取系统包":"正在检查文件","请稍候…");
        elapsed.Restart();timer.Start();Tick();
        try{
            if(!File.Exists(python)||!File.Exists(Path.Combine(root,@"tools\manet_launcher.py")))
                throw new FileNotFoundException("未找到本机 Python 或启动脚本，请检查项目目录 "+root);
            var json=new JavaScriptSerializer();
            string request=json.Serialize(new {action=mode,variant=p?.variant,digest=p?.digest,image=path??p?.image,awake=Find<CheckBox>("Awake").IsChecked==true});
            var info=new ProcessStartInfo(python,@"-I -B -X utf8 -u tools\manet_launcher.py"){
                WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true,
                RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
                StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8
            };
            using(var proc=Process.Start(info)){
                var stderr=proc.StandardError.ReadToEndAsync();
                byte[] input=Encoding.UTF8.GetBytes(request+"\n");
                proc.StandardInput.BaseStream.Write(input,0,input.Length);
                proc.StandardInput.Close();
                string line;
                while((line=await proc.StandardOutput.ReadLineAsync())!=null){
                    try{Receive(json.Deserialize<Update>(line));}catch(Exception){Append(line);}
                }
                await Task.Run(()=>proc.WaitForExit());
                var errors=await stderr;
                if(errors.Length>0)Append(errors);
                if(result==null || (proc.ExitCode!=0 && result!="error"))
                    throw new InvalidOperationException("启动脚本提前退出，请展开日志检查。");
            }
        }catch(Exception ex){Receive(new Update{@event="result",status="error",detail=ex.Message});}
        finally{timer.Stop();elapsed.Stop();action="";Controls();}
    }
    [STAThread] public static void Main(){
        try{var app=new Application();app.Run(new Launcher().Window);}
        catch(Exception ex){MessageBox.Show(ex.GetBaseException().Message,"Manet 启动器");}
    }
}
