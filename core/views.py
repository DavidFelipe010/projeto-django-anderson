from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import Produto, Pedido, ItemPedido


def home(request):
    destaques = Produto.objects.filter(estoque__gt=0)[:3]
    return render(request, "home.html", {"destaques": destaques})


def listar_produtos(request):
    produtos = Produto.objects.select_related("categoria").filter(estoque__gt=0)
    categoria_id = request.GET.get("categoria")
    if categoria_id:
        produtos = produtos.filter(categoria_id=categoria_id)
    from .models import Categoria
    categorias = Categoria.objects.all()
    return render(request, "produtos.html", {
        "produtos": produtos,
        "categorias": categorias,
        "categoria_selecionada": categoria_id,
    })


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        login(request, usuario)
        messages.success(request, "Sua conta foi criada com sucesso!")
        return redirect("home")
    return render(request, "cadastro.html", {"form": form})


def entrar(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, "Login realizado com sucesso!")
        return redirect("home")
    return render(request, "login.html", {"form": form})


def sair(request):
    logout(request)
    messages.info(request, "Você saiu da sua conta.")
    return redirect("home")


def _carrinho(request):
    return request.session.setdefault("carrinho", {})


def adicionar_carrinho(request, produto_id):
    if request.method != "POST":
        return redirect("listar_produtos")
    produto = get_object_or_404(Produto, pk=produto_id)
    carrinho = _carrinho(request)
    chave = str(produto.id)
    quantidade_atual = int(carrinho.get(chave, 0))
    if produto.estoque <= quantidade_atual:
        messages.warning(request, "Não há estoque disponível para adicionar mais unidades.")
    else:
        carrinho[chave] = quantidade_atual + 1
        request.session.modified = True
        messages.success(request, f"{produto.nome} foi adicionado ao carrinho.")
    return redirect("listar_produtos")


def ver_carrinho(request):
    carrinho = _carrinho(request)
    itens = []
    total = Decimal("0.00")
    for produto_id, quantidade in carrinho.items():
        produto = Produto.objects.filter(pk=produto_id).first()
        if not produto:
            continue
        quantidade = int(quantidade)
        subtotal = produto.preco * quantidade
        itens.append({"produto": produto, "quantidade": quantidade, "subtotal": subtotal})
        total += subtotal
    return render(request, "carrinho.html", {"itens": itens, "total": total})


def alterar_carrinho(request, produto_id):
    if request.method == "POST":
        carrinho = _carrinho(request)
        chave = str(produto_id)
        acao = request.POST.get("acao")
        produto = get_object_or_404(Produto, pk=produto_id)
        atual = int(carrinho.get(chave, 0))
        if acao == "mais" and atual < produto.estoque:
            carrinho[chave] = atual + 1
        elif acao == "menos":
            if atual <= 1:
                carrinho.pop(chave, None)
            else:
                carrinho[chave] = atual - 1
        elif acao == "remover":
            carrinho.pop(chave, None)
        request.session.modified = True
    return redirect("ver_carrinho")


@login_required
def finalizar_pedido(request):
    if request.method != "POST":
        return redirect("ver_carrinho")

    carrinho = _carrinho(request)
    if not carrinho:
        messages.warning(request, "Seu carrinho está vazio.")
        return redirect("ver_carrinho")

    with transaction.atomic():
        produtos = {}
        total = Decimal("0.00")
        for produto_id, quantidade in carrinho.items():
            produto = Produto.objects.select_for_update().filter(pk=produto_id).first()
            quantidade = int(quantidade)
            if not produto or quantidade < 1 or produto.estoque < quantidade:
                messages.error(request, "Um dos produtos não tem estoque suficiente. Confira seu carrinho.")
                return redirect("ver_carrinho")
            produtos[produto_id] = (produto, quantidade)
            total += produto.preco * quantidade

        pedido = Pedido.objects.create(cliente=request.user, total=total, status="Recebido")
        for produto, quantidade in produtos.values():
            ItemPedido.objects.create(
                pedido=pedido,
                produto=produto,
                quantidade=quantidade,
                preco=produto.preco,
            )
            produto.estoque -= quantidade
            produto.save(update_fields=["estoque"])

    request.session["carrinho"] = {}
    messages.success(request, f"Pedido #{pedido.id} realizado com sucesso!")
    return redirect("meus_pedidos")


@login_required
def meus_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user).prefetch_related("itens__produto")
    return render(request, "pedidos.html", {"pedidos": pedidos})
