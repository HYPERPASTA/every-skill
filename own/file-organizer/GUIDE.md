---
name: file-organizer
description: Sort, rename and de-duplicate a messy folder safely, with a plan first and a way back.
---
# File organizer

1. **Look first.** List the folder with sizes, dates and types. Count files per type and per year. Open a few unclear files; do not guess from the name alone.
2. **Leave alone:** program folders, anything inside a git repository, sync folders of other apps, hidden and system files, and shortcuts.
3. **Propose a plan** as a short table: old place, new place, reason. Use at most 8 top folders named after how the person looks for things (Taxes, School, Photos 2026), not after file types, unless they ask for types.
4. **Names:** `YYYY-MM-DD topic detail.ext`. Take the date from the content or photo data before the file date. Keep the original name when it carries meaning.
5. **Duplicates:** same size first, then same hash (`Get-FileHash` or `sha256sum`). Same name is not proof. Move extras to a `_duplicates` folder; do not delete them.
6. **Get a yes** for the plan, then move in small groups. Never overwrite: on a name clash add ` (2)`.
7. **Write an undo file** (`undo-moves.csv` with new path, old path) before the first move and add each move to it.
8. **Check:** the number of files and the total size before and after must match. Report both, plus what was left alone and why.
