from functools import wraps
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from .models import Animal, VolunteerOpportunity, AdoptionRequest, VolunteerSubscription
from .forms import VolunteerSubscriptionForm, AdoptionRequestForm


def staff_or_login_required(view_func):
    """
    Decorator personalizado para proteger rotas administrativas.
    - Se for uma requisição AJAX e o usuário não estiver autenticado, retorna HTTP 403 (Forbidden) em JSON.
    - Se for uma requisição normal via navegador, redireciona para a página de login do admin.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Acesso negado. Faça login para realizar esta ação.'
                }, status=403)
            return redirect_to_login(request.get_full_path(), login_url='admin:login')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def index(request):
    """Página inicial com listagem de animais e vagas de voluntariado."""
    animals = Animal.objects.all().order_by('-created_at')
    opportunities = VolunteerOpportunity.objects.all().order_by('-created_at')
    
    context = {
        'animals': animals,
        'opportunities': opportunities,
    }
    return render(request, 'core/index.html', context)


def volunteer_subscribe(request, pk):
    """
    Inscrição para uma vaga de voluntariado.
    Suporta requisições tradicionais (POST com redirect) e assíncronas (AJAX com JsonResponse).
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    try:
        opportunity = VolunteerOpportunity.objects.get(pk=pk)
    except VolunteerOpportunity.DoesNotExist:
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Vaga de voluntariado não encontrada.'
            }, status=404)
        messages.error(request, 'Vaga de voluntariado não encontrada.')
        return redirect('core:index')

    if request.method == 'POST':
        form = VolunteerSubscriptionForm(request.POST)
        if form.is_valid():
            subscription = form.save(commit=False)
            subscription.opportunity = opportunity
            subscription.save()

            success_msg = f'Sua inscrição para a vaga "{opportunity.title}" foi realizada com sucesso! Entraremos em contato.'
            
            # Resposta AJAX em formato JSON
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': success_msg,
                    'id': subscription.pk
                }, status=200)
            
            # Resposta tradicional para formulários sem JavaScript
            messages.success(request, success_msg)
            return redirect('core:index')
        else:
            # Erros de validação
            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': 'Não foi possível enviar sua solicitação. Verifique os campos.',
                    'errors': form.errors
                }, status=400)
    else:
        form = VolunteerSubscriptionForm()

    context = {
        'opportunity': opportunity,
        'form': form,
    }
    return render(request, 'core/subscribe.html', context)


def animal_adopt(request, pk):
    """
    Solicitação de adoção de um animal.
    Suporta requisições tradicionais (POST com redirect) e assíncronas (AJAX com JsonResponse).
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    try:
        animal = Animal.objects.get(pk=pk)
    except Animal.DoesNotExist:
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Animal não encontrado.'
            }, status=404)
        messages.error(request, 'Animal não encontrado.')
        return redirect('core:index')

    if request.method == 'POST':
        form = AdoptionRequestForm(request.POST)
        if form.is_valid():
            adoption = form.save(commit=False)
            adoption.animal = animal
            adoption.save()

            success_msg = f'Seu pedido de adoção para {animal.name} foi enviado! Nossa equipe analisará e entrará em contato.'

            # Resposta AJAX em formato JSON
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': success_msg,
                    'id': adoption.pk
                }, status=200)

            # Resposta tradicional
            messages.success(request, success_msg)
            return redirect('core:index')
        else:
            # Erros de validação
            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': 'Não foi possível enviar sua solicitação. Verifique os campos.',
                    'errors': form.errors
                }, status=400)
    else:
        form = AdoptionRequestForm()

    context = {
        'animal': animal,
        'form': form,
    }
    return render(request, 'core/adopt.html', context)


@staff_or_login_required
def dashboard(request):
    """Painel administrativo personalizado para visualização e gestão de pedidos."""
    adoptions = AdoptionRequest.objects.all().order_by('-created_at')
    volunteers = VolunteerSubscription.objects.all().order_by('-created_at')
    
    context = {
        'adoptions': adoptions,
        'volunteers': volunteers,
    }
    return render(request, 'core/dashboard.html', context)


@staff_or_login_required
def update_adoption_status(request, pk, status):
    """
    Atualiza o status de um pedido de adoção (Aprovado / Rejeitado).
    Apenas requisições POST são permitidas para alteração de dados.
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    # Não permitir que requisições GET alterem dados
    if request.method != 'POST':
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Método não permitido. Utilize uma requisição POST.'
            }, status=405)
        messages.error(request, 'Operação não permitida via GET.')
        return redirect('core:dashboard')

    try:
        adoption = AdoptionRequest.objects.get(pk=pk)
    except AdoptionRequest.DoesNotExist:
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Pedido de adoção não encontrado.'
            }, status=404)
        messages.error(request, 'Pedido de adoção não encontrado.')
        return redirect('core:dashboard')

    if status in ['Aprovado', 'Rejeitado', 'Pendente']:
        adoption.status = status
        adoption.save()
        msg = f'Status do pedido de adoção de {adoption.name} atualizado para {status}.'
        
        if is_ajax:
            return JsonResponse({
                'success': True,
                'message': msg,
                'new_status': status,
                'id': pk
            }, status=200)

        messages.success(request, msg)
        return redirect('core:dashboard')
    else:
        msg = f'Status inválido: "{status}".'
        if is_ajax:
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('core:dashboard')


@staff_or_login_required
def update_volunteer_status(request, pk, status):
    """
    Atualiza o status de uma inscrição de voluntário (Aprovado / Rejeitado).
    Apenas requisições POST são permitidas para alteração de dados.
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    # Não permitir que requisições GET alterem dados
    if request.method != 'POST':
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Método não permitido. Utilize uma requisição POST.'
            }, status=405)
        messages.error(request, 'Operação não permitida via GET.')
        return redirect('core:dashboard')

    try:
        subscription = VolunteerSubscription.objects.get(pk=pk)
    except VolunteerSubscription.DoesNotExist:
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Inscrição de voluntário não encontrada.'
            }, status=404)
        messages.error(request, 'Inscrição de voluntário não encontrada.')
        return redirect('core:dashboard')

    if status in ['Aprovado', 'Rejeitado', 'Pendente']:
        subscription.status = status
        subscription.save()
        msg = f'Status da inscrição de voluntário de {subscription.name} atualizado para {status}.'

        if is_ajax:
            return JsonResponse({
                'success': True,
                'message': msg,
                'new_status': status,
                'id': pk
            }, status=200)

        messages.success(request, msg)
        return redirect('core:dashboard')
    else:
        msg = f'Status inválido: "{status}".'
        if is_ajax:
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('core:dashboard')
