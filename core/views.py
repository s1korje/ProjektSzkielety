
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q, Count, Prefetch
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from django.contrib.auth.models import User

from .forms import (
    RegisterForm,
    ProfileForm,
    EventForm,
    GameForm,
    OrganizerForm,
    TeamForm,
)
from .models import Profile, Event, PlannedEvent, Team, Organizer, Game, Comment


class CustomLoginView(LoginView):
    template_name = 'core/user/login.html'
    redirect_authenticated_user = True


def home(request):
    now = timezone.now()

    upcoming_events = Event.objects.filter(
        start_date__gte=now
    ).select_related(
        'game', 'organizer'
    ).order_by('start_date')

    next_planned_event = None

    if request.user.is_authenticated:
        next_planned_event = PlannedEvent.objects.filter(
            user=request.user,
            event__start_date__gte=now
        ).select_related(
            'event__game',
            'event__organizer'
        ).order_by('event__start_date').first()

    return render(request, 'core/home.html', {
        'upcoming_events': upcoming_events,
        'next_planned_event': next_planned_event,
    })

def manage(request):
    return render(request, 'core/manage/management_panel.html', {
        'tytul': 'Panel zarządzania',
        'items': ['a', 'b', 'c', 'd'],
    })


def register(request):
    if request.user.is_authenticated:
        return redirect('profile')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)

            messages.success(request, 'Konto zostało utworzone!')
            return redirect('profile')
    else:
        form = RegisterForm()

    return render(request, 'core/user/register.html', {
        'form': form,
    })


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('profile')
    else:
        form = AuthenticationForm()

    return render(request, 'core/user/login.html', {
        'form': form,
    })


@login_required
def user_logout(request):
    logout(request)
    return redirect('login')



@login_required
def profile(request):
    user_profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    context = {
        "profile": user_profile,
        "is_own_profile": True,
    }

    context.update(get_profile_stats(request.user))

    return render(request, "core/user/profile.html", context)



@login_required
def edit_profile(request):
    user_profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=user_profile,
        )

        if form.is_valid():
            form.save()
            messages.success(request, 'Profil został zaktualizowany!')
            return redirect('profile')
    else:
        form = ProfileForm(instance=user_profile)

    return render(request, 'core/user/edit_profile.html', {
        'form': form,
    })


@login_required
def event_list(request):
    events = Event.objects.select_related(
        "game", "organizer"
    ).annotate(
        planned_count=Count("user_plans")
    )

    query = request.GET.get("q", "").strip()

    if query:
        events = events.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(game__name__icontains=query)
            | Q(organizer__name__icontains=query)
        )

    return render(request, "events/event_list.html", {
        "events": events,
        "query": query,
    })




@login_required
def event_detail(request, event_id):
    event = get_object_or_404(
        Event.objects.select_related(
            "game", "organizer"
        ).annotate(
            planned_count=Count("user_plans")
        ),
        pk=event_id,
    )


    all_comments = list(
        event.comments.select_related("user","user__profile").order_by("created_at")
    )

    comments_by_id = {comment.id: comment for comment in all_comments}

    for comment in all_comments:
        comment.child_comments = []

    comments = []

    for comment in all_comments:
        if comment.parent_id and comment.parent_id in comments_by_id:
            comments_by_id[comment.parent_id].child_comments.append(comment)
        else:
            comments.append(comment)

    return render(request, "events/event_detail.html", {
        "event": event,
        "comments": comments,
        "comment_count": len(all_comments),
    })


@staff_member_required
def event_create(request):
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)

        if form.is_valid():
            event = form.save()
            messages.success(request, "Wydarzenie zostało dodane.")
            return redirect("event_detail", event_id=event.pk)
    else:
        form = EventForm()

    return render(request, "events/event_form.html", {
        "form": form,
        "page_title": "Dodaj wydarzenie",
    })


