PATCH
PSScriptAnalyzerSettings.psd1: IgnoreTypes now also lists the nine WinRT types the OCR helper uses (Windows.Media.Ocr.OcrEngine and OcrResult, and seven Windows.Graphics.Imaging types). The WinForms types were already listed.
check_app_ui.py: no change. RE_LOCKED already accepts "<!-- locked: owner YYYY-MM-DD -->" and the self-test (_ui16_locked_checks) covers the locked line, a following line and a marker without a date.
