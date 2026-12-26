using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
[assembly:System.Reflection.AssemblyTitle("拾页资料库")]
[assembly:System.Reflection.AssemblyProduct("拾页资料库")]
class YCLauncher {
 [STAThread] static void Main(string[] args) {
  string folder=AppDomain.CurrentDomain.BaseDirectory;
  try {
   var p=new ProcessStartInfo(Path.Combine(folder,@"shell\YCStudyDesk.exe"),Array.IndexOf(args,"--background")>=0?"--background":"");
   p.EnvironmentVariables.Remove("ELECTRON_RUN_AS_NODE");
   p.UseShellExecute=false;p.WorkingDirectory=folder;Process.Start(p);
  }catch(Exception e){MessageBox.Show(e.Message,"拾页");}
 }
}
