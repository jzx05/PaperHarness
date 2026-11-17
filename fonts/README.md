# Fonts

Fonts that travel with the checkout, so a run needs no system fonts. All are
free to redistribute; each family's license sits beside it.

| Files | Family | License | Used for |
|---|---|---|---|
| `texgyretermes-{regular,bold}.ttf` | TeX Gyre Termes 2.004 (Times-like serif), converted to TrueType | `GUST-FONT-LICENSE.txt` | The figure's text: embedded in every pack (`paperharness/fonts/files.py`) |
| `Arimo-{Regular,Bold}.ttf` | Arimo 1.33 (sans-serif, Arial's widths) | `Arimo-LICENSE.txt` (SIL OFL 1.1) | Optional; not used by the code yet |
| `Inter-{Regular,Italic,SemiBold,Bold,BoldItalic,ExtraBold}.ttf` | Inter 4.0 (sans-serif) | `Inter-LICENSE.txt` (SIL OFL 1.1) | Optional; not used by the code yet |

Arimo and Inter come from ResearchStudio-Reel's poster assets
(`reference/reel/paper2poster/assets/fonts`). The Termes files are made from
the OpenType release by `paperharness/fonts/files.py`; the others are TrueType
already, so Chromium embeds them in a PDF as they are.
