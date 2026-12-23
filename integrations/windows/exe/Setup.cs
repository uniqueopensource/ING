using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

[assembly: AssemblyTitle("ING Setup")]
[assembly: AssemblyProduct("ING")]
[assembly: AssemblyCompany("UniqueOSS")]
[assembly: AssemblyDescription("ING 0.1.2 beta per-user MSI installer")]
[assembly: AssemblyVersion("0.1.2.0")]
[assembly: AssemblyFileVersion("0.1.2.0")]
[assembly: AssemblyInformationalVersion("0.1.2")]

namespace UniqueOSS.Ing
{
    internal static class Setup
    {
        private const string ResourceName = "UniqueOSS.ING.Setup.msi";
        private const string ExpectedSha = "024e5477799d99d465d8959879c4e504e331ee2af62c2004a725d5a27b039bfc";
        private const int ExpectedSize = 77824;

        private static bool CorrectPayload(byte[] bytes)
        {
            if (bytes.Length != ExpectedSize) return false;
            using (var sha = SHA256.Create())
            {
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant() == ExpectedSha;
            }
        }

        public static int Main(string[] args)
        {
            bool quiet = args.Length == 1 && args[0] == "--quiet";
            if (args.Length != 0 && !quiet)
            {
                Console.Error.WriteLine("Usage: ING Setup [--quiet]. Python 3.10+ required separately.");
                return 2;
            }

            string createdDirectory = null;
            string createdFile = null;
            int result = 1;
            try
            {
                byte[] bytes;
                using (var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(ResourceName))
                {
                    if (resource == null || resource.Length != ExpectedSize)
                        throw new InvalidDataException("Embedded installer size mismatch.");
                    using (var buffer = new MemoryStream())
                    {
                        resource.CopyTo(buffer);
                        bytes = buffer.ToArray();
                    }
                }
                if (!CorrectPayload(bytes)) throw new InvalidDataException("Embedded installer integrity check failed.");

                // This executable does not download or accept any installer path from its caller.
                // The unique child is restricted to the current user's local temporary location.
                var root = Path.GetFullPath(Path.GetTempPath());
                if (new Uri(root).IsUnc || root.IndexOf('"') >= 0)
                    throw new InvalidOperationException("A local temporary directory is required.");
                var child = Path.Combine(root, "ING-Setup-" + Guid.NewGuid().ToString("N"));
                if (Directory.Exists(child) || File.Exists(child))
                    throw new IOException("Temporary installer directory already exists.");
                Directory.CreateDirectory(child);
                if ((File.GetAttributes(child) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Temporary installer directory is redirected.");
                createdDirectory = child;
                var destination = Path.Combine(child, "ING-Setup-0.1.2-x64.msi");
                using (var stream = new FileStream(destination, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    createdFile = destination;
                    stream.Write(bytes, 0, bytes.Length);
                    stream.Flush();
                }
                if (!CorrectPayload(File.ReadAllBytes(destination)))
                    throw new InvalidDataException("Temporary installer integrity check failed.");

                var installer = new ProcessStartInfo
                {
                    FileName = Path.Combine(Environment.SystemDirectory, "msiexec.exe"),
                    Arguments = "/i \"" + destination + "\" /norestart" + (quiet ? " /qn" : ""),
                    UseShellExecute = false,
                    WorkingDirectory = child
                };
                using (var process = Process.Start(installer))
                {
                    if (process == null) throw new InvalidOperationException("Windows Installer did not start.");
                    process.WaitForExit();
                    result = process.ExitCode;
                }
                if (result != 0) Console.Error.WriteLine("Windows Installer returned exit code " + result + ".");
            }
            catch (Exception error)
            {
                Console.Error.WriteLine("ING Setup: " + error.Message);
                result = 1;
            }
            finally
            {
                // Never recursively delete or touch an existing application/data folder.
                try
                {
                    if (createdFile != null) File.Delete(createdFile);
                    if (createdDirectory != null) Directory.Delete(createdDirectory, false);
                }
                catch (IOException error)
                {
                    Console.Error.WriteLine("Temporary installer cleanup failed: " + error.Message);
                    if (result == 0) result = 1;
                }
                catch (UnauthorizedAccessException error)
                {
                    Console.Error.WriteLine("Temporary installer cleanup failed: " + error.Message);
                    if (result == 0) result = 1;
                }
            }
            return result;
        }
    }
}
