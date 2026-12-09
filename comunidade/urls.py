from django.urls import path
from . import views

urlpatterns = [
    path("", views.feed, name="comunidade_feed"),
    path("excluir/<int:publicacao_id>/", views.excluir_publicacao, name="comunidade_excluir"),
    path("curtir/<int:publicacao_id>/", views.curtir_publicacao, name="comunidade_curtir"),
    path("comentar/<int:publicacao_id>/", views.comentar_publicacao, name="comunidade_comentar"),
    path("comentario/excluir/<int:comentario_id>/", views.excluir_comentario, name="comunidade_excluir_comentario"),
]