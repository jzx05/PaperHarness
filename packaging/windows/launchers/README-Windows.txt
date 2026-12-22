Figo for Windows
================

1. Put this folder somewhere you can write to, such as
   C:\Users\<you>\Figo  (avoid Program Files unless you installed with the
   setup program). Non-ASCII paths such as 科研项目 work.

2. Double-click "Start Figo.cmd". The first time it opens two files in
   Notepad:
   - data\config.toml        image model and judge keys (see config.example.toml)
   - pi-agent\models.json    pi's chat-model key (see models.example.json)
   Save both, then press any key in the black window.

3. In pi, type:  /figo-paper  <arXiv ID, PDF, LaTeX folder, or an .md idea>

"Figo Web.cmd" opens the browser front end instead (figo web).
"Figo Doctor.cmd" checks the environment: config, keys, browser, pi.

Notes
- Nothing is installed system-wide and no admin rights are needed. To remove
  Figo, delete this folder.
- Windows may warn that the program is from an unknown publisher because the
  files are not code-signed: choose "More info" -> "Run anyway". The release
  page lists the SHA-256 of each download.
- Formula typesetting (XeLaTeX) is optional: install TeX Live for Windows and
  figo finds xelatex and dvisvgm on PATH. Without it, formulas are skipped
  and the report says so.
- The exemplar library is not bundled (it is large). Pull it when needed:
  in pi run  /figo-library pull
