from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    first_name = models.CharField(
        max_length=100,
        blank=True
    )

    last_name = models.CharField(
        max_length=100,
        blank=True
    )

    bio = models.TextField(
        max_length=500,
        blank=True
    )

    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.user.username


class Game(models.Model):
    name = models.CharField(max_length=100, unique=True)
    genre = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)

    logo = models.ImageField(
        upload_to='games/',
        blank=True,
        null=True
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Gra"
        verbose_name_plural = "Gry"

    def __str__(self):
        return self.name


class Organizer(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)

    logo = models.ImageField(
        upload_to='organizers/',
        blank=True,
        null=True
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Organizator"
        verbose_name_plural = "Organizatorzy"

    def __str__(self):
        return self.name


class Team(models.Model):
    name = models.CharField(
        max_length=150,
        unique=True,
        verbose_name="Nazwa drużyny"
    )

    tag = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Tag drużyny"
    )

    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE
    )

    description = models.TextField(
        blank=True,
        verbose_name="Opis drużyny"
    )

    country = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Kraj"
    )

    website = models.URLField(
        blank=True,
        verbose_name="Strona internetowa"
    )

    logo = models.ImageField(
        upload_to="teams/",
        blank=True,
        null=True,
        verbose_name="Logo drużyny"
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Drużyna"
        verbose_name_plural = "Drużyny"

    def __str__(self):
        if self.tag:
            return f"{self.name} [{self.tag}]"
        return self.name


class Event(models.Model):
    class EventType(models.TextChoices):
        TOURNAMENT = "TOURNAMENT", "Turniej"
        LEAGUE = "LEAGUE", "Liga"
        OTHER = "OTHER", "Inne"

    class EventStatus(models.TextChoices):
        UPCOMING = "UPCOMING", "Nadchodzące"
        ONGOING = "ONGOING", "W trakcie"
        FINISHED = "FINISHED", "Zakończone"

    title = models.CharField(max_length=200)
    description = models.TextField()
    game = models.ForeignKey(
        Game,
        on_delete=models.PROTECT,
        related_name="events",
    )
    organizer = models.ForeignKey(
        Organizer,
        on_delete=models.PROTECT,
        related_name="events",
    )
    teams = models.ManyToManyField(
        Team,
        blank=True,
        related_name="events",
        verbose_name="Drużyny"
    )
    event_type = models.CharField(
        max_length=20,
        choices=EventType.choices,
        default=EventType.TOURNAMENT,
    )
    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.UPCOMING,
    )
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    location = models.CharField(max_length=200, blank=True)
    is_online = models.BooleanField(default=True)
    website = models.URLField(blank=True)
    image = models.ImageField(
        upload_to='events/',
        blank=True,
        null=True
    )
    banner = models.ImageField(
        upload_to="events/banners/",
        blank=True,
        null=True,
        verbose_name="Baner wydarzenia",
    )
    
    class Meta:
        ordering = ["start_date"]
        verbose_name = "Wydarzenie"
        verbose_name_plural = "Wydarzenia"

    def clean(self):
        super().clean()

        if (
            self.start_date
            and self.end_date
            and self.end_date <= self.start_date
        ):
            raise ValidationError({
                "end_date": "Data zakończenia musi być późniejsza niż rozpoczęcia."
            })

    def __str__(self):
        return self.title


class PlannedEvent(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="planned_events",
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="user_plans",
    )
    added_at = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["event__start_date"]
        verbose_name = "Zaplanowane wydarzenie"
        verbose_name_plural = "Zaplanowane wydarzenia"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "event"],
                name="unique_user_planned_event",
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.event}"




class Comment(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="event_comments",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="Komentarz nadrzędny",
    )
    content = models.TextField(
        max_length=2000,
        verbose_name="Treść komentarza",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Komentarz"
        verbose_name_plural = "Komentarze"

    def __str__(self):
        return f"Komentarz użytkownika {self.user} – {self.event}"

