using GbaToPsp;
using System.Text;

string root = Path.Combine(Path.GetTempPath(), "GbaToPsp-Smoke-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
try
{
    string rom = Path.Combine(root, "test.gba");
    string bios = Path.Combine(root, "gba_bios.bin");
    string elf = Path.Combine(root, "gpsp_bundle.elf");
    string source = Path.Combine(root, "source");
    Directory.CreateDirectory(Path.Combine(source, "cfg"));
    Directory.CreateDirectory(Path.Combine(source, "font"));
    Directory.CreateDirectory(Path.Combine(source, "obj"));
    File.WriteAllBytes(rom, [1, 2, 3, 4]);
    File.WriteAllBytes(bios, new byte[16384]);
    File.WriteAllText(Path.Combine(source, "cfg", "dir.cfg"), "test");
    File.WriteAllText(Path.Combine(source, "cfg", "english.fnt"), "test");
    File.WriteAllText(Path.Combine(source, "cfg", "english.msg"), "test");
    File.WriteAllText(Path.Combine(source, "font", "5x10rk.fbm"), "test");
    File.WriteAllText(Path.Combine(source, "font", "knj10.fbm"), "test");
    File.WriteAllText(Path.Combine(source, "game_config.txt"), "test");
    File.WriteAllBytes(Path.Combine(source, "obj", "homehook.prx"), [1]);
    File.WriteAllBytes(Path.Combine(source, "obj", "dvemgr.prx"), [1]);
    byte[] fakeElf = new byte[64];
    fakeElf[0] = 0x7F;
    fakeElf[1] = (byte)'E';
    fakeElf[2] = (byte)'L';
    fakeElf[3] = (byte)'F';
    fakeElf[18] = 8;
    File.WriteAllBytes(elf, fakeElf.Concat(Encoding.ASCII.GetBytes("G2PS_BOOTSTRAP_V1")).ToArray());

    var options = new PackageOptions("Juego de prueba", rom, bios, source, elf,
        Path.Combine(root, "out"), null, null, null, null, null, false, false);
    string output = PackageBuilder.Build(options);
    using var stream = File.OpenRead(output);
    using var reader = new BinaryReader(stream);
    Check(reader.ReadByte() == 0 && Encoding.ASCII.GetString(reader.ReadBytes(3)) == "PBP", "cabecera PBP");
    Check(reader.ReadUInt32() == 0x00010000, "version PBP");
    uint[] offsets = Enumerable.Range(0, 8).Select(_ => reader.ReadUInt32()).ToArray();
    Check(offsets[0] == 40 && offsets.SequenceEqual(offsets.Order()), "offsets PBP");
    stream.Position = offsets[0];
    Check(reader.ReadUInt32() == 0x46535000, "PARAM.SFO");
    Check(offsets[7] == stream.Length, "DATA.PSAR vacio");
    Check(offsets[7] - offsets[6] == new FileInfo(elf).Length, "DATA.PSP contiene solo el ELF");
    stream.Position = offsets[6];
    Check(reader.ReadBytes((int)(offsets[7] - offsets[6])).SequenceEqual(File.ReadAllBytes(elf)), "ELF sin recursos duplicados");
    string outputDirectory = Path.GetDirectoryName(output)!;
    Check(!File.Exists(Path.Combine(outputDirectory, ".g2ps-id")), "sin marcador de archivo duplicado");
    Check(File.ReadAllBytes(Path.Combine(outputDirectory, "gba_bios.bin")).Length == 16384, "BIOS preparada");
    Check(File.ReadAllBytes(Path.Combine(outputDirectory, "GBA", "ROM", "game.gba")).SequenceEqual(new byte[] { 1, 2, 3, 4 }), "ROM preparada");
    Check(new FileInfo(Path.Combine(outputDirectory, "credits.raw")).Length == 480 * 272 * 2, "imagen de carga preparada");
    Check(Directory.Exists(Path.Combine(outputDirectory, "GBA", "SAV")), "carpeta de guardados preparada");

    string incompatibleSound = Path.Combine(root, "incompatible.at3");
    File.WriteAllBytes(incompatibleSound,
        [.. Encoding.ASCII.GetBytes("RIFF"), 0, 0, 0, 0, .. Encoding.ASCII.GetBytes("WAVEfmt "), 16, 0, 0, 0, 0xFE, 0xFF, 0, 0]);
    bool rejectedSound = false;
    try { PackageBuilder.Build(options with { Title = "Sonido incompatible", SoundPath = incompatibleSound }); }
    catch (ArgumentException) { rejectedSound = true; }
    Check(rejectedSound, "AT3 incompatible rechazado");

    File.WriteAllBytes(elf, fakeElf);
    bool rejected = false;
    try { PackageBuilder.Build(options with { Title = "Otro juego" }); }
    catch (ArgumentException) { rejected = true; }
    Check(rejected, "gpSP original rechazado");
    Console.WriteLine("OK: PBP ligero, recursos externos y validacion del ejecutable.");
}
finally
{
    Directory.Delete(root, recursive: true);
}

static void Check(bool condition, string message)
{
    if (!condition) throw new Exception("Fallo: " + message);
}
