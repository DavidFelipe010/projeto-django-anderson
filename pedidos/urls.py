from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from core import views


urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.home, name="home"),

    path("produtos/", views.listar_produtos, name="listar_produtos"),

    path("cadastro/", views.cadastro, name="cadastro"),

    path("login/", views.entrar, name="login"),

    path("logout/", views.sair, name="logout"),

    path("carrinho/", views.ver_carrinho, name="ver_carrinho"),

    path(
        "carrinho/adicionar/<int:produto_id>/",
        views.adicionar_carrinho,
        name="adicionar_carrinho"
    ),

    path(
        "carrinho/alterar/<int:produto_id>/",
        views.alterar_carrinho,
        name="alterar_carrinho"
    ),

    path(
        "pedido/finalizar/",
        views.finalizar_pedido,
        name="finalizar_pedido"
    ),

    path("meus-pedidos/", views.meus_pedidos, name="meus_pedidos"),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )