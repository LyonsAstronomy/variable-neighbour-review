using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Windows.Forms;
using System.Reflection;
using System.Diagnostics;
using System.Security.Cryptography;
class Setup {
 const string label="Variable Neighbour Review 4.5 RC2";
 const string python="https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.zip";
 const string digest="dbc2e800084e725942726e67cc8d9e65574b3c8287f3f09bb89429a8ac284307";
 static Assembly asm=Assembly.GetExecutingAssembly();
 static Form ui;
 static void status(string text){ui.Text=text;ui.Refresh();Application.DoEvents();}
 static void expand(Stream s,string dest){
  using(var zip=new ZipArchive(s,ZipArchiveMode.Read)){
   int n=0;
   foreach(var entry in zip.Entries){
    string file=Path.GetFullPath(Path.Combine(dest,entry.FullName));
    if(!file.StartsWith(dest+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new Exception("Invalid archive path.");
    if(entry.Name.Length==0){Directory.CreateDirectory(file);continue;}
    Directory.CreateDirectory(Path.GetDirectoryName(file));
    using(var src=entry.Open())using(var dst=new FileStream(file,FileMode.CreateNew,FileAccess.Write)){src.CopyTo(dst);}
    if(++n%25==0)Application.DoEvents();
   }
  }
 }
 static void run(string dir,string args){
  var p=new ProcessStartInfo(Path.Combine(dir,@"runtime\python.exe"),"-I -B "+args);
  p.WorkingDirectory=dir;p.UseShellExecute=false;p.CreateNoWindow=true;
  using(var proc=Process.Start(p)){
   while(!proc.WaitForExit(150)) Application.DoEvents();
   if(proc.ExitCode!=0) throw new Exception("Runtime setup failed. See install.log in "+dir);
  }
 }
 [STAThread] static int Main(string[] args){
  bool test=args.Length==2 && args[0]=="--extract";
  bool offline=Array.IndexOf(asm.GetManifestResourceNames(),"cache.zip")>=0;
  string dest=Path.GetFullPath(test?args[1]:Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),label));
  string stage=dest+".partial-"+Guid.NewGuid().ToString("N").Substring(0,8);
  try{
   Application.EnableVisualStyles();
   if(!Environment.Is64BitOperatingSystem)throw new Exception("Requires x64 Windows.");
   if(!test && MessageBox.Show("Install "+label+" for this user?\n\n"+dest+"\n\n"+(offline?"Private offline test build. Do not redistribute.":"Downloads Python 3.15.3 from python.org and 16 pinned dependencies from PyPI.")+"\nUses a private runtime. No changes to PATH. Creates a desktop shortcut. Separate component licences apply. OGLE is optional.",label,MessageBoxButtons.OKCancel)!=DialogResult.OK)return 0;
   if(Directory.Exists(dest)||File.Exists(dest))throw new Exception("Destination exists. No changes made.\n"+dest);
   using(ui=new Form()){
    ui.Width=540;ui.Height=90;ui.StartPosition=FormStartPosition.CenterScreen;ui.ControlBox=false;
    ui.Controls.Add(new ProgressBar(){Dock=DockStyle.Fill,Style=ProgressBarStyle.Marquee});
    if(!test)ui.Show();
    status("1/4  Preparing "+label);
    using(var s=asm.GetManifestResourceStream("payload.zip"))expand(s,stage);
    string cache=Path.Combine(stage,"downloads");
    Directory.CreateDirectory(cache);
    string archive=Path.Combine(cache,"python315.zip");
    if(offline){using(var s=asm.GetManifestResourceStream("cache.zip"))expand(s,cache);}
    else{
     status("2/4  Downloading Python from python.org");
     ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
     using(var client=new WebClient()){
      var task=client.DownloadFileTaskAsync(new Uri(python),archive);
      while(!task.IsCompleted){Application.DoEvents();System.Threading.Thread.Sleep(120);}
      task.GetAwaiter().GetResult();
     }
    }
    status("2/4  Verifying and extracting Python");
    using(var stream=File.OpenRead(archive))using(var sha=SHA256.Create()){
     if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant()!=digest)throw new Exception("Python checksum mismatch.");
     stream.Position=0;expand(stream,Path.Combine(stage,"runtime"));
    }
    status("3/4  Installing verified packages. Allow several minutes.");
    run(stage,"install.py"+(offline?" --offline":""));
    status("4/4  Checking the application");
    run(stage,"start.py --check");
    Directory.Move(stage,dest);
   }
   if(!test){
    string exe=Path.Combine(dest,@"runtime\pythonw.exe");
    string shortcut=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),label+".lnk");
    if(!File.Exists(shortcut)){
     dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
     dynamic link=shell.CreateShortcut(shortcut);link.TargetPath=exe;link.Arguments="-I -B start.py";link.WorkingDirectory=dest;link.Save();
    }
    if(MessageBox.Show("Installation complete. Open "+label+"?",label,MessageBoxButtons.YesNo)==DialogResult.Yes)Process.Start(new ProcessStartInfo(exe,"-I -B start.py"){WorkingDirectory=dest});
   }
   return 0;
  }catch(Exception e){string msg=e.Message+"\nCheck available space and network access. Incomplete files, if any, are in "+stage;if(test)Console.Error.WriteLine(msg);else MessageBox.Show(msg,label);return 1;}
 }
}
