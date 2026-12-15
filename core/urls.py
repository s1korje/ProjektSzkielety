
from django.urls import path
from django.contrib.auth.views import LogoutView

from . import views


urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/<str:username>/',views.profile_detail,name='profile_detail'),
    path("my-plan/", views.my_plan, name="my_plan"),
    path("events/<int:event_id>/add-to-plan/",views.add_to_plan,name="add_to_plan"),
    path("events/<int:event_id>/remove-from-plan/",views.remove_from_plan,name="remove_from_plan"),
    path("events/<int:event_id>/edit/",views.event_edit,name="event_edit",),
    path("events/<int:event_id>/delete/",views.event_delete,name="event_delete"),
    path("teams/", views.team_list, name="team_list"),
    path("teams/add/", views.team_create, name="team_create"),
    path("teams/<int:team_id>/delete/",views.team_delete,name="team_delete"),
    path('teams/<int:team_id>/edit/',views.team_edit,name='team_edit'),
    path("organizers/", views.organizer_list, name="organizer_list"),
    path("organizers/<int:organizer_id>/delete/",views.organizer_delete,name="organizer_delete",),
    path('organizers/<int:organizer_id>/edit/',views.organizer_edit,name='organizer_edit'),
    path("ajax/teams/", views.teams_by_game, name="teams_by_game"),
    path('games/', views.games_list, name='games_list'),
    path('games/<int:game_id>/edit/', views.game_edit, name='game_edit'),
    path('manage/', views.manage, name='manage'),
    path('management/events/', views.management_events, name='management_events'),
    path('management/games/', views.management_games, name='management_games'),
    path('management/teams/', views.management_teams, name='management_teams'),
    path('management/organizers/', views.management_organizers, name='management_organizers'),
    path('management/delete/<str:model_name>/', views.management_confirm_delete, name='management_confirm_delete'),
    path("events/<int:event_id>/comments/add/",views.comment_create,name="comment_create",),
    path("events/<int:event_id>/comments/<int:comment_id>/delete/",views.comment_delete,name="comment_delete",),
    
]
