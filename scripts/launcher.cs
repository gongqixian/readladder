using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Threading;
using System.Windows.Forms;

class ReadLadderLauncher
{
    const string Url = "http://127.0.0.1:8770/";
    static string Root;
    static string LogPath = @"C:\Users\Public\ReadLadder-launcher.log";

    static void Log(string s)
    {
        try { File.AppendAllText(LogPath, DateTime.Now.ToString("s") + " " + s + "\r\n"); } catch { }
        Console.WriteLine(s);
    }

    static bool Healthy()
    {
        try
        {
            using (var c = new System.Net.Sockets.TcpClient())
            {
                var ar = c.BeginConnect("127.0.0.1", 8770, null, null);
                if (!ar.AsyncWaitHandle.WaitOne(700)) return false;
                c.EndConnect(ar);
                return true;
            }
        }
        catch { return false; }
    }

    static void Open()
    {
        try { Process.Start(new ProcessStartInfo(Url) { UseShellExecute = true }); }
        catch (Exception ex) { Log("open failed: " + ex.Message); }
    }

    [STAThread]
    static void Main()
    {
        Root = Path.GetDirectoryName(Application.ExecutablePath);
        Log("start root=" + Root);
        if (Healthy()) { Log("already healthy"); Open(); return; }

        string py = Path.Combine(Root, @"python\pythonw.exe");
        if (!File.Exists(py)) py = Path.Combine(Root, @".venv\Scripts\pythonw.exe");
        if (!File.Exists(py)) py = "pythonw.exe";
        string script = Path.Combine(Root, @"scripts\start_platform.py");
        Log("py=" + py + " exists=" + File.Exists(py));
        Log("script=" + script + " exists=" + File.Exists(script));
        if (!File.Exists(script))
        {
            MessageBox.Show("找不到 scripts\\start_platform.py。\n请把整个 ReadLadder 文件夹一起解压，不要只复制 exe。",
                "ReadLadder", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }

        var psi = new ProcessStartInfo(py, "\"" + script + "\" 8770");
        psi.WorkingDirectory = Root;
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        try { var p = Process.Start(psi); Log("spawned pid=" + (p == null ? "null" : p.Id.ToString())); }
        catch (Exception ex)
        {
            Log("spawn failed: " + ex.ToString());
            MessageBox.Show("启动失败：" + ex.Message + "\n\n请确认 ReadLadder\\python\\pythonw.exe 存在。",
                "ReadLadder", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }

        for (int i = 0; i < 60; i++)
        {
            Thread.Sleep(500);
            if (Healthy()) { Log("healthy after " + (i * 500) + "ms"); Open(); return; }
        }
        Log("timeout");
        MessageBox.Show("平台 30 秒内没有起来。\n\n请查看 ReadLadder\\scripts\\start_platform.py 是否能运行，或把本窗口截图发给开发者。",
            "ReadLadder", MessageBoxButtons.OK, MessageBoxIcon.Warning);
    }
}