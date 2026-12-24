// SPDX-License-Identifier: GPL-2.0-or-later
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Package the existing PPSS44 mark in Android's legacy, adaptive and themed sizes. */
class Icons {
    private static void write(Path target, BufferedImage logo, int side, int mark, boolean fill) throws Exception {
        if (!Files.isRegularFile(target)) throw new IllegalStateException(target.toString());
        BufferedImage image = new BufferedImage(side, side, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = image.createGraphics();
        if (fill) {
            g.setColor(new Color(0x031a64));
            g.fillRect(0, 0, side, side);
        }
        if (mark > 0) {
            g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BICUBIC);
            int pad = (side - mark) / 2;
            g.drawImage(logo, pad, pad, mark, mark, null);
        }
        g.dispose();
        ImageIO.write(image, "png", target.toFile());
    }

    public static void main(String[] args) throws Exception {
        BufferedImage logo = ImageIO.read(Path.of("app/assets/logo.png").toFile());
        Path res = Path.of(args[0], "res");
        write(res.resolve("drawable-nodpi/bachata_logo.png"), logo, 512, 512, false);
        String[] densities = {"mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"};
        int[] scale = {2, 3, 4, 6, 8};
        for (int i = 0; i < densities.length; i++) {
            Path dir = res.resolve("mipmap-" + densities[i]);
            int s = scale[i];
            write(dir.resolve("ic_launcher.png"), logo, 24*s, 21*s, true);
            write(dir.resolve("ic_launcher_background.png"), logo, 54*s, 0, true);
            write(dir.resolve("ic_launcher_foreground.png"), logo, 54*s, 32*s, false);
            Files.copy(dir.resolve("ic_launcher_foreground.png"), dir.resolve("ic_launcher_monochrome.png"),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
    }
}
