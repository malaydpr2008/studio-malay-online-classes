from django.db import models


class Theme(models.TextChoices):
    LIGHT = "light", "Light"
    SEPIA = "sepia", "Sepia"
    DARK = "dark", "Dark"
