using System.Drawing.Drawing2D;
using System.Drawing.Imaging;

namespace GbaToPsp;

internal sealed class MainForm : Form
{
    private readonly TextBox title = new();
    private readonly TextBox rom = new();
    private readonly TextBox bios = new();
    private readonly TextBox icon = new();
    private readonly TextBox information = new();
    private readonly TextBox background = new();
    private readonly TextBox video = new();
    private readonly TextBox sound = new();
    private readonly TextBox output = new();
    private readonly CheckBox homeHook = new();
    private readonly CheckBox tvOut = new();
    private readonly Label status = new();
    private readonly Button build = new();
    private readonly PictureBox iconPreview = CreatePreviewBox();
    private readonly PictureBox informationPreview = CreatePreviewBox();
    private readonly PictureBox backgroundPreview = CreatePreviewBox();
    private readonly Label previewTitle = new();

    public MainForm()
    {
        Text = "GBA a PSP";
        Width = 1140;
        Height = 690;
        MinimumSize = new Size(900, 570);
        StartPosition = FormStartPosition.CenterScreen;
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(244, 247, 251);

        var split = new SplitContainer { Dock = DockStyle.Fill };
        Controls.Add(split);
        Shown += (_, _) =>
        {
            split.Panel1MinSize = 450;
            split.Panel2MinSize = 300;
            split.SplitterDistance = Math.Clamp(650, split.Panel1MinSize, split.Width - split.Panel2MinSize);
        };

        var table = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 3, Padding = new Padding(18), AutoScroll = true };
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 170));
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 105));
        split.Panel1.Controls.Add(table);

        AddRow(table, 0, "Titulo", title);
        AddRow(table, 1, "Juego .gba", rom, "ROM GBA|*.gba");
        AddRow(table, 2, "BIOS GBA (16 KiB)", bios, "BIOS GBA|*.bin");
        AddRow(table, 3, "Icono (opcional)", icon, "Imagen PNG|*.png");
        AddRow(table, 4, "Informacion (opcional)", information, "Imagen PNG|*.png");
        AddRow(table, 5, "Fondo (opcional)", background, "Imagen PNG|*.png");
        AddRow(table, 6, "Video (opcional)", video, "Video PMF|*.pmf");
        AddRow(table, 7, "Sonido (opcional)", sound, "Audio MP3 o AT3|*.mp3;*.at3");
        AddRow(table, 8, "Carpeta de salida", output, directory: true);

        var options = new FlowLayoutPanel { AutoSize = true, Dock = DockStyle.Fill };
        homeHook.Text = "Activar boton HOME";
        tvOut.Text = "Salida TV (PSP-2000)";
        options.Controls.Add(homeHook);
        options.Controls.Add(tvOut);
        table.Controls.Add(options, 0, 9);
        table.SetColumnSpan(options, 3);

        var note = new Label
        {
            Text = "Selecciona una copia local del juego y un BIOS propio fuera del proyecto. " +
                   "El EBOOT incluye el emulador y abre el juego directamente. Un MP3 se convierte automaticamente al audio de PSP.",
            AutoSize = true, MaximumSize = new Size(660, 0), ForeColor = Color.DarkSlateGray,
            Padding = new Padding(0, 12, 0, 12)
        };
        table.Controls.Add(note, 0, 10);
        table.SetColumnSpan(note, 3);

        var bottom = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.LeftToRight };
        build.Text = "Crear EBOOT.PBP";
        build.AutoSize = true;
        build.BackColor = Color.FromArgb(32, 112, 190);
        build.ForeColor = Color.White;
        build.FlatStyle = FlatStyle.Flat;
        build.Padding = new Padding(8, 3, 8, 3);
        build.Click += BuildClicked;
        status.AutoSize = true;
        status.Padding = new Padding(12, 8, 0, 0);
        bottom.Controls.Add(build);
        bottom.Controls.Add(status);
        table.Controls.Add(bottom, 0, 11);
        table.SetColumnSpan(bottom, 3);

        BuildPreviewPanel(split.Panel2);
        output.Text = Path.Combine(FindProjectRoot(), "out");
        rom.TextChanged += (_, _) =>
        {
            if (string.IsNullOrWhiteSpace(title.Text) && File.Exists(rom.Text))
                title.Text = Path.GetFileNameWithoutExtension(rom.Text);
        };
        title.TextChanged += (_, _) => previewTitle.Text = string.IsNullOrWhiteSpace(title.Text) ? "VISTA PREVIA PSP" : title.Text.ToUpperInvariant();
        icon.TextChanged += (_, _) => UpdatePreview(iconPreview, icon.Text, 144, 80, "ICON0.PNG");
        information.TextChanged += (_, _) => UpdatePreview(informationPreview, information.Text, 480, 272, "PIC0.PNG");
        background.TextChanged += (_, _) => UpdatePreview(backgroundPreview, background.Text, 480, 272, "PIC1.PNG");
        FormClosed += (_, _) => DisposePreviews();
        UpdatePreview(iconPreview, null, 144, 80, "ICON0.PNG");
        UpdatePreview(informationPreview, null, 480, 272, "PIC0.PNG");
        UpdatePreview(backgroundPreview, null, 480, 272, "PIC1.PNG");
    }

    private void BuildPreviewPanel(Control panel)
    {
        var card = new GroupBox { Text = " Vista previa en PSP ", Dock = DockStyle.Fill, Padding = new Padding(14) };
        panel.Controls.Add(card);
        var layout = new TableLayoutPanel { Dock = DockStyle.Fill, RowCount = 3 };
        layout.RowStyles.Add(new RowStyle(SizeType.Absolute, 42));
        layout.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        layout.RowStyles.Add(new RowStyle(SizeType.Absolute, 38));
        card.Controls.Add(layout);
        previewTitle.Text = "VISTA PREVIA PSP";
        previewTitle.Dock = DockStyle.Fill;
        previewTitle.TextAlign = ContentAlignment.MiddleCenter;
        previewTitle.Font = new Font(Font, FontStyle.Bold);
        previewTitle.ForeColor = Color.FromArgb(33, 95, 164);
        layout.Controls.Add(previewTitle, 0, 0);

        var tabs = new TabControl { Dock = DockStyle.Fill, Appearance = TabAppearance.Buttons, SizeMode = TabSizeMode.FillToRight };
        tabs.TabPages.Add(CreatePreviewTab("ICONO  144 x 80", iconPreview));
        tabs.TabPages.Add(CreatePreviewTab("INFORMACION  480 x 272", informationPreview));
        tabs.TabPages.Add(CreatePreviewTab("FONDO  480 x 272", backgroundPreview));
        layout.Controls.Add(tabs, 0, 1);

        var hint = new Label
        {
            Text = "La vista usa el mismo ajuste de tamano del EBOOT.",
            Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Color.DimGray
        };
        layout.Controls.Add(hint, 0, 2);
    }

    private static TabPage CreatePreviewTab(string caption, PictureBox preview)
    {
        var tab = new TabPage(caption) { BackColor = Color.FromArgb(20, 25, 38), Padding = new Padding(8) };
        tab.Controls.Add(preview);
        return tab;
    }

    private static PictureBox CreatePreviewBox() => new()
    {
        Dock = DockStyle.Fill, SizeMode = PictureBoxSizeMode.Zoom, BackColor = Color.Black,
        BorderStyle = BorderStyle.FixedSingle
    };

    private static string FindProjectRoot()
    {
        DirectoryInfo? directory = new(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "README.md"))) return directory.FullName;
            directory = directory.Parent;
        }
        return Environment.CurrentDirectory;
    }

    private static void AddRow(TableLayoutPanel table, int index, string label, TextBox box,
        string? filter = null, bool directory = false)
    {
        table.RowStyles.Add(new RowStyle(SizeType.Absolute, 45));
        var caption = new Label { Text = label, AutoSize = true, Anchor = AnchorStyles.Left };
        box.Dock = DockStyle.Fill;
        box.Margin = new Padding(0, 4, 8, 4);
        var browse = new Button { Text = "Buscar...", Dock = DockStyle.Fill };
        browse.Click += (_, _) =>
        {
            if (directory)
            {
                using var dialog = new FolderBrowserDialog();
                if (Directory.Exists(box.Text)) dialog.InitialDirectory = box.Text;
                if (dialog.ShowDialog() == DialogResult.OK) box.Text = dialog.SelectedPath;
            }
            else
            {
                using var dialog = new OpenFileDialog { Filter = filter ?? "Todos los archivos|*.*" };
                if (File.Exists(box.Text)) dialog.FileName = box.Text;
                if (dialog.ShowDialog() == DialogResult.OK) box.Text = dialog.FileName;
            }
        };
        table.Controls.Add(caption, 0, index);
        table.Controls.Add(box, 1, index);
        table.Controls.Add(browse, 2, index);
    }

    private static void UpdatePreview(PictureBox target, string? path, int width, int height, string name)
    {
        Image next;
        try
        {
            using Image? source = !string.IsNullOrWhiteSpace(path) && File.Exists(path) ? Image.FromFile(path) : null;
            using var image = new Bitmap(width, height, PixelFormat.Format32bppArgb);
            using (Graphics graphics = Graphics.FromImage(image))
            {
                graphics.Clear(Color.Black);
                if (source is not null)
                {
                    graphics.InterpolationMode = InterpolationMode.HighQualityBicubic;
                    double scale = Math.Min((double)width / source.Width, (double)height / source.Height);
                    int drawWidth = (int)Math.Round(source.Width * scale);
                    int drawHeight = (int)Math.Round(source.Height * scale);
                    graphics.DrawImage(source, (width - drawWidth) / 2, (height - drawHeight) / 2, drawWidth, drawHeight);
                }
                else
                {
                    using var font = new Font("Segoe UI", Math.Max(9, width / 23f), FontStyle.Bold);
                    using var brush = new SolidBrush(Color.FromArgb(170, 190, 210));
                    var format = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
                    graphics.DrawString($"Selecciona {name}", font, brush, new RectangleF(0, 0, width, height), format);
                }
            }
            next = (Image)image.Clone();
        }
        catch
        {
            next = new Bitmap(width, height);
        }
        Image? previous = target.Image;
        target.Image = next;
        previous?.Dispose();
    }

    private void DisposePreviews()
    {
        foreach (PictureBox preview in new[] { iconPreview, informationPreview, backgroundPreview })
        {
            preview.Image?.Dispose();
            preview.Image = null;
        }
    }

    private async void BuildClicked(object? sender, EventArgs args)
    {
        string root = FindProjectRoot();
        var options = new PackageOptions(title.Text, rom.Text, bios.Text,
            Path.Combine(root, "vendor", "gpsp-kai"),
            Path.Combine(root, "native", "build", "gpsp_bundle.elf"), output.Text,
            icon.Text, information.Text, background.Text, video.Text, sound.Text,
            homeHook.Checked, tvOut.Checked);
        build.Enabled = false;
        status.Text = "Creando paquete...";
        try
        {
            string result = await Task.Run(() => PackageBuilder.Build(options));
            status.Text = "Paquete creado.";
            MessageBox.Show(this, $"EBOOT creado en:\n{result}", "GBA a PSP", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
        catch (Exception exception)
        {
            status.Text = "No se creo el paquete.";
            MessageBox.Show(this, exception.Message, "GBA a PSP", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
        finally { build.Enabled = true; }
    }
}
