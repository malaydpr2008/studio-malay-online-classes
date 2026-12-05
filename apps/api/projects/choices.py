from django.db import models


class ProjectRole(models.TextChoices):
    OWNER = "owner", "Owner"
    EDITOR = "editor", "Editor"
    ILLUSTRATOR = "illustrator", "Illustrator"
    READER = "reader", "Reader"


class ProjectModule(models.TextChoices):
    NOVEL = "novel", "Novel"
    COMIC = "comic", "Comic"
    FILM = "film", "Film"  # refused with `module_not_available` until the Film slices ship
