# PythonStack PDF Reader

Een eenvoudige desktopapp om PDF-bestanden te openen, pagina's te bekijken en
in en uit te zoomen.

## Installeren en starten

Voer vanuit deze map uit:

```bash
python -m pip install .
pdf-reader
```

Je kunt ook direct een PDF-bestand meegeven:

```bash
pdf-reader pad/naar/bestand.pdf
```

Scroll met het muiswiel door de pagina; aan het begin of einde van een pagina
ga je daarmee naar de vorige of volgende pagina. Openen en navigeren kan ook
met `Ctrl+O` en de pijltjestoetsen. Gebruik `+` en `-` om te zoomen. De app
gebruikt Tkinter voor het venster, PyMuPDF voor het renderen van PDF-pagina's en
Pillow voor de afbeeldingweergave. Tkinter moet beschikbaar zijn in je
Python-installatie.