@staff_member_required
def event_edit(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    if request.method == 'POST':
        form = EventForm(
            request.POST,
            request.FILES,
            instance=event,
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Wydarzenie zostało zaktualizowane!'
            )
            return redirect('management_events')
    else:
        form = EventForm(instance=event)

    return render(request, 'events/event_form.html', {
        'form': form,
        'page_title': 'Edytuj wydarzenie',
        'event': event,
    })



@staff_member_required
def event_delete(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    if request.method == "POST":
        event_title = event.title
        event.delete()

        messages.success(
            request,
            f'Wydarzenie "{event_title}" zostało usunięte.'
        )
        return redirect("event_list")

    return render(request, "core/confirm_delete.html", {
        "object": event,
        "object_name": "wydarzenie",
        "cancel_url": reverse(
            "event_detail",
            kwargs={"event_id": event.pk},
        ),
        "warning": (
            "Usunięte zostaną również zapisy użytkowników "
            "na to wydarzenie."
        ),
    })


@staff_member_required
def game_create(request):
    form = GameForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Gra została dodana.")
        return redirect("game_create")

    return render(request, "events/game_form.html", {
        "form": form,
        "page_title": "Dodaj grę",
    })


def games_list(request):
    games = Game.objects.all().order_by('name')

    return render(request, 'core/games_list.html', {
        'games': games
    })


@staff_member_required
def game_edit(request, game_id):
    game = get_object_or_404(Game, pk=game_id)

    if request.method == 'POST':
        form = GameForm(request.POST, instance=game)

        if form.is_valid():
            form.save()
            messages.success(request, 'Gra została zaktualizowana.')
            return redirect('management_games')
    else:
        form = GameForm(instance=game)

    return render(request, 'events/game_form.html', {
        'form': form,
        'page_title': 'Edytuj grę',
        'game': game,
    })


@staff_member_required
def organizer_create(request):
    if request.method == "POST":
        form = OrganizerForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(request, "Organizator został dodany.")
            return redirect("organizer_list")
    else:
        form = OrganizerForm()

    return render(request, "events/organizer_form.html", {
        "form": form,
        "page_title": "Dodaj organizatora",
    })


@login_required
def organizer_list(request):
    organizers = Organizer.objects.all().order_by("name")

    return render(request, "core/organizer_list.html", {
        "organizers": organizers,
    })


@staff_member_required
def organizer_delete(request, organizer_id):
    organizer = get_object_or_404(Organizer, pk=organizer_id)

    if request.method == "POST":
        organizer_name = organizer.name

        try:
            organizer.delete()
            messages.success(
                request,
                f'Organizator "{organizer_name}" został usunięty.'
            )
        except ProtectedError:
            messages.error(
                request,
                "Nie można usunąć tego organizatora, ponieważ "
                "jest przypisany do istniejących wydarzeń. "
                "Najpierw zmień organizatora tych wydarzeń lub je usuń."
            )

        return redirect("organizer_list")

    return render(request, "core/confirm_delete.html", {
        "object": organizer,
        "object_name": "organizatora",
        "cancel_url": reverse("organizer_list"),
        "warning": (
            "Organizator przypisany do wydarzeń nie może zostać "
            "usunięty. Najpierw trzeba zmienić organizatora "
            "tych wydarzeń lub usunąć same wydarzenia."
        ),
    })


@staff_member_required
def organizer_edit(request, organizer_id):
    organizer = get_object_or_404(Organizer, pk=organizer_id)

    if request.method == 'POST':
        form = OrganizerForm(
            request.POST,
            request.FILES,
            instance=organizer,
        )

        if form.is_valid():
            form.save()
            messages.success(request, 'Organizator został zaktualizowany.')
            return redirect('management_organizers')
    else:
        form = OrganizerForm(instance=organizer)

    return render(request, 'events/organizer_form.html', {
        'form': form,
        'page_title': 'Edytuj organizatora',
        'organizer': organizer,
    })

@login_required
@require_POST
def add_to_plan(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    planned_event, created = PlannedEvent.objects.get_or_create(
        user=request.user,
        event=event,
    )

    if created:
        messages.success(
            request,
            "Wydarzenie dodano do Twojego planu!"
        )
    else:
        messages.info(
            request,
            "To wydarzenie jest już w Twoim planie."
        )

    return redirect("event_detail", event_id=event.id)


@login_required
def my_plan(request):
    planned_events = PlannedEvent.objects.filter(
        user=request.user
    ).select_related(
        "event",
        "event__game",
        "event__organizer",
    )

    return render(request, "events/my_plan.html", {
        "planned_events": planned_events,
    })


@login_required
@require_POST
def remove_from_plan(request, event_id):
    planned_event = get_object_or_404(
        PlannedEvent,
        user=request.user,
        event_id=event_id,
    )

    planned_event.delete()
    messages.success(
        request,
        "Wydarzenie usunięto z Twojego planu."
    )

    return redirect("my_plan")


@staff_member_required
def team_create(request):
    if request.method == "POST":
        form = TeamForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(request, "Drużyna została dodana.")
            return redirect("team_list")
    else:
        form = TeamForm()

    return render(request, "core/team_form.html", {
        "form": form,
    })


@require_GET
def teams_by_game(request):
    game_id = request.GET.get("game_id")

    if not game_id:
        return JsonResponse({"teams": []})

    teams = Team.objects.filter(
        game_id=game_id
    ).order_by("name")

    data = {
        "teams": [
            {
                "id": team.id,
                "name": str(team),
            }
            for team in teams
        ]
    }

    return JsonResponse(data)


@login_required
def team_list(request):
    teams = Team.objects.select_related("game").order_by("name")

    return render(request, "core/team_list.html", {
        "teams": teams,
    })


@staff_member_required
def team_delete(request, team_id):
    team = get_object_or_404(Team, pk=team_id)

    if request.method == "POST":
        team_name = team.name
        team.delete()

        messages.success(
            request,
            f'Drużyna "{team_name}" została usunięta.'
        )
        return redirect("team_list")

    return render(request, "core/confirm_delete.html", {
        "object": team,
        "object_name": "drużynę",
        "cancel_url": reverse("team_list"),
        "warning": (
            "Drużyna zostanie odłączona od wydarzeń, "
            "do których była przypisana. Same wydarzenia pozostaną."
        ),
    })

@staff_member_required
def team_edit(request, team_id):
    team = get_object_or_404(Team, pk=team_id)

    if request.method == 'POST':
        form = TeamForm(
            request.POST,
            request.FILES,
            instance=team,
        )

        if form.is_valid():
            form.save()
            messages.success(request, 'Drużyna została zaktualizowana.')
            return redirect('management_teams')
    else:
        form = TeamForm(instance=team)

    return render(request, 'core/team_form.html', {
        'form': form,
        'page_title': 'Edytuj drużynę',
        'team': team,
    })


@staff_member_required
def management_events(request):
    events = Event.objects.select_related(
        'game',
        'organizer'
    ).order_by('-start_date')

    rows = []

    for event in events:
        rows.append({
            'id': event.pk,
            'edit_url': reverse(
                'event_edit',
                kwargs={'event_id': event.pk}
            ),
            'cells': [
                event.title,
                event.game.name,
                event.organizer.name if event.organizer else '—',
                event.start_date.strftime('%d.%m.%Y %H:%M') if event.start_date else '—',
                event.get_status_display(),
            ]
        })

    return render(request, 'core/manage/management_list.html', {
        'page_title': 'Zarządzanie wydarzeniami',
        'page_description': 'Lista wszystkich wydarzeń zapisanych w systemie.',
        'headers': ['Nazwa wydarzenia', 'Gra', 'Organizator', 'Data rozpoczęcia', 'Status'],
        'rows': rows,
        'delete_model_name': 'events',
    })


@staff_member_required
def management_games(request):
    games = Game.objects.all().order_by('name')

    rows = []

    for game in games:
        rows.append({
            'id': game.pk,
            'edit_url': reverse(
                'game_edit',
                kwargs={'game_id': game.pk}
            ),
            'cells': [
                game.name,
                game.genre or '—',
                game.description or '—',
            ]
        })

    return render(request, 'core/manage/management_list.html', {
        'page_title': 'Zarządzanie grami',
        'page_description': 'Lista wszystkich gier zapisanych w systemie.',
        'headers': ['Nazwa gry', 'Gatunek', 'Opis'],
        'rows': rows,
        'delete_model_name': 'games',
    })


@staff_member_required
def management_teams(request):
    teams = Team.objects.select_related('game').order_by('name')

    rows = []

    for team in teams:
        rows.append({
            'id': team.pk,
            'edit_url': reverse(
                'team_edit',
                kwargs={'team_id': team.pk}
            ),
            'cells': [
                team.name,
                team.tag or '—',
                team.game.name,
                team.country or '—',
                team.website or '—',
            ]
        })

    return render(request, 'core/manage/management_list.html', {
        'page_title': 'Zarządzanie drużynami',
        'page_description': 'Lista wszystkich drużyn zapisanych w systemie.',
        'headers': ['Nazwa drużyny', 'Tag', 'Gra', 'Kraj', 'Strona internetowa'],
        'rows': rows,
        'delete_model_name': 'teams',
    })


@staff_member_required
def management_organizers(request):
    organizers = Organizer.objects.all().order_by('name')

    rows = []

    for organizer in organizers:
        rows.append({
            'id': organizer.pk,
            'edit_url': reverse(
                'organizer_edit',
                kwargs={'organizer_id': organizer.pk}
            ),
            'cells': [
                organizer.name,
                organizer.email or '—',
                organizer.website or '—',
            ]
        })

    return render(request, 'core/manage/management_list.html', {
        'page_title': 'Zarządzanie organizatorami',
        'page_description': 'Lista wszystkich organizatorów zapisanych w systemie.',
        'headers': ['Nazwa organizatora', 'Adres e-mail', 'Strona internetowa'],
        'rows': rows,
        'delete_model_name': 'organizers',
    })


@staff_member_required
@require_POST
def management_confirm_delete(request, model_name):
    models = {
        'events': (Event, 'wydarzeń', 'management_events'),
        'games': (Game, 'gier', 'management_games'),
        'teams': (Team, 'drużyn', 'management_teams'),
        'organizers': (Organizer, 'organizatorów', 'management_organizers'),
    }

    if model_name not in models:
        return redirect('manage')

    model, object_name, redirect_name = models[model_name]

    selected_ids = request.POST.getlist('selected_ids')

    if not selected_ids:
        messages.warning(request, 'Nie zaznaczono żadnych rekordów.')
        return redirect(redirect_name)

    objects = model.objects.filter(pk__in=selected_ids)

    if request.POST.get('confirm') == 'yes':
        deleted_count = 0
        protected_count = 0

        for obj in objects:
            try:
                obj.delete()
                deleted_count += 1
            except ProtectedError:
                protected_count += 1

        if deleted_count:
            messages.success(
                request,
                f'Usunięto {deleted_count} {object_name}.'
            )

        if protected_count:
            messages.error(
                request,
                f'Nie udało się usunąć {protected_count} {object_name}, '
                'ponieważ są powiązane z innymi rekordami.'
            )

        return redirect(redirect_name)

    if not objects.exists():
        messages.warning(request, 'Wybrane rekordy już nie istnieją.')
        return redirect(redirect_name)

    return render(request, 'core/confirm_delete.html', {
        'objects': objects,
        'object_name': object_name,
        'cancel_url': reverse(redirect_name),
        'warning': (
            'Wybrane rekordy zostaną trwale usunięte. '
            'Tej operacji nie można cofnąć.'
        ),
        'bulk_delete': True,
        'selected_ids': list(objects.values_list('pk', flat=True)),
    })



@login_required
@require_POST
def comment_create(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    content = request.POST.get("content", "").strip()
    parent_id = request.POST.get("parent_id")

    if not content:
        messages.error(request, "Komentarz nie może być pusty.")
        return redirect("event_detail", event_id=event.id)

    if len(content) > 2000:
        messages.error(
            request,
            "Komentarz może mieć maksymalnie 2000 znaków."
        )
        return redirect("event_detail", event_id=event.id)

    parent = None

    if parent_id:
        # Odpowiedź może być dodana do dowolnego komentarza
        # należącego do tego samego wydarzenia.
        parent = get_object_or_404(
            Comment,
            pk=parent_id,
            event=event,
        )

    Comment.objects.create(
        event=event,
        user=request.user,
        parent=parent,
        content=content,
    )

    if parent:
        messages.success(request, "Odpowiedź została dodana.")
    else:
        messages.success(request, "Komentarz został dodany.")

    return redirect("event_detail", event_id=event.id)


@login_required
@require_POST
def comment_delete(request, event_id, comment_id):
    event = get_object_or_404(Event, pk=event_id)
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        event=event,
    )

    if comment.user != request.user and not request.user.is_staff:
        messages.error(
            request,
            "Nie masz uprawnień do usunięcia tego komentarza."
        )
    else:
        comment.delete()
        messages.success(request, "Komentarz został usunięty.")

    return redirect("event_detail", event_id=event.id)



def get_profile_stats(user):
    today = timezone.localdate()
    registration_date = timezone.localtime(user.date_joined).date()

    return {
        "planned_events_count": PlannedEvent.objects.filter(
            user=user
        ).count(),

        "comments_count": Comment.objects.filter(
            user=user
        ).count(),

        "replies_count": Comment.objects.filter(
            user=user,
            parent__isnull=False
        ).count(),

        "days_on_platform": max(
            (today - registration_date).days,
            0
        ),
    }



@login_required
def profile_detail(request, username):
    viewed_user = get_object_or_404(
        User,
        username=username
    )

    user_profile, created = Profile.objects.get_or_create(
        user=viewed_user
    )

    context = {
        "profile": user_profile,
        "is_own_profile": viewed_user == request.user,
    }

    context.update(get_profile_stats(viewed_user))

    return render(
        request,
        "core/user/profile_detail.html",
        context
    )
