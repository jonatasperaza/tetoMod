// Ferramenta de estudo da fase 1: lê os paks do jogo (somente leitura) e grava em extracted/.
using CUE4Parse.Compression;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;
using CUE4Parse_Conversion.Textures;
using CUE4Parse.FileProvider;
using CUE4Parse.MappingsProvider;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Versions;
using Newtonsoft.Json;
using Serilog;

Log.Logger = new LoggerConfiguration().MinimumLevel.Information().WriteTo.Console().CreateLogger();
CUE4Parse.CUE4ParseLog.UseLogger(Log.Logger);

const string Game = @"C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK";
var paks = Path.Combine(Game, @"PUKEY_GODDESS_SHOT_TRICK\Content\Paks");
var exe = Path.Combine(Game, @"PUKEY_GODDESS_SHOT_TRICK\Binaries\Win64\PUKEY_GODDESS_SHOT_TRICK-Win64-Shipping.exe");
const string Extracted = @"C:\Users\User\dev\pessoal\tetoMod\extracted";
var outRoot = Environment.GetEnvironmentVariable("OUT_DIR") ?? Extracted;
Directory.CreateDirectory(outRoot);
var usmap = Path.Combine(Extracted, "Mappings.usmap");

switch (args.ElementAtOrDefault(0))
{
    case "usmap":
        Console.WriteLine(UsmapGenerator.Generate(exe, usmap, EUsmapCompressionMethod.None) ? $"OK {usmap}" : "FALHOU");
        return;
    case "list":
    {
        using var p = Open();
        File.WriteAllLines(Path.Combine(outRoot, "filelist.txt"), p.Files.Keys.Order());
        Console.WriteLine($"{p.Files.Count} arquivos -> extracted/filelist.txt");
        return;
    }
    case "json":
    {
        using var p = Open();
        foreach (var path in args.Skip(1))
        {
            var pkg = p.LoadPackage(path);
            var dst = Path.Combine(outRoot, "json", path.TrimStart('/') + ".json");
            Directory.CreateDirectory(Path.GetDirectoryName(dst)!);
            File.WriteAllText(dst, JsonConvert.SerializeObject(pkg.GetExports(), Formatting.Indented));
            Console.WriteLine($"OK {dst}");
        }
        return;
    }
    case "export":
    {
        // export <prefixo>... : para cada arquivo cujo caminho começa com um prefixo,
        // grava JSON dos exports, PNG das texturas e os arquivos crus (mp4, wav, bnk...).
        using var p = Open();
        var opts = new ExportOptions();
        int ok = 0, fail = 0;
        foreach (var (path, _) in p.Files.Where(f => args.Skip(1).Any(a => f.Key.StartsWith(a, StringComparison.OrdinalIgnoreCase))).OrderBy(f => f.Key))
        {
            try
            {
                var ext = Path.GetExtension(path).ToLowerInvariant();
                var baseOut = Path.Combine(outRoot, "files", path);
                Directory.CreateDirectory(Path.GetDirectoryName(baseOut)!);
                if (ext is ".uexp" or ".ubulk" or ".uptnl") continue;
                if (ext is ".uasset" or ".umap")
                {
                    var pkg = p.LoadPackage(path);
                    var exports = pkg.GetExports().ToList();
                    File.WriteAllText(baseOut + ".json", JsonConvert.SerializeObject(exports, Formatting.Indented));
                    foreach (var tex in exports.OfType<UTexture2D>())
                    {
                        var bmp = tex.Decode(opts);
                        if (bmp == null) continue;
                        var bytes = bmp.Encode(opts, out var e);
                        File.WriteAllBytes(Path.ChangeExtension(baseOut, null) + (exports.Count > 1 ? "." + tex.Name : "") + "." + e, bytes);
                    }
                }
                else
                {
                    File.WriteAllBytes(baseOut, p.SaveAsset(path));
                }
                ok++;
            }
            catch (Exception ex) { fail++; Console.WriteLine($"FALHA {path}: {ex.Message}"); }
        }
        Console.WriteLine($"export: {ok} ok, {fail} falhas");
        return;
    }
    case "rawmip":
    {
        // rawmip <pacote> <saida> : grava os bytes crus do mip 0 (formato GPU, ex. BC7/DXT5)
        using var p = Open();
        var tex = p.LoadPackage(args[1]).GetExports().OfType<UTexture2D>().First();
        var mip = tex.GetFirstMip()!;
        File.WriteAllBytes(args[2], mip.BulkData.Data!);
        Console.WriteLine($"{tex.Name} {tex.Format} {mip.SizeX}x{mip.SizeY} {mip.BulkData.Data!.Length} bytes");
        return;
    }
    case "rawmips":
    {
        // rawmips <lista.txt> <pasta> : em lote. Para cada pacote da lista grava <nome>.bin (mip 0 cru)
        // e um index.json com formato e tamanho de cada textura.
        using var p = Open();
        Directory.CreateDirectory(args[2]);
        var index = new Dictionary<string, object>();
        foreach (var path in File.ReadAllLines(args[1]).Where(l => l.Trim().Length > 0))
        {
            var tex = p.LoadPackage(path.Trim()).GetExports().OfType<UTexture2D>().First();
            var mip = tex.GetFirstMip()!;
            File.WriteAllBytes(Path.Combine(args[2], tex.Name + ".bin"), mip.BulkData.Data!);
            index[tex.Name] = new { package = path.Trim(), format = tex.Format.ToString(), w = mip.SizeX, h = mip.SizeY, mips = tex.PlatformData.Mips.Length, bytes = mip.BulkData.Data!.Length };
        }
        File.WriteAllText(Path.Combine(args[2], "index.json"), JsonConvert.SerializeObject(index, Formatting.Indented));
        Console.WriteLine($"rawmips: {index.Count} texturas -> {args[2]}");
        return;
    }
    default:
        Console.WriteLine("uso: usmap | list | json <pacote>... | export <prefixo>... | rawmip <pacote> <saida> | rawmips <lista> <pasta>");
        return;
}

DefaultFileProvider Open()
{
    OodleHelper.Initialize(Path.Combine(AppContext.BaseDirectory, OodleHelper.OODLE_NAME_OLD));
    // MOD_DIR (opcional): pasta com paks de mod montados por cima do jogo, para conferir a substituição.
    var mod = Environment.GetEnvironmentVariable("MOD_DIR");
    var extra = string.IsNullOrEmpty(mod) ? Array.Empty<DirectoryInfo>() : new[] { new DirectoryInfo(mod) };
    var p = new DefaultFileProvider(new DirectoryInfo(paks), extra, SearchOption.TopDirectoryOnly, new VersionContainer(EGame.GAME_UE5_8), StringComparer.OrdinalIgnoreCase);
    if (File.Exists(usmap)) p.MappingsContainer = new FileUsmapTypeMappingsProvider(usmap);
    p.Initialize();
    p.Mount();
    return p;
}
