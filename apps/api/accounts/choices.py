from django.db import models


class Theme(models.TextChoices):
    LIGHT = "light", "Light"
    SEPIA = "sepia", "Sepia"
    DARK = "dark", "Dark"


class EditorFont(models.TextChoices):
    """`editor_prefs.font` (data-model.md §2)."""

    LITERATA = "literata", "Literata"
    SOURCE_SERIF = "source_serif", "Source Serif"
    NOTO_SERIF_DEVANAGARI = "noto_serif_devanagari", "Noto Serif Devanagari"
    JETBRAINS_MONO = "jetbrains_mono", "JetBrains Mono"


class PageWidth(models.TextChoices):
    """`editor_prefs.page_width` (data-model.md §2)."""

    NARROW = "narrow", "Narrow"
    MEDIUM = "medium", "Medium"
    WIDE = "wide", "Wide"
