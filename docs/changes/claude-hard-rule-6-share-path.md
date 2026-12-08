PATCH
Hard Rule 6 now allows only the user-confirmed install of a PnP.PowerShell.1.12.0.nupkg from a NIPR file-share path the Administrator sets at the top of the script (checked against the official PSGallery hash, extracted to the user Modules folder). The PSGallery bootstrap clause of 2026-12-06 is removed. The text is Ion's approved Hard Rule 6 with that clause removed.
A project takes it with the sync; Ion's own copy of the text then equals the kit's. App code that still uses the online install must be changed by that project.
